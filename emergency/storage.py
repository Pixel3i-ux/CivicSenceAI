import os
import uuid
from urllib.parse import quote

import requests


def upload_file(file, folder="reports"):
    supabase_url = (
        os.getenv("SUPABASE_URL") or os.getenv("NEXT_PUBLIC_SUPABASE_URL") or ""
    ).rstrip("/")
    service_key = os.getenv("SUPABASE_SERVICE_ROLE_KEY") or os.getenv("SUPABASE_SECRET_KEY")
    bucket = "reports"
    if not supabase_url or not service_key:
        raise RuntimeError("Supabase storage environment variables are not configured")

    safe_name = os.path.basename(file.name).replace(" ", "-")
    path = f"{folder}/{uuid.uuid4().hex}-{safe_name}"
    response = requests.post(
        f"{supabase_url}/storage/v1/object/{bucket}/{quote(path, safe='/')}",
        headers={
            "Authorization": f"Bearer {service_key}",
            "apikey": service_key,
            "Content-Type": getattr(file, "content_type", None) or "application/octet-stream",
        },
        data=file.read(),
        timeout=30,
    )
    response.raise_for_status()
    return f"{supabase_url}/storage/v1/object/public/{bucket}/{quote(path, safe='/')}"
