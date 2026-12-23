import copy
from nicegui import app, ui
from pages import results
from pages.common import attempt_safely, confirm, frame, stat, table
from utils import auth, exam_manager as em, json_manager as db

def preview(exam):
    with ui.dialog() as dialog, ui.card().classes("w-[700px] max-w-full"):
        ui.label(f"{exam['name']} ({exam['code']})").classes("text-xl font-bold")
        ui.label(f"{exam['duration']} minutes, pass at {exam['pass_percentage']}%")
        ui.label(exam["description"])
        for i, q in enumerate(exam["questions"], 1):
            ui.label(f"{i}. {q['text']}").classes("font-bold whitespace-pre-wrap")
            for option in q["options"]:
                ui.label(("✔ " if option == q["correct"] else "○ ") + option)
        ui.button("Close", on_click=dialog.close)
    dialog.open()

@ui.page("/teacher")
def teacher_page():
    if not auth.require("teacher"):
        return
    frame("Teacher dashboard", app.storage.user["name"])
    with ui.left_drawer().classes("bg-white"):
        with ui.tabs().props("vertical").classes("w-full") as tabs:
            for name, icon in (("Overview", "dashboard"), ("Examinations", "quiz"),
                               ("Results", "insights"), ("Teachers", "group")):
                ui.tab(name, icon=icon)
    tabs.on_value_change(lambda e: app.storage.user.update(tab=e.value))
    exams, rows = em.all_exams(), db.load("student_marks")
    with ui.tab_panels(tabs, value=app.storage.user.get("tab", "Overview")).classes("w-full bg-transparent"):
        with ui.tab_panel("Overview"):
            with ui.row().classes("w-full"):
                stat("Examinations", len(exams))
                stat("Active", sum(e["active"] for e in exams))
                stat("Registered students", len(db.load("students")))
                stat("Submitted attempts", len(rows))
            ui.label("Recent submissions").classes("text-lg font-bold")
            fields = {k: results.FIELDS[k] for k in ("roll_number", "student_name", "exam_name", "percentage", "status", "submitted_at")}
            table(fields, [{k: r[k] for k in fields} for r in rows[::-1][:10]])
        with ui.tab_panel("Examinations"):
            ui.button("Create examination", icon="add", on_click=lambda: ui.navigate.to("/teacher/exam/new"))
            for exam in exams:
                exam_card(exam, sum(r["exam_id"] == exam["exam_id"] for r in rows))
        with ui.tab_panel("Results"):
            results.teacher_panel()
        with ui.tab_panel("Teachers"):
            table({"username": "Username", "created_at": "Added"},
                  [{"username": t["username"], "created_at": t["created_at"]} for t in db.load("teachers")])
            user = ui.input("New username")
            password = ui.input("Temporary password", password=True)

            def add():
                if auth.require("teacher") and attempt_safely(lambda: auth.add_teacher(user.value, password.value, True)):
                    ui.navigate.reload()
            ui.button("Add teacher", on_click=add)

def exam_card(exam, taken):
    def change(action):
        if auth.require("teacher") and attempt_safely(action):
            ui.navigate.reload()
    with ui.card().classes("w-full"):
        ui.label(f"{exam['name']} ({exam['code']})").classes("text-lg font-bold")
        ui.label(f"{len(exam['questions'])}/{exam['question_count']} questions, {exam['duration']} min, "
                 f"{em.maximum_marks(exam)} marks, {taken} submissions")
        with ui.row().classes("items-center"):
            ui.switch("Active", value=exam["active"],
                      on_change=lambda e: change(lambda: em.set_active(exam["exam_id"], e.value)))
            ui.button("Preview", on_click=lambda: preview(exam)).props("outline")
            ui.button("Edit", on_click=lambda: ui.navigate.to(f"/teacher/exam/{exam['exam_id']}")).props("outline")
            ui.button("Delete", color="negative", on_click=lambda: confirm(
                f"Delete {exam['name']}? Submitted results are kept.",
                lambda: change(lambda: em.delete_exam(exam["exam_id"])))).props("outline")

@ui.page("/teacher/exam/{exam_id}")
def exam_editor(exam_id: str):
    if not auth.require("teacher"):
        return
    s = db.settings()
    exam = copy.deepcopy(em.get_exam(exam_id)) or {
        "name": "", "code": "", "description": "", "duration": s["default_duration"],
        "question_count": s["default_questions"], "marks_per_question": s["default_marks"],
        "pass_percentage": s["default_pass_percentage"], "active": False, "questions": []}
    frame("Examination editor", app.storage.user["name"])
    with ui.card().classes("w-full max-w-3xl mx-auto"):
        for key, label in (("name", "Examination name"), ("code", "Unique examination code"), ("description", "Description (optional)")):
            ui.input(label).classes("w-full").bind_value(exam, key)
        with ui.row():
            for key, label in (("duration", "Duration (minutes)"), ("question_count", "Number of questions"),
                               ("marks_per_question", "Marks per question"), ("pass_percentage", "Passing %")):
                ui.number(label).classes("w-40").bind_value(exam, key)
        ui.switch("Active (visible to students)").bind_value(exam, "active")

    def blank():
        return {"text": "", "options": [""] * s["options_per_question"], "correct": None}

    if not exam["questions"]:
        exam["questions"] = [blank()]

    @ui.refreshable
    def questions():
        for i, q in enumerate(exam["questions"]):
            with ui.card().classes("w-full max-w-3xl mx-auto"):
                with ui.row().classes("w-full justify-between"):
                    ui.label(f"Question {i + 1}").classes("font-bold")

                    def remove(index=i):
                        exam["questions"].pop(index)
                        questions.refresh()
                    ui.button(icon="delete", on_click=remove).props("flat color=negative")
                ui.textarea("Question text").classes("w-full").bind_value(q, "text")
                for n in range(len(q["options"])):
                    ui.input(f"Option {chr(65 + n)}", value=q["options"][n],
                             on_change=lambda e, q=q, n=n: q["options"].__setitem__(n, e.value)).classes("w-full")
                if "picked" not in q:
                    q["picked"] = q["options"].index(q["correct"]) if q["correct"] in q["options"] else None
                ui.label("Correct option")
                ui.radio({n: chr(65 + n) for n in range(len(q["options"]))}).props("inline").bind_value(q, "picked")

    questions()

    def add_question():
        exam["questions"].append(blank())
        questions.refresh()

    def collect():
        data = copy.deepcopy(exam)
        for q in data["questions"]:
            picked = q.pop("picked", None)
            q["correct"] = q["options"][picked] if picked is not None else None
        return data

    def save():
        if auth.require("teacher") and attempt_safely(lambda: em.save_exam(collect())):
            app.storage.user["tab"] = "Examinations"
            ui.navigate.to("/teacher")

    with ui.row().classes("mx-auto"):
        ui.button("Add question", icon="add", on_click=add_question)
        ui.button("Preview", on_click=lambda: preview(collect())).props("outline")
        ui.button("Save examination", icon="save", on_click=save)
        ui.button("Cancel", on_click=lambda: ui.navigate.to("/teacher")).props("flat")
