"""Exam creation, validation and lookup."""
import uuid
from utils import json_manager as db

def all_exams():
    return db.load("exams")

def get_exam(exam_id):
    return next((e for e in all_exams() if e["exam_id"] == exam_id), None)

def find_by_code(code):
    code = (code or "").strip().upper()
    return next((e for e in all_exams() if e["code"] == code and e["active"]), None)

def maximum_marks(exam):
    return exam["question_count"] * exam["marks_per_question"]

def validate(exam):
    exam["name"] = (exam.get("name") or "").strip()
    exam["code"] = (exam.get("code") or "").strip().upper()
    if not exam["name"] or not exam["code"]:
        raise ValueError("Exam name and code are required")
    for key, low, high in (("duration", 1, 600), ("question_count", 1, 200),
                           ("marks_per_question", 1, 100), ("pass_percentage", 0, 100)):
        value = exam.get(key)
        if value is None or value != int(value) or not low <= value <= high:
            raise ValueError(f"{key.replace('_', ' ').capitalize()} must be a whole number from {low} to {high}")
        exam[key] = int(value)
    size = db.settings()["options_per_question"]
    for i, q in enumerate(exam["questions"], 1):
        q["text"] = q["text"].strip()
        q["options"] = [o.strip() for o in q["options"]]
        q["correct"] = (q["correct"] or "").strip()
        if not q["text"] or len(q["options"]) != size or not all(q["options"]):
            raise ValueError(f"Question {i}: enter the question and all {size} options")
        if len(set(q["options"])) != size:
            raise ValueError(f"Question {i}: options must be different")
        if q["correct"] not in q["options"]:
            raise ValueError(f"Question {i}: select the correct answer")
    if exam["active"] and len(exam["questions"]) != exam["question_count"]:
        raise ValueError(f"To activate, add exactly {exam['question_count']} questions "
                         f"(now {len(exam['questions'])})")

def save_exam(exam):
    validate(exam)
    with db.edit("exams") as exams:
        if any(e["code"] == exam["code"] and e["exam_id"] != exam.get("exam_id") for e in exams):
            raise ValueError("That exam code is already in use")
        if not exam.get("exam_id"):
            exam["exam_id"] = "EXAM-" + uuid.uuid4().hex[:8].upper()
            exams.append(exam)
        else:
            exams[:] = [exam if e["exam_id"] == exam["exam_id"] else e for e in exams]

def set_active(exam_id, active):
    exam = get_exam(exam_id)
    exam["active"] = active
    save_exam(exam)

def delete_exam(exam_id):
    with db.edit("exams") as exams:
        exams[:] = [e for e in exams if e["exam_id"] != exam_id]
