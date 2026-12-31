from datetime import datetime
from pathlib import Path
import sqlite3
import time

from flask import Flask, render_template, request, redirect, flash, session, send_file, url_for
from werkzeug.utils import secure_filename

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from auth import setup_users, add_user, verify_user, login_required
from analysis import load_data, get_summary, ReportError, ALLOWED_EXTENSIONS, DATA as SAMPLE_CSV

BASE_DIR = Path(__file__).parent
app = Flask(__name__)
app.secret_key = "replace-with-a-long-random-secret"
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # 10 MB max report upload

DB = str(BASE_DIR / "analysts.db")
UPLOAD_DIR = BASE_DIR / "uploads"
CHARTS_DIR = Path(app.static_folder) / "charts"


def db():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    return c


def init():
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    with db() as c:
        setup_users(c)
        c.execute(
            """CREATE TABLE IF NOT EXISTS user_reports(
                user_id INTEGER PRIMARY KEY,
                original_filename TEXT NOT NULL,
                stored_path TEXT NOT NULL,
                uploaded_at TEXT NOT NULL,
                row_count INTEGER NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            )"""
        )


def _render_chart(months_series, out_path):
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(9, 4.6), facecolor="#362016")
    ax.set_facecolor("#362016")
    months_series.plot(kind="bar", ax=ax, color="#fb923c", edgecolor="#fed7aa", linewidth=0.5)
    ax.set_title("Monthly revenue", color="#fff7ed", fontsize=14, pad=14, weight="bold")
    ax.set_ylabel("INR", color="#f4c9ad")
    ax.tick_params(axis="x", colors="#f4c9ad", labelrotation=0)
    ax.tick_params(axis="y", colors="#f4c9ad")
    ax.grid(axis="y", color="#8b5a42", alpha=0.28, linewidth=0.7)
    ax.set_axisbelow(True)
    for spine in ax.spines.values():
        spine.set_color("#76503d")
    fig.tight_layout()
    fig.savefig(out_path, facecolor=fig.get_facecolor(), edgecolor="none", dpi=160)
    plt.close(fig)


@app.errorhandler(413)
def file_too_large(_err):
    flash("Report file is too large. Maximum allowed size is 10 MB.")
    return redirect("/")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        if not name or not email or len(password) < 8:
            flash("Enter your name, email and a password of at least 8 characters.")
        else:
            try:
                with db() as c:
                    add_user(c, name, email, password)
                flash("Account created. Please log in.")
                return redirect("/login")
            except sqlite3.IntegrityError:
                flash("This email is already registered.")
    return render_template(
        "auth.html",
        mode="register",
        brand="VikrayAI",
        eyebrow="VIKRAY · AI SALES INTELLIGENCE",
        tagline="Forecast sales. Discover growth opportunities.",
    )


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        with db() as c:
            user = verify_user(c, request.form.get("email", ""), request.form.get("password", ""))
        if user:
            session.clear()
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            return redirect("/")
        flash("Invalid email or password.")
    return render_template(
        "auth.html",
        mode="login",
        brand="VikrayAI",
        eyebrow="VIKRAY · AI SALES INTELLIGENCE",
        tagline="Forecast sales. Discover growth opportunities.",
    )


@app.post("/logout")
def logout():
    session.clear()
    flash("You have logged out.")
    return redirect("/login")


@app.post("/upload")
@login_required
def upload_report():
    file = request.files.get("report")
    if not file or not file.filename:
        flash("Please choose a sales report file to upload.")
        return redirect("/")

    safe_name = secure_filename(file.filename)
    ext = Path(safe_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        flash(
            "Unsupported file format. Please upload CSV, TSV, TXT, Excel (.xlsx/.xlsm/.xls), or JSON (.json/.jsonl/.ndjson)."
        )
        return redirect("/")

    uid = session["user_id"]
    user_dir = UPLOAD_DIR / f"user_{uid}"
    user_dir.mkdir(parents=True, exist_ok=True)
    temp_path = user_dir / f"pending_{int(time.time())}{ext}"
    file.save(temp_path)

    try:
        df = load_data(temp_path)
        final_path = user_dir / f"report{ext}"
        # Remove any previous uploaded report for this user
        for old in user_dir.glob("report.*"):
            if old != temp_path:
                old.unlink(missing_ok=True)
        temp_path.replace(final_path)

        uploaded_at = datetime.now().strftime("%d %b %Y, %I:%M %p")
        with db() as c:
            c.execute(
                """INSERT INTO user_reports(user_id, original_filename, stored_path, uploaded_at, row_count)
                   VALUES(?,?,?,?,?)
                   ON CONFLICT(user_id) DO UPDATE SET
                     original_filename=excluded.original_filename,
                     stored_path=excluded.stored_path,
                     uploaded_at=excluded.uploaded_at,
                     row_count=excluded.row_count""",
                (uid, file.filename, str(final_path), uploaded_at, int(len(df))),
            )
        flash(f"Report '{file.filename}' analyzed successfully ({len(df)} valid rows).")
    except ReportError as exc:
        temp_path.unlink(missing_ok=True)
        flash(str(exc))
    except Exception as exc:
        temp_path.unlink(missing_ok=True)
        flash(f"Could not analyze the uploaded report: {exc}")

    return redirect("/")


@app.post("/reset-report")
@login_required
def reset_report():
    uid = session["user_id"]
    with db() as c:
        row = c.execute("SELECT stored_path FROM user_reports WHERE user_id=?", (uid,)).fetchone()
        c.execute("DELETE FROM user_reports WHERE user_id=?", (uid,))
    if row:
        Path(row["stored_path"]).unlink(missing_ok=True)
    chart_path = CHARTS_DIR / f"monthly_user_{uid}.png"
    chart_path.unlink(missing_ok=True)
    flash("Switched back to the built-in sample sales dataset.")
    return redirect("/")


@app.get("/sample-template")
@login_required
def sample_template():
    return send_file(SAMPLE_CSV, as_attachment=True, download_name="vikrayai_sample_sales_report.csv")


@app.route("/")
@login_required
def home():
    init()
    uid = session["user_id"]
    with db() as c:
        report = c.execute("SELECT * FROM user_reports WHERE user_id=?", (uid,)).fetchone()

    active_report = None
    data_path = None
    if report and Path(report["stored_path"]).exists():
        try:
            df = load_data(report["stored_path"])
            active_report = dict(report)
            data_path = report["stored_path"]
        except ReportError as exc:
            flash(f"Saved report could not be reloaded ({exc}). Showing sample data instead.")
            df = load_data()
    else:
        df = load_data()

    s = get_summary(df)
    if active_report:
        chart_rel = f"charts/monthly_user_{uid}.png"
        chart_file = CHARTS_DIR / f"monthly_user_{uid}.png"
    else:
        chart_rel = "monthly.png"
        chart_file = Path(app.static_folder) / "monthly.png"

    _render_chart(s["months"], chart_file)
    chart_url = f"{url_for('static', filename=chart_rel)}?v={int(time.time())}"

    return render_template(
        "index.html",
        s=s,
        products=list(s["products"].items()),
        regions=list(s["regions"].items()),
        categories=list(s["categories"].items()),
        chart_url=chart_url,
        active_report=active_report,
    )


if __name__ == "__main__":
    init()
    app.run(debug=True)
