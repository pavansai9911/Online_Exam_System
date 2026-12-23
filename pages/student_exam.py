import time
from nicegui import app, ui
from pages.common import confirm, frame
from utils import auth, result_manager as rm

@ui.page("/exam")
def exam_page():
    if not auth.require("student"):
        return
    roll, exam_id = app.storage.user["roll"], app.storage.user.get("exam_id")
    attempt = rm.get_attempt(roll, exam_id)
    if not attempt or time.time() > attempt["deadline"]:
        rm.submit(roll, exam_id)
        ui.navigate.to("/result" if rm.get_result(roll, exam_id) else "/student")
        return
    paper, answers = attempt["paper"], dict(attempt["answers"])
    state = {"index": 0}
    frame(attempt["exam_name"], app.storage.user["name"])

    def finish():
        rm.submit(roll, exam_id)
        ui.navigate.to("/result")

    def go(index):
        state["index"] = index
        body.refresh()

    def answer(qid, value):
        if rm.save_answer(roll, exam_id, qid, value):
            answers[qid] = value
            body.refresh()
        else:
            finish()

    clock = ui.label().classes("text-2xl font-bold text-accent")

    @ui.refreshable
    def body():
        i = state["index"]
        q = paper[i]
        ui.linear_progress(len(answers) / len(paper), show_value=False)
        ui.label(f"Answered {len(answers)} of {len(paper)}. Filled buttons are answered.")
        with ui.row():
            for n, item in enumerate(paper):
                button = ui.button(str(n + 1), on_click=lambda n=n: go(n))
                if item["id"] not in answers:
                    button.props("outline")
                if n == i:
                    button.props("color=accent")
        with ui.card().classes("w-full max-w-3xl"):
            ui.label(f"Question {i + 1}. {q['text']}").classes("text-lg whitespace-pre-wrap")
            ui.radio(q["options"], value=answers.get(q["id"]),
                     on_change=lambda e: answer(q["id"], e.value))
        with ui.row():
            if i > 0:
                ui.button("Previous", on_click=lambda: go(i - 1)).props("flat")
            if i < len(paper) - 1:
                ui.button("Next", on_click=lambda: go(i + 1))
            ui.button("Submit examination", color="accent", on_click=lambda: confirm(
                f"Submit now? {len(paper) - len(answers)} unanswered. You cannot change answers afterwards.", finish))

    body()

    def tick():
        left = int(attempt["deadline"] - time.time())
        if left <= 0 or rm.get_result(roll, exam_id):
            timer.deactivate()
            finish()
        else:
            clock.text = f"Time left: {left // 60:02}:{left % 60:02}"

    tick()
    timer = ui.timer(1, tick)
