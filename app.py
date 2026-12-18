import os
import sqlite3
from datetime import date, datetime
from pathlib import Path

from flask import Flask, abort, flash, g, redirect, render_template, request, url_for
from werkzeug.utils import secure_filename

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "static" / "uploads"
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-only-change-me"),
        DATABASE=os.environ.get("DATABASE_PATH", str(Path(app.instance_path) / "findit.sqlite")),
        UPLOAD_FOLDER=os.environ.get("UPLOAD_FOLDER", str(UPLOAD_DIR)),
        MAX_CONTENT_LENGTH=5 * 1024 * 1024,
    )
    if test_config:
        app.config.update(test_config)

    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    Path(app.config["UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)

    def get_db():
        if "db" not in g:
            db_path = app.config["DATABASE"]
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)
            g.db = sqlite3.connect(db_path)
            g.db.row_factory = sqlite3.Row
            g.db.execute("PRAGMA foreign_keys = ON")
        return g.db

    @app.teardown_appcontext
    def close_db(_error=None):
        db = g.pop("db", None)
        if db is not None:
            db.close()

    def init_db():
        db = get_db()
        db.executescript("""
            CREATE TABLE IF NOT EXISTS communities (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                slug TEXT NOT NULL UNIQUE,
                description TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                community_id INTEGER NOT NULL,
                report_type TEXT NOT NULL CHECK(report_type IN ('Lost', 'Found')),
                title TEXT NOT NULL,
                category TEXT NOT NULL,
                description TEXT NOT NULL,
                location TEXT NOT NULL,
                incident_date TEXT NOT NULL,
                contact_email TEXT NOT NULL,
                image_filename TEXT,
                status TEXT NOT NULL DEFAULT 'Open'
                    CHECK(status IN ('Open', 'Resolved')),
                created_at TEXT NOT NULL,
                FOREIGN KEY (community_id) REFERENCES communities(id)
            );
            CREATE INDEX IF NOT EXISTS idx_reports_community_status
                ON reports(community_id, status);
            CREATE INDEX IF NOT EXISTS idx_reports_created
                ON reports(created_at);
        """)
        db.commit()

    def seed_demo_communities():
        db = get_db()
        examples = [
            ("FindIt Demo School", "demo-school", "A sample school community."),
            ("FindIt Demo Church", "demo-church", "A sample church community."),
            ("FindIt Demo Organisation", "demo-organisation", "A sample organisation."),
        ]
        for name, slug, description in examples:
            db.execute(
                """INSERT OR IGNORE INTO communities (name, slug, description, created_at)
                   VALUES (?, ?, ?, ?)""",
                (name, slug, description, datetime.utcnow().isoformat()),
            )
        db.commit()

    def get_community(slug):
        community = get_db().execute(
            "SELECT * FROM communities WHERE slug = ?", (slug,)
        ).fetchone()
        if community is None:
            abort(404)
        return community

    def allowed_file(filename):
        return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

    @app.route("/")
    def home():
        communities = get_db().execute(
            "SELECT * FROM communities ORDER BY name"
        ).fetchall()
        return render_template("home.html", communities=communities)

    @app.route("/c/<slug>")
    def community_home(slug):
        community = get_community(slug)
        search = request.args.get("q", "").strip()
        report_type = request.args.get("type", "").strip()
        category = request.args.get("category", "").strip()
        sql = """SELECT * FROM reports
                 WHERE community_id = ? AND status = 'Open'"""
        values = [community["id"]]
        if search:
            sql += " AND (title LIKE ? OR description LIKE ? OR location LIKE ?)"
            term = f"%{search}%"
            values.extend([term, term, term])
        if report_type in ("Lost", "Found"):
            sql += " AND report_type = ?"
            values.append(report_type)
        if category:
            sql += " AND category = ?"
            values.append(category)
        sql += " ORDER BY created_at DESC"
        reports = get_db().execute(sql, values).fetchall()
        return render_template(
            "index.html", community=community, items=reports, q=search,
            selected_type=report_type, selected_category=category
        )

    @app.route("/c/<slug>/report", methods=["GET", "POST"])
    def create_report(slug):
        community = get_community(slug)
        if request.method == "POST":
            report_type = request.form.get("report_type", "")
            title = request.form.get("title", "").strip()
            category = request.form.get("category", "").strip()
            description = request.form.get("description", "").strip()
            location = request.form.get("location", "").strip()
            incident_date = request.form.get("incident_date", "")
            contact_email = request.form.get("contact_email", "").strip()
            image = request.files.get("image")
            if (report_type not in ("Lost", "Found") or not title or not category
                    or not description or not location or not incident_date
                    or not contact_email):
                flash("Please complete all required fields.", "error")
                return redirect(url_for("create_report", slug=slug))
            image_filename = None
            if image and image.filename:
                if not allowed_file(image.filename):
                    flash("Please upload a JPG, PNG or WEBP image.", "error")
                    return redirect(url_for("create_report", slug=slug))
                safe_name = secure_filename(image.filename)
                image_filename = f"{datetime.utcnow().strftime('%Y%m%d%H%M%S%f')}_{safe_name}"
                image.save(Path(app.config["UPLOAD_FOLDER"]) / image_filename)
            db = get_db()
            db.execute("""
                INSERT INTO reports
                (community_id, report_type, title, category, description, location,
                 incident_date, contact_email, image_filename, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                community["id"], report_type, title, category, description, location,
                incident_date, contact_email, image_filename, datetime.utcnow().isoformat()
            ))
            db.commit()
            flash("Your report has been added to this community.", "success")
            return redirect(url_for("community_home", slug=slug))
        return render_template("report.html", community=community, today=date.today().isoformat())

    @app.route("/c/<slug>/report/<int:report_id>")
    def report_detail(slug, report_id):
        community = get_community(slug)
        item = get_db().execute(
            "SELECT * FROM reports WHERE id = ? AND community_id = ?",
            (report_id, community["id"])
        ).fetchone()
        if item is None:
            abort(404)
        return render_template("detail.html", community=community, item=item)

    @app.errorhandler(413)
    def too_large(_error):
        flash("That image is too large. Maximum size is 5 MB.", "error")
        return redirect(request.referrer or url_for("home"))

    with app.app_context():
        init_db()
        seed_demo_communities()
    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
