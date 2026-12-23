# Online Examination Management System (Phase 1)

## Setup and run
Needs Python 3.10 or newer.

    pip install -r requirements.txt
    python main.py

The browser opens http://localhost:8080. JSON files are created on first run.

## Default teacher
Username `admin`, password `admin123`. You must change it at first login.
**Log in and change it before sharing any public link.**

## Public access with Cloudflare
With `cloudflared` installed and the app running:

    cloudflared tunnel --url http://localhost:8080

It prints a temporary HTTPS address. Use a named tunnel for a stable address, and Cloudflare Access to limit who can open it.

## How it works
- Students enter a roll number; the name is asked only the first time.
- One attempt per roll number and exam, checked on the server.
- Question and option order differ per attempt. Answers are matched by text.
- The deadline is stored when the exam starts, so refreshing does not restart the timer. Expired attempts are submitted with the saved answers.
- To take an exam, type its code on the student dashboard.

## Teachers
Add teachers in the Teachers tab. All teachers see all exams and results. Do not add them by editing JSON, because passwords are hashed.

## Data
| File | Content |
|---|---|
| data/teachers.json | username, salt, password hash |
| data/students.json | roll number, name, registration time |
| data/exams.json | exams and questions |
| data/attempts.json | exams in progress (deadline, shuffled paper, saved answers) |
| data/student_marks.json | submitted results with each student's paper and answers |
| config/settings.json | settings |

Back up `data/` regularly.

## Settings (config/settings.json; restart after changing)
`app_title`, `port`, `default_questions`, `default_marks`, `default_duration`, `default_pass_percentage`, `show_answer_review` (false hides question-wise review from students). Keep `options_per_question` at 4.

## Known limits
- Roll numbers are not verified, so one student can use another's.
- Correct answers can be shared by students who finish first.
- Editing or deleting exams does not change past results.
- JSON storage suits a single server process and a small group. Run only one copy. A damaged file is not repaired automatically.
