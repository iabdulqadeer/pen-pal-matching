import os
import sqlite3
from datetime import datetime
from flask import Flask, g, redirect, render_template, request, url_for, flash

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "dev-secret")
DATABASE = os.getenv("DATABASE_PATH", "penpal.db")

TOPICS = [
    {
        "slug": "chosen-family",
        "title": "Chosen Family",
        "description": "Stories about the people who made home possible.",
        "prompts": [
            "When did you first feel truly seen by someone?",
            "Who in your life feels like family by choice?",
        ],
    },
    {
        "slug": "coming-into-yourself",
        "title": "Coming Into Yourself",
        "description": "Moments of self-discovery, courage, and becoming.",
        "prompts": [
            "What small moment changed how you saw yourself?",
            "What does authenticity feel like in your body?",
        ],
    },
    {
        "slug": "joy-and-celebration",
        "title": "Queer Joy & Celebration",
        "description": "Daily joys, milestones, and radiant memories.",
        "prompts": [
            "What was a moment of pure joy this year?",
            "What tradition would you love to start?",
        ],
    },
    {
        "slug": "healing",
        "title": "Healing & Care",
        "description": "Gentle reflection about care, boundaries, and recovery.",
        "prompts": [
            "What helps you feel grounded when things are hard?",
            "What boundary improved your peace most?",
        ],
    },
    {
        "slug": "creativity",
        "title": "Creativity & Expression",
        "description": "Art, writing, style, music, and self-expression.",
        "prompts": [
            "What are you creating lately, and why?",
            "Which song feels like your current chapter?",
        ],
    },
    {
        "slug": "future-dreams",
        "title": "Future Dreams",
        "description": "Hopes, plans, and imagined futures.",
        "prompts": [
            "Describe your ideal ordinary day five years from now.",
            "What future are you quietly building?",
        ],
    },
]
TOPIC_BY_SLUG = {topic["slug"]: topic for topic in TOPICS}


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db


def init_db():
    db = sqlite3.connect(DATABASE)
    db.executescript(
        """
        CREATE TABLE IF NOT EXISTS participants (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            alias TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            mailing_address TEXT NOT NULL,
            is_18_confirmed INTEGER NOT NULL,
            letter_preference TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'waiting',
            flagged INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS participant_topics (
            participant_id INTEGER NOT NULL,
            topic_slug TEXT NOT NULL,
            FOREIGN KEY(participant_id) REFERENCES participants(id)
        );

        CREATE TABLE IF NOT EXISTS matches (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            participant_a_id INTEGER NOT NULL,
            participant_b_id INTEGER NOT NULL,
            topic_slug TEXT NOT NULL,
            prompt TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'matched',
            created_at TEXT NOT NULL,
            FOREIGN KEY(participant_a_id) REFERENCES participants(id),
            FOREIGN KEY(participant_b_id) REFERENCES participants(id)
        );

        CREATE TABLE IF NOT EXISTS letters (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            match_id INTEGER NOT NULL,
            participant_id INTEGER NOT NULL,
            body_text TEXT,
            file_name TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY(match_id) REFERENCES matches(id),
            FOREIGN KEY(participant_id) REFERENCES participants(id)
        );
        """
    )
    db.commit()
    db.close()


@app.before_request
def initialize_database():
    init_db()


@app.teardown_appcontext
def close_db(error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def send_match_email(to_email, pal_alias, topic_slug, prompt):
    topic = TOPIC_BY_SLUG.get(topic_slug, {"title": topic_slug})
    app.logger.info(
        "Email to %s: You matched with %s on %s. Prompt: %s",
        to_email,
        pal_alias,
        topic["title"],
        prompt,
    )


def find_match_for_participant(participant_id):
    db = get_db()
    selected_topics = db.execute(
        "SELECT topic_slug FROM participant_topics WHERE participant_id = ?",
        (participant_id,),
    ).fetchall()

    for topic_row in selected_topics:
        topic_slug = topic_row["topic_slug"]
        candidate = db.execute(
            """
            SELECT p.id, p.alias, p.email
            FROM participants p
            JOIN participant_topics pt ON p.id = pt.participant_id
            WHERE pt.topic_slug = ?
              AND p.id != ?
              AND p.status = 'waiting'
              AND p.flagged = 0
            ORDER BY p.created_at ASC
            LIMIT 1
            """,
            (topic_slug, participant_id),
        ).fetchone()
        if candidate:
            participant = db.execute(
                "SELECT id, alias, email FROM participants WHERE id = ?",
                (participant_id,),
            ).fetchone()
            prompt = TOPIC_BY_SLUG[topic_slug]["prompts"][0]

            db.execute(
                """
                INSERT INTO matches (participant_a_id, participant_b_id, topic_slug, prompt, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    participant_id,
                    candidate["id"],
                    topic_slug,
                    prompt,
                    datetime.utcnow().isoformat(),
                ),
            )
            db.execute(
                "UPDATE participants SET status = 'matched' WHERE id IN (?, ?)",
                (participant_id, candidate["id"]),
            )
            db.commit()

            send_match_email(participant["email"], candidate["alias"], topic_slug, prompt)
            send_match_email(candidate["email"], participant["alias"], topic_slug, prompt)
            return True

    return False


@app.route("/")
def home():
    return render_template("home.html")


@app.route("/topics")
def topics_page():
    return render_template("topics.html", topics=TOPICS)


@app.route("/about")
def about_page():
    return render_template("about.html")


@app.route("/faq")
def faq_page():
    return render_template("faq.html")


@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        alias = request.form.get("alias", "").strip()
        email = request.form.get("email", "").strip().lower()
        mailing_address = request.form.get("mailing_address", "").strip()
        is_18 = request.form.get("is_18") == "on"
        letter_preference = request.form.get("letter_preference", "")
        selected_topics = request.form.getlist("topics")

        if not all([alias, email, mailing_address, letter_preference]) or not is_18 or not selected_topics:
            flash("Please complete all fields, choose at least one topic, and confirm you are 18+.", "error")
            return render_template("signup.html", topics=TOPICS)

        db = get_db()
        try:
            cursor = db.execute(
                """
                INSERT INTO participants (alias, email, mailing_address, is_18_confirmed, letter_preference, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    alias,
                    email,
                    mailing_address,
                    1 if is_18 else 0,
                    letter_preference,
                    datetime.utcnow().isoformat(),
                ),
            )
            participant_id = cursor.lastrowid
            db.executemany(
                "INSERT INTO participant_topics (participant_id, topic_slug) VALUES (?, ?)",
                [(participant_id, slug) for slug in selected_topics],
            )
            db.commit()
        except sqlite3.IntegrityError:
            flash("That email is already registered.", "error")
            return render_template("signup.html", topics=TOPICS)

        matched = find_match_for_participant(participant_id)
        flash(
            "You're signed up! We matched you immediately." if matched else "You're signed up! We'll email you as soon as a match is found.",
            "success",
        )
        return redirect(url_for("signup"))

    return render_template("signup.html", topics=TOPICS)


@app.route("/submit-letter", methods=["GET", "POST"])
def submit_letter():
    db = get_db()
    if request.method == "POST":
        match_id = request.form.get("match_id", type=int)
        participant_email = request.form.get("email", "").strip().lower()
        body_text = request.form.get("body_text", "").strip()
        upload = request.files.get("scan")
        file_name = upload.filename if upload and upload.filename else None

        participant = db.execute(
            "SELECT id FROM participants WHERE email = ?",
            (participant_email,),
        ).fetchone()
        if not participant:
            flash("Participant not found.", "error")
            return redirect(url_for("submit_letter"))

        match = db.execute(
            """
            SELECT id FROM matches
            WHERE id = ? AND (participant_a_id = ? OR participant_b_id = ?)
            """,
            (match_id, participant["id"], participant["id"]),
        ).fetchone()

        if not match:
            flash("Match not found for this participant.", "error")
            return redirect(url_for("submit_letter"))

        if not body_text and not file_name:
            flash("Please include typed text or upload a scan.", "error")
            return redirect(url_for("submit_letter"))

        db.execute(
            """
            INSERT INTO letters (match_id, participant_id, body_text, file_name, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (match_id, participant["id"], body_text or None, file_name, datetime.utcnow().isoformat()),
        )
        db.execute("UPDATE matches SET status = 'letter_received' WHERE id = ?", (match_id,))
        db.commit()
        flash("Letter submitted to admin queue.", "success")
        return redirect(url_for("submit_letter"))

    recent_matches = db.execute(
        """
        SELECT m.id, m.topic_slug, m.status,
               p1.alias AS alias_a,
               p2.alias AS alias_b
        FROM matches m
        JOIN participants p1 ON m.participant_a_id = p1.id
        JOIN participants p2 ON m.participant_b_id = p2.id
        ORDER BY m.created_at DESC
        LIMIT 10
        """
    ).fetchall()
    return render_template("submit_letter.html", recent_matches=recent_matches)


@app.route("/admin", methods=["GET", "POST"])
def admin_dashboard():
    db = get_db()

    if request.method == "POST":
        action = request.form.get("action")
        target_id = request.form.get("target_id", type=int)

        if action == "update_match":
            status = request.form.get("status")
            db.execute("UPDATE matches SET status = ? WHERE id = ?", (status, target_id))
        elif action == "flag_user":
            db.execute("UPDATE participants SET flagged = 1, status = 'flagged' WHERE id = ?", (target_id,))
        elif action == "remove_user":
            db.execute("UPDATE participants SET status = 'removed' WHERE id = ?", (target_id,))

        db.commit()
        flash("Admin update applied.", "success")
        return redirect(url_for("admin_dashboard"))

    participants = db.execute(
        "SELECT id, alias, email, letter_preference, status, flagged, created_at FROM participants ORDER BY created_at DESC"
    ).fetchall()
    matches = db.execute(
        """
        SELECT m.id, m.topic_slug, m.status, m.created_at,
               p1.alias AS alias_a,
               p2.alias AS alias_b
        FROM matches m
        JOIN participants p1 ON m.participant_a_id = p1.id
        JOIN participants p2 ON m.participant_b_id = p2.id
        ORDER BY m.created_at DESC
        """
    ).fetchall()
    letters = db.execute(
        """
        SELECT l.id, l.match_id, l.body_text, l.file_name, l.created_at, p.alias
        FROM letters l
        JOIN participants p ON p.id = l.participant_id
        ORDER BY l.created_at DESC
        """
    ).fetchall()

    return render_template("admin.html", participants=participants, matches=matches, letters=letters, topics=TOPIC_BY_SLUG)


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
