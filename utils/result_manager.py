"""Attempts, server-side timer, scoring and one-attempt enforcement."""
import random, time
from utils import json_manager as db
from utils.auth import now
from utils.exam_manager import get_exam

GRACE = 3  # seconds allowed for network delay

def results():
    return db.load("student_marks")

def get_result(roll, exam_id):
    return next((r for r in results() if r["roll_number"] == roll and r["exam_id"] == exam_id), None)

def get_attempt(roll, exam_id):
    return next((a for a in db.load("attempts") if a["roll_number"] == roll and a["exam_id"] == exam_id), None)

def start(roll, name, exam_id):
    """Create an attempt, or return the one in progress (the deadline never restarts)."""
    with db.LOCK:
        if get_result(roll, exam_id):
            raise ValueError("You have already taken this examination")
        attempt = get_attempt(roll, exam_id)
        if attempt:
            return attempt
        exam = get_exam(exam_id)
        if not exam or not exam["active"]:
            raise ValueError("This examination is not available")
        paper = [{**q, "id": str(i), "options": random.sample(q["options"], len(q["options"]))}
                 for i, q in enumerate(exam["questions"])]
        random.shuffle(paper)
        attempt = {"roll_number": roll, "student_name": name, "exam_id": exam_id, "exam_name": exam["name"],
                   "marks_per_question": exam["marks_per_question"], "pass_percentage": exam["pass_percentage"],
                   "deadline": time.time() + exam["duration"] * 60, "paper": paper, "answers": {}}
        with db.edit("attempts") as attempts:
            attempts.append(attempt)
        return attempt

def save_answer(roll, exam_id, qid, value):
    with db.edit("attempts") as attempts:
        for a in attempts:
            if (a["roll_number"], a["exam_id"]) == (roll, exam_id) and time.time() <= a["deadline"] + GRACE:
                if any(q["id"] == qid and value in q["options"] for q in a["paper"]):
                    a["answers"][qid] = value
                    return True
    return False

def submit(roll, exam_id):
    """Score the saved answers once. Safe to call repeatedly."""
    with db.LOCK:
        done = get_result(roll, exam_id)
        attempt = get_attempt(roll, exam_id)
        if not done and attempt:
            paper, answers = attempt["paper"], attempt["answers"]
            correct = sum(answers.get(q["id"]) == q["correct"] for q in paper)
            marks = correct * attempt["marks_per_question"]
            maximum = len(paper) * attempt["marks_per_question"]
            percentage = round(100 * marks / maximum, 2)
            done = {k: attempt[k] for k in ("roll_number", "student_name", "exam_id", "exam_name", "paper", "answers")}
            done.update(total_questions=len(paper), correct_answers=correct,
                        wrong_answers=len(answers) - correct, unanswered=len(paper) - len(answers),
                        marks=marks, maximum_marks=maximum, percentage=percentage,
                        status="Pass" if percentage >= attempt["pass_percentage"] else "Fail", submitted_at=now())
            with db.edit("student_marks") as rows:
                rows.append(done)
        if attempt:
            with db.edit("attempts") as attempts:
                attempts[:] = [a for a in attempts if (a["roll_number"], a["exam_id"]) != (roll, exam_id)]
        return done

def submit_expired():
    for a in db.load("attempts"):
        if time.time() > a["deadline"] + GRACE:
            submit(a["roll_number"], a["exam_id"])
