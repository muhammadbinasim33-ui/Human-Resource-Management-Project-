# HR Recruitment Management System

This application extends the group's SECP vs. Horizon Tech Services recruitment research into a practical recruitment workflow.

## Current MVP modules

- Dashboard with vacancy, candidate, application, and selection metrics
- Job vacancy creation and status management
- Candidate registration and directory
- Application creation and pipeline-stage tracking
- Interview scheduling, scoring, feedback, and outcome
- Recruitment reports with CSV export

## Run locally

1. Install Python 3.10 or newer.
2. Open a terminal in the repository folder.
3. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. Start the application:

   ```bash
   streamlit run app.py
   ```

The app opens in your browser. SQLite creates `hr_recruitment.db` automatically in the repository folder.

## Important security and deployment note

This is an educational MVP. It does not yet include user login, role-based permissions, secure CV uploads, audit logs, or a managed persistent database. Use fictional/sample records only. Before using real candidate data or deploying for real HR operations, add authentication and authorization, secure file storage, privacy controls, backups, and a managed database. Local SQLite storage on a hosted app should not be treated as a reliable production database.

## Planned next improvements

1. Structured screening scorecards and configurable SECP/Horizon recruitment workflows
2. CV upload and secure document handling
3. User roles (HR Admin, Recruiter, Interviewer)
4. Audit trail and candidate communication log
5. Persistent hosted database and deployment
6. Automated tests and GitHub Actions
