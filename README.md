# Internshala Student Internship Portal

A Flask + SQLite student project with:
- Student registration and login
- Secure password hashing
- Student profile
- Internship search and filters
- Internship detail pages
- Apply for internship
- Duplicate application prevention
- My Applications and dashboard

## Run on macOS

1. Open this folder in VS Code.
2. Open Terminal in VS Code.
3. Create and activate a virtual environment if needed:

   python3 -m venv venv
   source venv/bin/activate

4. Install dependencies:

   pip install -r requirements.txt

5. Start the application:

   python app.py

6. Open:

   http://127.0.0.1:5002

The SQLite database `internshala.db` is created automatically on first run.
The application adds sample internships only when the internships table is empty.

## Important
This is a learning/demo project. Before real deployment, set a strong SECRET_KEY,
disable debug mode, add CSRF protection, validate resume links, and configure
production hosting and HTTPS. Application status is currently a demo value
("Pending"); no employer/admin review panel is included.
