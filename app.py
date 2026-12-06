from pathlib import Path
from datetime import datetime
import sqlite3
import uuid

import pandas as pd
from flask import Flask, render_template, request, redirect, url_for, flash
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
from sklearn.metrics.pairwise import cosine_similarity

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "database" / "civicsense.db"
DATASET_PATH = BASE_DIR / "dataset" / "complaints.csv"

app = Flask(__name__)
app.secret_key = "civicsense-demo-secret-change-before-deployment"

CATEGORIES = ["Roads", "Garbage", "Lighting", "Drainage", "Water"]
STATUSES = ["Submitted", "In Progress", "Resolved"]
DUPLICATE_THRESHOLD = 0.42

# Small, illustrative training set for a classroom prototype.
def train_classifier():
    training_data = pd.read_csv(DATASET_PATH)
    model = Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, 2), stop_words="english")),
        ("classifier", MultinomialNB())
    ])
    model.fit(training_data["description"].astype(str), training_data["category"])
    return model

classifier = train_classifier()


def get_db():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with get_db() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS complaints (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticket_id TEXT UNIQUE NOT NULL,
                citizen_name TEXT,
                location TEXT NOT NULL,
                description TEXT NOT NULL,
                category TEXT NOT NULL,
                confidence REAL NOT NULL,
                priority TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Submitted',
                created_at TEXT NOT NULL
            )
        """)
        count = db.execute("SELECT COUNT(*) FROM complaints").fetchone()[0]
        if count == 0:
            samples = [
                ("Aarav", "Shivaji Nagar", "Large pothole near the bus stop is causing vehicles to swerve.", "Roads", .91, "High", "In Progress"),
                ("Meera", "Kothrud", "Garbage has been piling up beside the community park for three days.", "Garbage", .94, "Medium", "Submitted"),
                ("Rohan", "Baner Road", "Streetlight near the crossing is not working after sunset.", "Lighting", .89, "Medium", "Resolved"),
                ("Ananya", "Aundh", "Drain is blocked and rainwater is flooding the lane.", "Drainage", .93, "High", "Submitted"),
                ("Kabir", "Hadapsar", "Water is leaking continuously from a roadside pipeline.", "Water", .90, "Medium", "In Progress"),
            ]
            for name, location, desc, category, confidence, priority, status in samples:
                db.execute("""
                    INSERT INTO complaints
                    (ticket_id, citizen_name, location, description, category, confidence, priority, status, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (make_ticket_id(), name, location, desc, category, confidence, priority, status,
                      datetime.now().strftime("%Y-%m-%d %H:%M")))
        db.commit()


def make_ticket_id():
    return "CS-" + uuid.uuid4().hex[:8].upper()


def assign_priority(description):
    """Transparent keyword rules; separate from the ML classifier."""
    text = description.lower()
    high_terms = [
        "danger", "accident", "flood", "flooding", "overflow", "overflowing",
        "open manhole", "manhole", "electric shock", "injury", "collapse"
    ]
    medium_terms = [
        "pothole", "garbage", "rubbish", "blocked drain", "broken streetlight",
        "streetlight", "leak", "leaking", "water leakage", "clogged"
    ]
    if any(term in text for term in high_terms):
        return "High"
    if any(term in text for term in medium_terms):
        return "Medium"
    return "Low"


def detect_duplicate(description):
    """Compare the new text with saved descriptions using TF-IDF + cosine similarity."""
    with get_db() as db:
        rows = db.execute(
            "SELECT ticket_id, location, description FROM complaints ORDER BY id DESC"
        ).fetchall()

    if not rows:
        return None

    descriptions = [row["description"] for row in rows] + [description]
    vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
    try:
        matrix = vectorizer.fit_transform(descriptions)
        scores = cosine_similarity(matrix[-1], matrix[:-1]).flatten()
    except ValueError:
        return None

    best_index = int(scores.argmax())
    best_score = float(scores[best_index])
    if best_score >= DUPLICATE_THRESHOLD:
        match = rows[best_index]
        return {
            "ticket_id": match["ticket_id"],
            "location": match["location"],
            "score": best_score
        }
    return None


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        citizen_name = request.form.get("citizen_name", "").strip()[:80]
        location = request.form.get("location", "").strip()[:120]
        description = request.form.get("description", "").strip()[:1000]

        if not location or not description:
            flash("Please provide both a location and a description.", "error")
            return render_template("index.html", categories=CATEGORIES)

        if len(description) < 8:
            flash("Please add a little more detail (at least 8 characters).", "error")
            return render_template("index.html", categories=CATEGORIES)

        prediction = classifier.predict([description])[0]
        probabilities = classifier.predict_proba([description])[0]
        confidence = float(max(probabilities))
        priority = assign_priority(description)
        possible_duplicate = detect_duplicate(description)
        ticket_id = make_ticket_id()

        with get_db() as db:
            db.execute("""
                INSERT INTO complaints
                (ticket_id, citizen_name, location, description, category, confidence, priority, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'Submitted', ?)
            """, (ticket_id, citizen_name or "Anonymous", location, description,
                  prediction, confidence, priority, datetime.now().strftime("%Y-%m-%d %H:%M")))
            db.commit()

        return render_template(
            "result.html",
            ticket_id=ticket_id,
            category=prediction,
            confidence=confidence,
            priority=priority,
            duplicate=possible_duplicate
        )

    return render_template("index.html", categories=CATEGORIES)


@app.route("/admin")
def admin():
    search = request.args.get("q", "").strip()
    status = request.args.get("status", "")
    category = request.args.get("category", "")
    priority = request.args.get("priority", "")

    query = "SELECT * FROM complaints WHERE 1=1"
    params = []
    if search:
        query += " AND (ticket_id LIKE ? OR location LIKE ? OR description LIKE ? OR citizen_name LIKE ?)"
        term = f"%{search}%"
        params.extend([term, term, term, term])
    if status in STATUSES:
        query += " AND status = ?"
        params.append(status)
    if category in CATEGORIES:
        query += " AND category = ?"
        params.append(category)
    if priority in ["High", "Medium", "Low"]:
        query += " AND priority = ?"
        params.append(priority)
    query += " ORDER BY id DESC"

    with get_db() as db:
        complaints = db.execute(query, params).fetchall()
        total = db.execute("SELECT COUNT(*) FROM complaints").fetchone()[0]
        pending = db.execute("SELECT COUNT(*) FROM complaints WHERE status='Submitted'").fetchone()[0]
        progress = db.execute("SELECT COUNT(*) FROM complaints WHERE status='In Progress'").fetchone()[0]
        resolved = db.execute("SELECT COUNT(*) FROM complaints WHERE status='Resolved'").fetchone()[0]
        category_rows = db.execute(
            "SELECT category, COUNT(*) AS total FROM complaints GROUP BY category"
        ).fetchall()

    category_counts = {item: 0 for item in CATEGORIES}
    for row in category_rows:
        category_counts[row["category"]] = row["total"]

    return render_template(
        "admin.html", complaints=complaints, total=total, pending=pending,
        progress=progress, resolved=resolved, category_counts=category_counts,
        categories=CATEGORIES, statuses=STATUSES, q=search,
        selected_status=status, selected_category=category, selected_priority=priority
    )


@app.route("/update-status", methods=["POST"])
def update_status():
    ticket_id = request.form.get("ticket_id", "")
    status = request.form.get("status", "")
    if status not in STATUSES:
        flash("Invalid status selected.", "error")
    else:
        with get_db() as db:
            db.execute("UPDATE complaints SET status=? WHERE ticket_id=?", (status, ticket_id))
            db.commit()
        flash(f"Status updated for {ticket_id}.", "success")
    return redirect(url_for("admin"))


@app.errorhandler(500)
def server_error(_error):
    return render_template("error.html"), 500


init_db()

if __name__ == "__main__":
    app.run(debug=True)
