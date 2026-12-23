"""Result view shared by students and teachers, plus the teacher's analytics panel."""
from nicegui import ui
from pages.common import stat, table
from utils import json_manager as db, result_manager as rm

FIELDS = {"roll_number": "Roll no.", "student_name": "Name", "exam_name": "Examination",
          "total_questions": "Questions", "correct_answers": "Correct", "wrong_answers": "Wrong",
          "unanswered": "Unanswered", "marks": "Marks", "maximum_marks": "Maximum",
          "percentage": "%", "status": "Result", "submitted_at": "Submitted"}

def detail(result, review=True):
    ui.label(f"{result['exam_name']}: {result['status']}").classes(
        "text-2xl font-bold " + ("text-positive" if result["status"] == "Pass" else "text-negative"))
    ui.label(f"{result['student_name']}, roll number {result['roll_number']}")
    with ui.row().classes("w-full"):
        for key in ("total_questions", "correct_answers", "wrong_answers", "unanswered", "marks", "percentage"):
            stat(FIELDS[key], result[key])
    ui.linear_progress(result["percentage"] / 100, show_value=False).props("size=12px")
    if not review:
        return
    for number, q in enumerate(result["paper"], 1):
        chosen = result["answers"].get(q["id"])
        ok = chosen == q["correct"]
        with ui.card().classes("w-full"):
            ui.label(f"{number}. {q['text']}").classes("font-bold whitespace-pre-wrap")
            ui.label(f"Selected answer: {chosen or 'Not answered'}")
            ui.label(f"Correct answer: {q['correct']}")
            ui.label("Correct" if ok else "Incorrect").classes("text-positive" if ok else "text-negative")

def show_dialog(result):
    with ui.dialog() as dialog, ui.card().classes("w-[800px] max-w-full"):
        detail(result)
        ui.button("Close", on_click=dialog.close)
    dialog.open()

def teacher_panel():
    rows = db.load("student_marks")
    names = {e["exam_id"]: e["name"] for e in db.load("exams")}
    names.update({r["exam_id"]: r["exam_name"] for r in rows if r["exam_id"] not in names})
    with ui.row():
        exam = ui.select({"": "All examinations", **names}, value="", label="Examination").classes("w-64")
        roll = ui.input("Search roll number").props("clearable")

    @ui.refreshable
    def view():
        shown = [r for r in rows if (not exam.value or r["exam_id"] == exam.value)
                 and (roll.value or "").strip().upper() in r["roll_number"]]
        shown.sort(key=lambda r: r["percentage"], reverse=True)
        if not shown:
            ui.label("No submissions match these filters yet.")
            return
        passed = sum(r["status"] == "Pass" for r in shown)
        top = shown[0]
        with ui.row().classes("w-full"):
            stat("Submissions", len(shown))
            stat("Students", len({r["roll_number"] for r in shown}))
            stat("Average %", round(sum(r["percentage"] for r in shown) / len(shown), 1))
            ties = sum(r["percentage"] == top["percentage"] for r in shown) - 1
            stat("Top score: " + top["student_name"] + (f" and {ties} more" if ties else ""), f"{top['percentage']}%")
        with ui.row().classes("w-full"):
            ui.echart({"title": {"text": "Pass and fail"}, "tooltip": {}, "series": [{
                "type": "pie", "radius": "60%", "data": [{"name": "Pass", "value": passed},
                {"name": "Fail", "value": len(shown) - passed}]}],
                "color": ["#15803d", "#b91c1c"]}).classes("w-80 h-64")
            bands = [0] * 5
            for r in shown:
                bands[min(int(r["percentage"] // 20), 4)] += 1
            ui.echart({"title": {"text": "Score distribution"}, "tooltip": {}, "color": ["#0f766e"],
                       "xAxis": {"type": "category", "data": ["0-19", "20-39", "40-59", "60-79", "80-100"]},
                       "yAxis": {"minInterval": 1}, "series": [{"type": "bar", "data": bands}]}).classes("w-96 h-64")
        ui.label("Click a row to see the student's answers. Click a column title to sort.")
        keyed = [{**{k: r[k] for k in FIELDS}, "id": f"{r['roll_number']}|{r['exam_id']}"} for r in shown]
        grid = table(FIELDS, keyed, row_key="id")
        grid.on("rowClick", lambda e: show_dialog(rm.get_result(*e.args[1]["id"].split("|"))))

    view()
    exam.on_value_change(view.refresh)
    roll.on_value_change(view.refresh)
