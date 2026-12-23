from nicegui import app, ui
from pages import results
from pages.common import attempt_safely, confirm, frame, stat, table
from utils import auth, exam_manager as em, json_manager as db, result_manager as rm

@ui.page("/student")
def student_page():
    if not auth.require("student"):
        return
    rm.submit_expired()
    roll, name = app.storage.user["roll"], app.storage.user["name"]
    frame("Student dashboard", f"{name} ({roll})")
    mine = [r for r in rm.results() if r["roll_number"] == roll]
    exams = [e for e in em.all_exams() if e["active"]]
    taken = {r["exam_id"] for r in mine}

    def begin(code):
        exam = em.find_by_code(code)
        if not exam:
            ui.notify("No active examination has that code", type="negative")
            return
        running = rm.get_attempt(roll, exam["exam_id"])

        def go():
            if attempt_safely(lambda: rm.start(roll, name, exam["exam_id"])):
                app.storage.user["exam_id"] = exam["exam_id"]
                ui.navigate.to("/exam")
        if running:
            go()
        elif exam["exam_id"] in taken:
            ui.notify("You have already taken this examination", type="warning")
        else:
            confirm(f"{exam['name']}: {exam['question_count']} questions, {exam['duration']} minutes, "
                    f"{em.maximum_marks(exam)} marks. One attempt only. The timer keeps running if you "
                    "refresh or close the page, and your saved answers are submitted when time ends. Start now?", go)

    with ui.row().classes("w-full"):
        stat("Student", name)
        stat("Roll number", roll)
        stat("Available examinations", sum(e["exam_id"] not in taken for e in exams))
        stat("Attempted", len(mine))
    with ui.row().classes("items-center"):
        code = ui.input("Examination code")
        ui.button("Start examination", on_click=lambda: begin(code.value))
    fields = {"name": "Examination", "code": "Code", "questions": "Questions", "duration": "Minutes",
              "marks": "Maximum marks", "status": "Status"}
    table(fields, [{"name": e["name"], "code": e["code"], "questions": e["question_count"],
                    "duration": e["duration"], "marks": em.maximum_marks(e),
                    "status": "Attempted" if e["exam_id"] in taken else
                    "In progress" if rm.get_attempt(roll, e["exam_id"]) else "Not attempted"} for e in exams],
          row_key="code")
    ui.label("Previous results").classes("text-lg font-bold")
    for r in mine[::-1]:
        def view(r=r):
            app.storage.user["exam_id"] = r["exam_id"]
            ui.navigate.to("/result")
        ui.button(f"{r['exam_name']}: {r['percentage']}% ({r['status']})", on_click=view).props("outline")
    if not mine:
        ui.label("Your results will appear here after your first examination.")

@ui.page("/result")
def result_page():
    if not auth.require("student"):
        return
    frame("Result", app.storage.user["name"])
    result = rm.get_result(app.storage.user["roll"], app.storage.user.get("exam_id"))
    ui.button("Back to dashboard", on_click=lambda: ui.navigate.to("/student")).props("outline")
    if result:
        results.detail(result, db.settings()["show_answer_review"])
