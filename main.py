"""Online Examination Management System. Run: python main.py"""
import asyncio, logging, os, secrets
from nicegui import app, background_tasks, ui
from pages import student_dashboard, student_exam, teacher_dashboard  # noqa: F401 (registers pages)
from pages.common import attempt_safely, frame
from utils import auth, json_manager as db, result_manager as rm

db.init_files()
auth.init_teacher()

def secret():
    path = db.ROOT / "config" / "secret.key"
    if not path.exists():
        path.write_text(secrets.token_hex(32))
    return path.read_text()

async def sweep():
    while True:
        try:
            rm.submit_expired()
        except Exception:
            logging.exception("Could not submit expired attempts")
        await asyncio.sleep(5)

app.on_startup(lambda: background_tasks.create(sweep()))

@ui.page("/")
def login_page():
    role = app.storage.user.get("role")
    if role:
        ui.navigate.to(f"/{role}")
        return
    frame(db.settings()["app_title"])
    with ui.card().classes("w-96 max-w-full mx-auto mt-8"):
        with ui.tabs().classes("w-full") as tabs:
            ui.tab("Student")
            ui.tab("Teacher")
        with ui.tab_panels(tabs, value="Student").classes("w-full"):
            with ui.tab_panel("Student"):
                roll = ui.input("Roll number").classes("w-full")
                name = ui.input("Your name").classes("w-full")
                name.visible = False
                hint = ui.label()

                def enter():
                    def action():
                        number = auth.normalise_roll(roll.value)
                        student = auth.find_student(number)
                        if not student:
                            if not name.visible:
                                name.visible = True
                                hint.text = "New roll number. Enter your name, then continue."
                                return
                            student = auth.register_student(number, name.value)
                        app.storage.user.clear()
                        app.storage.user.update(role="student", roll=number, name=student["student_name"])
                        ui.navigate.to("/student")
                    attempt_safely(action)
                ui.button("Continue", on_click=enter).classes("w-full")
            with ui.tab_panel("Teacher"):
                user = ui.input("Username").classes("w-full")
                password = ui.input("Password", password=True, password_toggle_button=True).classes("w-full")

                async def sign_in():
                    teacher = auth.check_teacher(user.value, password.value)
                    if not teacher:
                        await asyncio.sleep(1)  # slows password guessing
                        ui.notify("Wrong username or password", type="negative")
                        return
                    app.storage.user.clear()
                    app.storage.user.update(role="teacher", name=teacher["username"],
                                            must_change=teacher["must_change"])
                    ui.navigate.to("/teacher")
                ui.button("Log in", on_click=sign_in).classes("w-full")

@ui.page("/password")
def password_page():
    if app.storage.user.get("role") != "teacher":
        ui.navigate.to("/")
        return
    frame("Change password", app.storage.user["name"])
    with ui.card().classes("w-96 mx-auto"):
        ui.label("Set your own password before continuing.")
        password = ui.input("New password", password=True).classes("w-full")

        def change():
            if attempt_safely(lambda: auth.change_password(app.storage.user["name"], password.value)):
                app.storage.user["must_change"] = False
                ui.navigate.to("/teacher")
        ui.button("Save password", on_click=change)

if __name__ in {"__main__", "__mp_main__"}:
    config = db.settings()
    ui.run(host="0.0.0.0", port=config["port"], title=config["app_title"], storage_secret=secret(),
           reload=False, show=os.environ.get("EXAM_NO_BROWSER") is None)
