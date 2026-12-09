import sqlite3
from pathlib import Path
from datetime import date, datetime

import pandas as pd
import streamlit as st

DB_PATH = Path(__file__).with_name("hr_recruitment.db")
STAGES = ["Applied", "Screening", "Shortlisted", "Interview", "Selected", "Rejected"]
INTERVIEW_OUTCOMES = ["Pending", "Pass", "Fail"]


def get_connection():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_connection() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS vacancies (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                department TEXT NOT NULL,
                location TEXT,
                employment_type TEXT,
                description TEXT,
                requirements TEXT,
                closing_date TEXT,
                status TEXT NOT NULL DEFAULT 'Open',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS candidates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                email TEXT NOT NULL,
                phone TEXT,
                education TEXT,
                experience_years REAL DEFAULT 0,
                skills TEXT,
                cv_link TEXT,
                created_at TEXT NOT NULL,
                UNIQUE(email)
            );

            CREATE TABLE IF NOT EXISTS applications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                candidate_id INTEGER NOT NULL,
                vacancy_id INTEGER NOT NULL,
                stage TEXT NOT NULL DEFAULT 'Applied',
                screening_score REAL,
                notes TEXT,
                applied_at TEXT NOT NULL,
                FOREIGN KEY(candidate_id) REFERENCES candidates(id),
                FOREIGN KEY(vacancy_id) REFERENCES vacancies(id),
                UNIQUE(candidate_id, vacancy_id)
            );

            CREATE TABLE IF NOT EXISTS interviews (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                application_id INTEGER NOT NULL,
                scheduled_at TEXT NOT NULL,
                interviewer TEXT NOT NULL,
                interview_type TEXT,
                score REAL,
                feedback TEXT,
                outcome TEXT NOT NULL DEFAULT 'Pending',
                FOREIGN KEY(application_id) REFERENCES applications(id)
            );
            """
        )


def read_df(sql, params=()):
    with get_connection() as conn:
        return pd.read_sql_query(sql, conn, params=params)


def execute(sql, params=()):
    with get_connection() as conn:
        cursor = conn.execute(sql, params)
        conn.commit()
        return cursor.lastrowid


def options(sql):
    df = read_df(sql)
    if df.empty:
        return {}
    return {f"{row['label']} (#{row['id']})": int(row["id"]) for _, row in df.iterrows()}


st.set_page_config(page_title="HR Recruitment Management", page_icon="🧑‍💼", layout="wide")
init_db()

st.title("🧑‍💼 HR Recruitment Management System")
st.caption("A practical recruitment workflow inspired by the SECP and Horizon Tech Services case study.")

st.warning(
    "Prototype notice: this version is intended for learning and demonstration with sample data. "
    "Do not enter real applicant personal information until user authentication, access controls, "
    "and persistent secure database hosting have been configured."
)

page = st.sidebar.radio(
    "Navigation",
    ["Dashboard", "Job Vacancies", "Candidates", "Applications", "Interviews", "Reports"],
)
st.sidebar.markdown("---")
st.sidebar.caption("Recruitment workflow: Vacancy → Application → Screening → Interview → Decision")

if page == "Dashboard":
    vacancies = read_df("SELECT * FROM vacancies")
    candidates = read_df("SELECT * FROM candidates")
    applications = read_df("SELECT * FROM applications")
    interviews = read_df("SELECT * FROM interviews")

    open_count = int((vacancies["status"] == "Open").sum()) if not vacancies.empty else 0
    selected_count = int((applications["stage"] == "Selected").sum()) if not applications.empty else 0
    interview_count = len(interviews)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Open vacancies", open_count)
    c2.metric("Candidates", len(candidates))
    c3.metric("Applications", len(applications))
    c4.metric("Selected candidates", selected_count)

    st.subheader("Recruitment pipeline")
    if applications.empty:
        st.info("No applications yet. Add a vacancy and candidate, then create an application.")
    else:
        pipeline = applications["stage"].value_counts().reindex(STAGES, fill_value=0)
        st.bar_chart(pipeline)
        st.dataframe(
            read_df(
                """SELECT a.id AS application_id, c.full_name AS candidate, v.title AS vacancy,
                          v.department, a.stage, a.applied_at
                   FROM applications a
                   JOIN candidates c ON c.id = a.candidate_id
                   JOIN vacancies v ON v.id = a.vacancy_id
                   ORDER BY a.id DESC LIMIT 10"""
            ),
            use_container_width=True,
            hide_index=True,
        )

    st.subheader("Recent interviews")
    if interviews.empty:
        st.info("No interviews scheduled yet.")
    else:
        st.dataframe(
            read_df(
                """SELECT i.scheduled_at, c.full_name AS candidate, v.title AS vacancy,
                          i.interviewer, i.outcome
                   FROM interviews i
                   JOIN applications a ON a.id = i.application_id
                   JOIN candidates c ON c.id = a.candidate_id
                   JOIN vacancies v ON v.id = a.vacancy_id
                   ORDER BY i.scheduled_at DESC LIMIT 5"""
            ),
            use_container_width=True,
            hide_index=True,
        )

elif page == "Job Vacancies":
    st.subheader("Create a job vacancy")
    with st.form("vacancy_form", clear_on_submit=True):
        title = st.text_input("Job title *")
        department = st.text_input("Department *")
        col1, col2 = st.columns(2)
        location = col1.text_input("Location", placeholder="e.g. Islamabad")
        employment_type = col2.selectbox("Employment type", ["Full-time", "Part-time", "Contract", "Internship"])
        closing_date = st.date_input("Application closing date", value=date.today())
        description = st.text_area("Job description")
        requirements = st.text_area("Required qualifications and skills")
        submitted = st.form_submit_button("Create vacancy", type="primary")
        if submitted:
            if not title.strip() or not department.strip():
                st.error("Please enter both a job title and department.")
            else:
                execute(
                    """INSERT INTO vacancies
                       (title, department, location, employment_type, description, requirements, closing_date, created_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                    (title.strip(), department.strip(), location.strip(), employment_type,
                     description.strip(), requirements.strip(), closing_date.isoformat(), datetime.now().isoformat(timespec="minutes")),
                )
                st.success("Vacancy created.")
                st.rerun()

    st.subheader("Vacancy register")
    df = read_df("SELECT id, title, department, location, employment_type, closing_date, status FROM vacancies ORDER BY id DESC")
    if df.empty:
        st.info("No vacancies have been created.")
    else:
        st.dataframe(df, use_container_width=True, hide_index=True)
        vacancy_id = st.selectbox("Update vacancy status", df["id"].tolist())
        new_status = st.selectbox("Status", ["Open", "On Hold", "Closed"])
        if st.button("Save vacancy status"):
            execute("UPDATE vacancies SET status = ? WHERE id = ?", (new_status, int(vacancy_id)))
            st.success("Vacancy status updated.")
            st.rerun()

elif page == "Candidates":
    st.subheader("Register a candidate")
    with st.form("candidate_form", clear_on_submit=True):
        full_name = st.text_input("Full name *")
        email = st.text_input("Email address *")
        col1, col2 = st.columns(2)
        phone = col1.text_input("Phone")
        education = col2.text_input("Education")
        experience = st.number_input("Years of experience", min_value=0.0, max_value=60.0, step=0.5)
        skills = st.text_area("Skills (separate with commas)")
        cv_link = st.text_input("CV link (optional)", help="For this prototype, add a link to a sample CV. Do not upload confidential documents.")
        submitted = st.form_submit_button("Save candidate", type="primary")
        if submitted:
            if not full_name.strip() or not email.strip() or "@" not in email:
                st.error("Enter a candidate name and a valid email address.")
            else:
                try:
                    execute(
                        """INSERT INTO candidates
                           (full_name, email, phone, education, experience_years, skills, cv_link, created_at)
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                        (full_name.strip(), email.strip().lower(), phone.strip(), education.strip(),
                         float(experience), skills.strip(), cv_link.strip(), datetime.now().isoformat(timespec="minutes")),
                    )
                    st.success("Candidate registered.")
                    st.rerun()
                except sqlite3.IntegrityError:
                    st.error("A candidate with this email address already exists.")

    st.subheader("Candidate directory")
    df = read_df("SELECT id, full_name, email, phone, education, experience_years, skills, created_at FROM candidates ORDER BY id DESC")
    if df.empty:
        st.info("No candidates registered yet.")
    else:
        st.dataframe(df, use_container_width=True, hide_index=True)

elif page == "Applications":
    st.subheader("Create an application")
    candidate_options = options("SELECT id, full_name || ' — ' || email AS label FROM candidates ORDER BY full_name")
    vacancy_options = options("SELECT id, title || ' — ' || department AS label FROM vacancies WHERE status = 'Open' ORDER BY title")
    if not candidate_options or not vacancy_options:
        st.info("You need at least one candidate and one open vacancy before creating an application.")
    else:
        with st.form("application_form", clear_on_submit=True):
            candidate_label = st.selectbox("Candidate", list(candidate_options))
            vacancy_label = st.selectbox("Vacancy", list(vacancy_options))
            notes = st.text_area("Initial notes")
            submitted = st.form_submit_button("Create application", type="primary")
            if submitted:
                try:
                    execute(
                        "INSERT INTO applications (candidate_id, vacancy_id, notes, applied_at) VALUES (?, ?, ?, ?)",
                        (candidate_options[candidate_label], vacancy_options[vacancy_label], notes.strip(), datetime.now().isoformat(timespec="minutes")),
                    )
                    st.success("Application created.")
                    st.rerun()
                except sqlite3.IntegrityError:
                    st.error("This candidate already has an application for that vacancy.")

    st.subheader("Application pipeline")
    apps = read_df(
        """SELECT a.id, c.full_name AS candidate, v.title AS vacancy, v.department,
                  a.stage, a.screening_score, a.notes, a.applied_at
           FROM applications a
           JOIN candidates c ON c.id = a.candidate_id
           JOIN vacancies v ON v.id = a.vacancy_id
           ORDER BY a.id DESC"""
    )
    if apps.empty:
        st.info("No applications available.")
    else:
        st.dataframe(apps, use_container_width=True, hide_index=True)
        selected_app = st.selectbox(
            "Application to update",
            apps["id"].tolist(),
            format_func=lambda x: f"#{x} — {apps.loc[apps['id'] == x, 'candidate'].iloc[0]} / {apps.loc[apps['id'] == x, 'vacancy'].iloc[0]}",
        )
        current = apps.loc[apps["id"] == selected_app].iloc[0]
        col1, col2 = st.columns(2)
        stage = col1.selectbox("Recruitment stage", STAGES, index=STAGES.index(current["stage"]))
        score = col2.number_input("Screening score (0–100)", min_value=0.0, max_value=100.0,
                                  value=float(current["screening_score"]) if pd.notna(current["screening_score"]) else 0.0)
        updated_notes = st.text_area("HR notes", value="" if pd.isna(current["notes"]) else str(current["notes"]))
        if st.button("Update application", type="primary"):
            execute("UPDATE applications SET stage = ?, screening_score = ?, notes = ? WHERE id = ?",
                    (stage, score, updated_notes.strip(), int(selected_app)))
            st.success("Application updated.")
            st.rerun()

elif page == "Interviews":
    st.subheader("Schedule an interview")
    app_options = options(
        """SELECT a.id, c.full_name || ' — ' || v.title AS label
           FROM applications a
           JOIN candidates c ON c.id = a.candidate_id
           JOIN vacancies v ON v.id = a.vacancy_id
           WHERE a.stage IN ('Shortlisted', 'Interview') ORDER BY c.full_name"""
    )
    if not app_options:
        st.info("Shortlist an application before scheduling an interview.")
    else:
        with st.form("interview_form", clear_on_submit=True):
            app_label = st.selectbox("Shortlisted application", list(app_options))
            interview_date = st.date_input("Interview date", value=date.today())
            interview_time = st.time_input("Interview time")
            interviewer = st.text_input("Interviewer name *")
            interview_type = st.selectbox("Interview type", ["HR Interview", "Technical Interview", "Panel Interview", "Final Interview"])
            submitted = st.form_submit_button("Schedule interview", type="primary")
            if submitted:
                if not interviewer.strip():
                    st.error("Please enter the interviewer name.")
                else:
                    scheduled = datetime.combine(interview_date, interview_time).isoformat(timespec="minutes")
                    execute(
                        "INSERT INTO interviews (application_id, scheduled_at, interviewer, interview_type) VALUES (?, ?, ?, ?)",
                        (app_options[app_label], scheduled, interviewer.strip(), interview_type),
                    )
                    execute("UPDATE applications SET stage = 'Interview' WHERE id = ?", (app_options[app_label],))
                    st.success("Interview scheduled.")
                    st.rerun()

    st.subheader("Interview register and evaluation")
    interviews = read_df(
        """SELECT i.id, i.scheduled_at, c.full_name AS candidate, v.title AS vacancy,
                  i.interviewer, i.interview_type, i.score, i.outcome, i.feedback
           FROM interviews i
           JOIN applications a ON a.id = i.application_id
           JOIN candidates c ON c.id = a.candidate_id
           JOIN vacancies v ON v.id = a.vacancy_id
           ORDER BY i.scheduled_at DESC"""
    )
    if interviews.empty:
        st.info("No interviews scheduled.")
    else:
        st.dataframe(interviews, use_container_width=True, hide_index=True)
        interview_id = st.selectbox("Interview to evaluate", interviews["id"].tolist())
        current = interviews.loc[interviews["id"] == interview_id].iloc[0]
        col1, col2 = st.columns(2)
        score = col1.number_input("Interview score (0–100)", min_value=0.0, max_value=100.0,
                                  value=float(current["score"]) if pd.notna(current["score"]) else 0.0)
        outcome = col2.selectbox("Outcome", INTERVIEW_OUTCOMES,
                                 index=INTERVIEW_OUTCOMES.index(current["outcome"]))
        feedback = st.text_area("Interview feedback", value="" if pd.isna(current["feedback"]) else str(current["feedback"]))
        if st.button("Save interview evaluation", type="primary"):
            execute("UPDATE interviews SET score = ?, outcome = ?, feedback = ? WHERE id = ?",
                    (score, outcome, feedback.strip(), int(interview_id)))
            if outcome == "Pass":
                execute("UPDATE applications SET stage = 'Selected' WHERE id = (SELECT application_id FROM interviews WHERE id = ?)", (int(interview_id),))
            elif outcome == "Fail":
                execute("UPDATE applications SET stage = 'Rejected' WHERE id = (SELECT application_id FROM interviews WHERE id = ?)", (int(interview_id),))
            st.success("Interview evaluation saved.")
            st.rerun()

elif page == "Reports":
    st.subheader("Recruitment reports")
    apps = read_df(
        """SELECT a.id AS application_id, c.full_name AS candidate, c.email,
                  v.title AS vacancy, v.department, a.stage, a.screening_score,
                  a.applied_at
           FROM applications a
           JOIN candidates c ON c.id = a.candidate_id
           JOIN vacancies v ON v.id = a.vacancy_id
           ORDER BY a.applied_at DESC"""
    )
    if apps.empty:
        st.info("Reports will appear after applications are created.")
    else:
        col1, col2 = st.columns(2)
        col1.metric("Total applications", len(apps))
        col2.metric("Selection rate", f"{(apps['stage'].eq('Selected').mean() * 100):.1f}%")
        st.subheader("Applications by stage")
        st.bar_chart(apps["stage"].value_counts())
        st.subheader("Applications by department")
        st.bar_chart(apps["department"].value_counts())
        st.dataframe(apps, use_container_width=True, hide_index=True)
        st.download_button(
            "Download applications CSV",
            data=apps.to_csv(index=False).encode("utf-8"),
            file_name="hr_recruitment_applications.csv",
            mime="text/csv",
        )

st.sidebar.markdown("---")
st.sidebar.caption("HR Recruitment Management System · MVP")
