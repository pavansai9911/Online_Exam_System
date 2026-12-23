"""All JSON file access. A process-wide lock plus atomic replace protects writes."""
import json, os, tempfile, threading
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOCK = threading.RLock()
SETTINGS = {"app_title": "Online Examination Portal", "port": 8080, "default_questions": 10,
            "options_per_question": 4, "default_marks": 1, "default_duration": 10,
            "default_pass_percentage": 40, "show_answer_review": True}
FILES = {"teachers": "data", "students": "data", "exams": "data", "student_marks": "data",
         "attempts": "data", "settings": "config"}

def _path(name):
    return ROOT / FILES[name] / f"{name}.json"

def load(name):
    with LOCK:
        with open(_path(name), encoding="utf-8") as f:
            return json.load(f)

def save(name, data):
    with LOCK:
        path = _path(name)
        path.parent.mkdir(exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        os.replace(tmp, path)

@contextmanager
def edit(name):
    """Read, modify and write under one lock. Nothing is written if an error is raised."""
    with LOCK:
        data = load(name)
        yield data
        save(name, data)

def init_files():
    for name in FILES:
        if not _path(name).exists():
            save(name, SETTINGS if name == "settings" else [])

def settings():
    return {**SETTINGS, **load("settings")}
