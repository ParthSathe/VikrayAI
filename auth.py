from functools import wraps
from flask import session, redirect, url_for, flash
from werkzeug.security import generate_password_hash, check_password_hash

def setup_users(conn):
    conn.execute("""CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT NOT NULL UNIQUE,
        password_hash TEXT NOT NULL
    )""")

def add_user(conn, name, email, password):
    conn.execute("INSERT INTO users(name,email,password_hash) VALUES(?,?,?)",
                 (name.strip(), email.strip().lower(), generate_password_hash(password)))

def verify_user(conn, email, password):
    user = conn.execute("SELECT * FROM users WHERE email=?", (email.strip().lower(),)).fetchone()
    if user and check_password_hash(user["password_hash"], password):
        return user
    return None

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first.")
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper
