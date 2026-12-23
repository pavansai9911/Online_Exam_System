from nicegui import ui
from utils.auth import logout

def frame(title, who=None):
    ui.colors(primary="#14532d", secondary="#0f766e", accent="#b45309")
    ui.query("body").style("background:#f3f6f4")
    with ui.header().classes("items-center justify-between"):
        ui.label(title).classes("text-lg font-bold")
        if who:
            with ui.row().classes("items-center"):
                ui.label(who)
                ui.button("Log out", icon="logout", on_click=logout).props("flat color=white")

def stat(label, value):
    with ui.card().classes("min-w-[170px] grow"):
        ui.label(str(value)).classes("text-3xl font-bold text-primary")
        ui.label(label).classes("text-grey-7")

def table(fields, rows, **kwargs):
    columns = [{"name": k, "label": v, "field": k, "sortable": True, "align": "left"} for k, v in fields.items()]
    return ui.table(columns=columns, rows=rows, pagination=10, **kwargs).classes("w-full")

def confirm(message, action):
    with ui.dialog() as dialog, ui.card():
        ui.label(message)
        with ui.row():
            def yes():
                dialog.close()
                action()
            ui.button("Confirm", on_click=yes)
            ui.button("Cancel", on_click=dialog.close).props("flat")
    dialog.open()

def attempt_safely(action):
    try:
        action()
        return True
    except ValueError as error:
        ui.notify(str(error), type="negative")
        return False
