import json
import uuid

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.db.models import Case, IntegerField, Value, When
from django.shortcuts import get_object_or_404, redirect, render

from .models import Incident, Resource, StaffProfile
from .storage import upload_file
from .utils import (
    CRITICAL_SUB_ISSUES,
    HIGH_SUB_ISSUES,
    KEYWORD_TIERS,
    MEDIUM_SUB_ISSUES,
    calculate_priority,
    completion_window,
    set_incident_eta,
)


SUB_ISSUES = {
    "Road": ["Pothole", "Main road pothole", "Sinkhole", "Road damage"],
    "Water": ["Pipe burst", "Water pipeline burst", "Water leak", "Sewage overflow"],
    "Electricity": ["Streetlight broken", "Transformer blast", "Live wire down"],
    "Sanitation": ["Garbage overflow", "Large garbage overflow", "Drain blockage", "Sewage overflow"],
    "Other": ["Other"],
}


def report_context():
    return {
        "sub_issues": SUB_ISSUES,
        "sub_issues_json": json.dumps(SUB_ISSUES),
        "priority_rules_json": json.dumps({
            "critical": sorted(CRITICAL_SUB_ISSUES),
            "high": sorted(HIGH_SUB_ISSUES),
            "medium": sorted(MEDIUM_SUB_ISSUES),
            "keywords": list(KEYWORD_TIERS),
        }),
    }


def report(request):
    if request.method == "POST":
        category = request.POST.get("category", "Other")
        sub_issue = request.POST.get("sub_issue", "").strip()
        description = request.POST.get("description", "").strip()
        if category not in SUB_ISSUES or sub_issue not in SUB_ISSUES.get(category, []) or not description:
            messages.error(request, "Please choose a sub-issue and add a description.")
            return render(request, "emergency/report.html", report_context())

        photo = request.FILES.get("photo")
        video = request.FILES.get("video")
        if photo and photo.size > 12 * 1024 * 1024:
            messages.error(request, "Photos must be 12 MB or smaller.")
            return redirect("emergency:report")
        if video and video.size > 4 * 1024 * 1024:
            messages.error(request, "Videos must be 4 MB or smaller.")
            return redirect("emergency:report")
        photo_url = upload_file(photo, "photos") if photo else ""
        video_url = upload_file(video, "videos") if video else ""

        priority = calculate_priority(category, sub_issue, description)
        incident = Incident.objects.create(
            ticket_id=f"PENDING-{uuid.uuid4().hex}",
            category=category,
            sub_issue=sub_issue,
            description=description,
            location_address=request.POST.get("address", "").strip(),
            latitude=float(request.POST["latitude"]) if request.POST.get("latitude") else None,
            longitude=float(request.POST["longitude"]) if request.POST.get("longitude") else None,
            photo_url=photo_url,
            video_url=video_url,
            priority=priority,
            citizen_name=request.POST.get("citizen_name", "").strip(),
            phone=request.POST.get("phone", "").strip(),
        )
        incident.ticket_id = f"CIV-{incident.pk:04d}"
        set_incident_eta(incident)
        incident.save(update_fields=["ticket_id", "estimated_completion"])
        return redirect("emergency:track", ticket_id=incident.ticket_id)

    return render(request, "emergency/report.html", report_context())


def track_lookup(request):
    if request.method == "POST":
        ticket_id = request.POST.get("ticket_id", "").strip().upper()
        if ticket_id:
            return redirect("emergency:track", ticket_id=ticket_id)
    return render(request, "emergency/track_lookup.html")


def track(request, ticket_id):
    incident = get_object_or_404(Incident, ticket_id=ticket_id)
    status_steps = [
        "Reported",
        "Verified",
        "Resources Assigned",
        "Work in Progress",
        "Completed",
    ]
    current_step = status_steps.index(incident.status) if incident.status in status_steps else -1
    return render(request, "emergency/track.html", {
        "incident": incident,
        "status_steps": status_steps,
        "current_step": current_step,
        "completion_window": completion_window(incident.priority),
    })


def staff_login(request):
    if request.method == "POST":
        user = authenticate(
            request,
            username=request.POST.get("username", ""),
            password=request.POST.get("password", ""),
        )
        if user:
            login(request, user)
            return redirect("emergency:dashboard")
        messages.error(request, "Invalid ID or password.")
    return render(request, "emergency/staff_login.html")


@login_required
def staff_logout(request):
    logout(request)
    return redirect("emergency:staff_login")


def department_for(user):
    try:
        profile = user.staffprofile
    except StaffProfile.DoesNotExist:
        return ""
    return "__super_admin__" if profile.is_super_admin else profile.department


def department_category(department):
    return {
        "Roads": "Road",
        "Water": "Water",
        "Electricity": "Electricity",
        "Sanitation": "Sanitation",
    }.get(department)


def priority_order():
    return Case(
        When(priority="Critical", then=Value(0)),
        When(priority="High", then=Value(1)),
        When(priority="Medium", then=Value(2)),
        When(priority="Low", then=Value(3)),
        default=Value(4),
        output_field=IntegerField(),
    )


@login_required
def dashboard(request):
    department = department_for(request.user)
    if not department:
        return render(request, "emergency/not_allowed.html", status=403)
    incidents = Incident.objects.all()
    if department != "__super_admin__":
        category = department_category(department)
        incidents = incidents.filter(category=category)
    incidents = incidents.annotate(priority_sort=priority_order()).order_by(
        "priority_sort", "-created_at"
    )
    return render(request, "emergency/dashboard.html", {
        "incidents": incidents,
        "department": "All departments" if department == "__super_admin__" else department,
    })


@login_required
def incident_detail(request, incident_id):
    incident = get_object_or_404(Incident, id=incident_id)
    department = department_for(request.user)
    if not department:
        return render(request, "emergency/not_allowed.html", status=403)
    allowed_category = department_category(department)
    if department != "__super_admin__" and incident.category != allowed_category:
        return render(request, "emergency/not_allowed.html", status=403)

    if request.method == "POST":
        action = request.POST.get("action")
        allowed_actions = {
            Incident.Status.REPORTED: {"verify", "false_report"},
            Incident.Status.VERIFIED: {"assign"},
            Incident.Status.RESOURCES_ASSIGNED: {"start"},
            Incident.Status.IN_PROGRESS: {"complete"},
        }
        if action not in allowed_actions.get(incident.status, set()):
            messages.error(request, "That status change is not available.")
            return redirect("emergency:incident_detail", incident_id=incident.id)
        if action == "verify":
            incident.status = Incident.Status.VERIFIED
            set_incident_eta(incident)
        elif action == "false_report":
            incident.status = Incident.Status.FALSE_REPORT
        elif action == "assign":
            resource_department = department_category(department) if department != "__super_admin__" else incident.category
            if resource_department == "Road":
                resource_department = "Roads"
            selected = Resource.objects.filter(
                id__in=request.POST.getlist("resources"),
                department=resource_department,
                available=True,
            )
            if selected.exists():
                incident.assigned_resources.set(selected)
                selected.update(available=False)
                incident.status = Incident.Status.RESOURCES_ASSIGNED
            else:
                messages.error(request, "Select at least one available resource.")
                return redirect("emergency:incident_detail", incident_id=incident.id)
        elif action == "start":
            incident.status = Incident.Status.IN_PROGRESS
        elif action == "complete":
            completion_photo = request.FILES.get("completion_photo")
            if not completion_photo:
                messages.error(request, "Upload a completion photo before closing this incident.")
                return redirect("emergency:incident_detail", incident_id=incident.id)
            if completion_photo.size > 12 * 1024 * 1024:
                messages.error(request, "Completion photos must be 12 MB or smaller.")
                return redirect("emergency:incident_detail", incident_id=incident.id)
            incident.completion_photo_url = upload_file(completion_photo, "completions")
            incident.status = Incident.Status.COMPLETED
            incident.assigned_resources.update(available=True)
        incident.save()
        messages.success(request, "Incident updated.")
        return redirect("emergency:incident_detail", incident_id=incident.id)

    resource_department = department_category(department) if department != "__super_admin__" else incident.category
    if resource_department == "Road":
        resource_department = "Roads"
    resources = Resource.objects.filter(
        department=resource_department,
        available=True,
    )
    return render(request, "emergency/incident_detail.html", {
        "incident": incident,
        "resources": resources,
    })
