"""Teacher accounts, student records and session-based role checks."""
import hashlib, hmac, re, secrets
from datetime import datetime
from nicegui import app, ui
from utils import json_manager as db

DEFAULT_USER, DEFAULT_PASSWORD = "admin", "admin123"

def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def _hash(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 200_000).hex()

def add_teacher(username, password, must_change=False):
    username = (username or "").strip().lower()
    if not re.fullmatch(r"[a-z0-9_.-]{3,30}", username):
        raise ValueError("Username: 3-30 letters, digits, dot, dash or underscore")
    if len(password or "") < 8:
        raise ValueError("Password needs at least 8 characters")
    salt = secrets.token_hex(16)
    with db.edit("teachers") as teachers:
        if any(t["username"] == username for t in teachers):
            raise ValueError("That username already exists")
        teachers.append({"username": username, "salt": salt, "password_hash": _hash(password, salt),
                         "must_change": must_change, "created_at": now()})

def init_teacher():
    if not db.load("teachers"):
        add_teacher(DEFAULT_USER, DEFAULT_PASSWORD, must_change=True)

def check_teacher(username, password):
    username = (username or "").strip().lower()
    for t in db.load("teachers"):
        if t["username"] == username and hmac.compare_digest(t["password_hash"], _hash(password or "", t["salt"])):
            return t
    return None

def change_password(username, password):
    if len(password or "") < 8 or password == DEFAULT_PASSWORD:
        raise ValueError("Choose a new password of at least 8 characters")
    salt = secrets.token_hex(16)
    with db.edit("teachers") as teachers:
        for t in teachers:
            if t["username"] == username:
                t.update(salt=salt, password_hash=_hash(password, salt), must_change=False)

def normalise_roll(roll):
    roll = (roll or "").strip().upper()
    if not re.fullmatch(r"[A-Z0-9-]{1,20}", roll):
        raise ValueError("Roll number: 1-20 letters, digits or dashes")
    return roll

def find_student(roll):
    return next((s for s in db.load("students") if s["roll_number"] == roll), None)

def register_student(roll, name):
    name = " ".join((name or "").split())
    if not 2 <= len(name) <= 60:
        raise ValueError("Enter your name (2-60 characters)")
    with db.edit("students") as students:
        found = next((s for s in students if s["roll_number"] == roll), None)
        if not found:
            found = {"roll_number": roll, "student_name": name, "registered_at": now()}
            students.append(found)
    return found

def require(role):
    """Page guard. Returns False and redirects if the session lacks the role."""
    if app.storage.user.get("role") != role:
        ui.navigate.to("/")
        return False
    if role == "teacher" and app.storage.user.get("must_change"):
        ui.navigate.to("/password")
        return False
    return True

def logout():
    app.storage.user.clear()
    ui.navigate.to("/")
