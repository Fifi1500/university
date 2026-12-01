import os
from functools import wraps
from hmac import compare_digest

from dotenv import load_dotenv
from flask import (Flask, abort, flash, redirect, render_template,
                   request, session, url_for)

from db import get_connection

load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-secret")


# ---------- Database helpers ----------

def fetch_all(sql, params=None):
    """Run a SELECT query and return all rows."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            return cur.fetchall()
    finally:
        conn.close()


def fetch_one(sql, params=None):
    """Run a SELECT query and return one row (or None)."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            return cur.fetchone()
    finally:
        conn.close()


def execute(sql, params=None):
    """Run an INSERT, UPDATE or DELETE query and save the change."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params)
        conn.commit()
    finally:
        conn.close()


# ---------- Authentication ----------

def login_required(view):
    """Redirect to the login page if the administrator is not logged in."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("admin"):
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


def credentials_are_valid(username, password):
    expected_user = os.environ.get("ADMIN_USERNAME", "")
    expected_pass = os.environ.get("ADMIN_PASSWORD", "")
    return (compare_digest(username.encode(), expected_user.encode())
            and compare_digest(password.encode(), expected_pass.encode()))


# ---------- Public pages ----------

@app.route("/")
def home():
    announcements = fetch_all(
        "SELECT id, title, content, created_at FROM announcements "
        "ORDER BY created_at DESC LIMIT 3"
    )
    departments = fetch_all(
        "SELECT id, name, description FROM departments ORDER BY name LIMIT 4"
    )
    return render_template("home.html", announcements=announcements, departments=departments)

@app.route("/departments")
def departments():
    rows = fetch_all("SELECT id, name, description FROM departments ORDER BY name")
    return render_template("departments.html", departments=rows)


@app.route("/news")
def news():
    rows = fetch_all(
        "SELECT id, title, content, created_at FROM announcements "
        "ORDER BY created_at DESC"
    )
    return render_template("news.html", announcements=rows)


# ---------- Login / logout ----------

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        if credentials_are_valid(username, password):
            session["admin"] = True
            flash("Logged in successfully.")
            return redirect(url_for("admin"))
        flash("Invalid username or password.")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.")
    return redirect(url_for("home"))


# ---------- Administration (protected) ----------

@app.route("/admin")
@login_required
def admin():
    rows = fetch_all(
        "SELECT id, title, created_at FROM announcements ORDER BY created_at DESC"
    )
    return render_template("admin.html", announcements=rows)


@app.route("/admin/new", methods=["GET", "POST"])
@login_required
def admin_new():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        content = request.form.get("content", "").strip()
        if not title or not content or len(title) > 200:
            flash("Title (max 200 characters) and content are required.")
            return render_template("announcement_form.html",
                                   page_title="Add announcement",
                                   announcement={"title": title, "content": content})
        execute("INSERT INTO announcements (title, content) VALUES (%s, %s)",
                (title, content))
        flash("Announcement added.")
        return redirect(url_for("admin"))
    return render_template("announcement_form.html",
                           page_title="Add announcement", announcement=None)


@app.route("/admin/edit/<int:announcement_id>", methods=["GET", "POST"])
@login_required
def admin_edit(announcement_id):
    announcement = fetch_one(
        "SELECT id, title, content FROM announcements WHERE id = %s",
        (announcement_id,),
    )
    if announcement is None:
        abort(404)
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        content = request.form.get("content", "").strip()
        if not title or not content or len(title) > 200:
            flash("Title (max 200 characters) and content are required.")
            return render_template("announcement_form.html",
                                   page_title="Edit announcement",
                                   announcement={"title": title, "content": content})
        execute("UPDATE announcements SET title = %s, content = %s WHERE id = %s",
                (title, content, announcement_id))
        flash("Announcement updated.")
        return redirect(url_for("admin"))
    return render_template("announcement_form.html",
                           page_title="Edit announcement",
                           announcement=announcement)


@app.route("/admin/delete/<int:announcement_id>", methods=["POST"])
@login_required
def admin_delete(announcement_id):
    execute("DELETE FROM announcements WHERE id = %s", (announcement_id,))
    flash("Announcement deleted.")
    return redirect(url_for("admin"))


if __name__ == "__main__":
    app.run(debug=True)