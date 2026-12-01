from flask import (
    Flask, render_template, render_template_string, request, redirect,
    url_for, session, flash, abort
)
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from datetime import datetime

app = Flask(__name__)
app.config["SECRET_KEY"] = "change-this-development-secret"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///internshala.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)


# ---------------- DATABASE MODELS ----------------

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)


class Admin(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)


class Profile(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), unique=True)
    college = db.Column(db.String(150))
    degree = db.Column(db.String(100))
    graduation_year = db.Column(db.String(10))
    skills = db.Column(db.Text)
    resume_link = db.Column(db.String(300))


class Internship(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    company = db.Column(db.String(150), nullable=False)
    location = db.Column(db.String(100))
    category = db.Column(db.String(100))
    work_mode = db.Column(db.String(50))
    stipend = db.Column(db.String(100))
    duration = db.Column(db.String(100))
    description = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Application(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    internship_id = db.Column(db.Integer, db.ForeignKey("internship.id"))
    status = db.Column(db.String(30), default="Pending")
    applied_at = db.Column(db.DateTime, default=datetime.utcnow)


# ---------------- LOGIN DECORATORS ----------------

def login_required(route):
    @wraps(route)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first.", "warning")
            return redirect(url_for("login"))
        return route(*args, **kwargs)
    return wrapper


def admin_required(route):
    @wraps(route)
    def wrapper(*args, **kwargs):
        if "admin_id" not in session:
            return redirect(url_for("admin_login"))
        return route(*args, **kwargs)
    return wrapper


# ---------------- DATABASE INITIALIZATION ----------------

def init_db():
    db.create_all()

    admin = Admin.query.filter_by(
        email="admin@internshala.local"
    ).first()

    if not admin:
        admin = Admin(
            email="admin@internshala.local",
            password=generate_password_hash("Admin@12345")
        )
        db.session.add(admin)

    if Internship.query.count() == 0:
        samples = [
            Internship(
                title="Python Developer Intern",
                company="Tech Solutions",
                location="Remote",
                category="Programming",
                work_mode="Remote",
                stipend="₹10,000/month",
                duration="3 Months",
                description="Work on Python and web development projects."
            ),
            Internship(
                title="Web Development Intern",
                company="Digital Creators",
                location="Mumbai",
                category="Web Development",
                work_mode="Hybrid",
                stipend="₹8,000/month",
                duration="2 Months",
                description="Learn frontend and backend web development."
            ),
            Internship(
                title="Data Analyst Intern",
                company="Analytics Hub",
                location="Bangalore",
                category="Data Science",
                work_mode="On-site",
                stipend="₹12,000/month",
                duration="3 Months",
                description="Work with datasets and data visualization."
            )
        ]
        db.session.add_all(samples)

    db.session.commit()


# ---------------- HOME ----------------

@app.route("/")
def index():
    featured = Internship.query.order_by(
        Internship.created_at.desc()
    ).limit(3).all()

    total = Internship.query.count()

    return render_template(
        "index.html",
        featured=featured,
        total=total
    )


# ---------------- STUDENT REGISTRATION ----------------

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not email or not password:
            flash("Please fill in all required fields.", "danger")
            return redirect(url_for("register"))

        if User.query.filter_by(email=email).first():
            flash("Email already registered.", "danger")
            return redirect(url_for("register"))

        user = User(
            name=name,
            email=email,
            password=generate_password_hash(password)
        )
        db.session.add(user)
        db.session.commit()

        flash("Registration successful. Please log in.", "success")
        return redirect(url_for("login"))

    return render_template("register.html")


# ---------------- STUDENT LOGIN ----------------

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(user.password, password):
            session.clear()
            session["user_id"] = user.id
            session["user_name"] = user.name
            return redirect(url_for("dashboard"))

        flash("Invalid email or password.", "danger")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


# ---------------- STUDENT DASHBOARD ----------------

@app.route("/dashboard")
@login_required
def dashboard():
    user_id = session["user_id"]

    applications = Application.query.filter_by(
        user_id=user_id
    ).order_by(Application.applied_at.desc()).all()

    total = len(applications)
    pending = sum(a.status == "Pending" for a in applications)
    reviewed = sum(a.status == "Reviewed" for a in applications)
    accepted = sum(a.status == "Accepted" for a in applications)

    profile = Profile.query.filter_by(user_id=user_id).first()

    recommended_internships = Internship.query.order_by(
        Internship.created_at.desc()
    ).limit(3).all()

    return render_template(
        "dashboard.html",
        applications=applications,
        total=total,
        pending=pending,
        reviewed=reviewed,
        accepted=accepted,
        profile=profile,
        recommended_internships=recommended_internships
    )


# ---------------- PROFILE ----------------

@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    user_id = session["user_id"]

    student_profile = Profile.query.filter_by(
        user_id=user_id
    ).first()

    if not student_profile:
        student_profile = Profile(user_id=user_id)
        db.session.add(student_profile)
        db.session.commit()

    if request.method == "POST":
        student_profile.college = request.form.get("college", "")
        student_profile.degree = request.form.get("degree", "")
        student_profile.graduation_year = request.form.get("graduation_year", "")
        student_profile.skills = request.form.get("skills", "")
        student_profile.resume_link = request.form.get("resume_link", "")

        db.session.commit()
        flash("Profile updated successfully.", "success")
        return redirect(url_for("profile"))

    return render_template(
        "profile.html",
        profile=student_profile
    )


# ---------------- INTERNSHIP SEARCH ----------------

@app.route("/internships")
def internships():
    search = request.args.get("search", "").strip()
    location = request.args.get("location", "").strip()
    category = request.args.get("category", "").strip()
    work_mode = request.args.get("work_mode", "").strip()

    query = Internship.query

    if search:
        query = query.filter(
            Internship.title.ilike(f"%{search}%") |
            Internship.company.ilike(f"%{search}%")
        )

    if location:
        query = query.filter(
            Internship.location.ilike(f"%{location}%")
        )

    if category:
        query = query.filter_by(category=category)

    if work_mode:
        query = query.filter_by(work_mode=work_mode)

    internship_list = query.order_by(
        Internship.created_at.desc()
    ).all()

    locations = [
        item[0] for item in
        db.session.query(Internship.location).distinct().all()
        if item[0]
    ]

    categories = [
        item[0] for item in
        db.session.query(Internship.category).distinct().all()
        if item[0]
    ]

    return render_template(
        "internships.html",
        internships=internship_list,
        search=search,
        location=location,
        category=category,
        work_mode=work_mode,
        locations=locations,
        categories=categories
    )


# ---------------- INTERNSHIP DETAILS ----------------

@app.route("/internship/<int:internship_id>")
def internship_detail(internship_id):
    internship = Internship.query.get_or_404(internship_id)

    current_user = None
    already_applied = False

    if "user_id" in session:
        current_user = User.query.get(session["user_id"])
        already_applied = Application.query.filter_by(
            user_id=current_user.id,
            internship_id=internship.id
        ).first() is not None

    return render_template(
        "internship_detail.html",
        internship=internship,
        current_user=current_user,
        already_applied=already_applied
    )


# ---------------- APPLY ----------------

@app.route("/apply/<int:internship_id>", methods=["POST"])
@login_required
def apply(internship_id):
    internship = Internship.query.get_or_404(internship_id)

    existing = Application.query.filter_by(
        user_id=session["user_id"],
        internship_id=internship.id
    ).first()

    if existing:
        flash("You have already applied for this internship.", "info")
    else:
        application = Application(
            user_id=session["user_id"],
            internship_id=internship.id
        )
        db.session.add(application)
        db.session.commit()
        flash("Application submitted successfully.", "success")

    return redirect(url_for("my_applications"))


# ---------------- MY APPLICATIONS ----------------

@app.route("/my-applications")
@login_required
def my_applications():
    applications = Application.query.filter_by(
        user_id=session["user_id"]
    ).order_by(Application.applied_at.desc()).all()

    return render_template(
        "my_applications.html",
        applications=applications
    )


# ---------------- ADMIN LOGIN ----------------

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        admin = Admin.query.filter_by(email=email).first()

        if admin and check_password_hash(admin.password, password):
            session.clear()
            session["admin_id"] = admin.id
            return redirect(url_for("admin_dashboard"))

        flash("Invalid admin credentials.", "danger")

    return render_template_string("""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Admin Login</title>
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <style>
            body {
                font-family: Arial, sans-serif;
                background: #f3f5fb;
                display: grid;
                place-items: center;
                min-height: 100vh;
                margin: 0;
            }
            .login-card {
                background: white;
                padding: 35px;
                border-radius: 16px;
                width: min(360px, 85%);
                box-shadow: 0 10px 35px #0001;
            }
            input, button {
                box-sizing: border-box;
                width: 100%;
                padding: 13px;
                margin-top: 14px;
                border-radius: 8px;
            }
            input { border: 1px solid #ddd; }
            button {
                background: #3157d5;
                color: white;
                border: 0;
                cursor: pointer;
            }
        </style>
    </head>
    <body>
        <form class="login-card" method="POST">
            <h2>Admin Login</h2>
            <p>Sign in to manage Internshala.</p>
            <input type="email" name="email" placeholder="Admin email" required>
            <input type="password" name="password" placeholder="Password" required>
            <button type="submit">Login</button>
            <p><a href="/">Back to website</a></p>
        </form>
    </body>
    </html>
    """)


# ---------------- ADMIN DASHBOARD ----------------

@app.route("/admin")
@app.route("/admin/dashboard")
@admin_required
def admin_dashboard():
    search = request.args.get("search", "").strip()
    status_filter = request.args.get("status", "").strip()

    total_students = User.query.count()
    total_internships = Internship.query.count()
    total_applications = Application.query.count()

    pending = Application.query.filter_by(status="Pending").count()
    reviewed = Application.query.filter_by(status="Reviewed").count()
    accepted = Application.query.filter_by(status="Accepted").count()
    rejected = Application.query.filter_by(status="Rejected").count()

    application_query = Application.query

    if status_filter:
        application_query = application_query.filter_by(
            status=status_filter
        )

    applications = application_query.order_by(
        Application.applied_at.desc()
    ).all()

    if search:
        term = search.lower()
        applications = [
            a for a in applications
            if term in User.query.get(a.user_id).name.lower()
            or term in Internship.query.get(a.internship_id).title.lower()
        ]

    internships_list = Internship.query.order_by(
        Internship.created_at.desc()
    ).all()

    students = User.query.order_by(User.id.desc()).all()

    return render_template_string("""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Admin Dashboard | Internshala</title>
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <style>
            * { box-sizing: border-box; }
            body {
                margin: 0;
                font-family: Arial, sans-serif;
                background: #f4f6fb;
                color: #20243a;
            }
            header {
                background: #172554;
                color: white;
                padding: 22px 5%;
                display: flex;
                justify-content: space-between;
                align-items: center;
                flex-wrap: wrap;
                gap: 15px;
            }
            header a { color: white; text-decoration: none; }
            main { max-width: 1250px; margin: auto; padding: 28px 18px; }
            .stats {
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
                gap: 16px;
            }
            .stat, .panel {
                background: white;
                border-radius: 14px;
                padding: 22px;
                box-shadow: 0 5px 20px #00000008;
            }
            .stat h2 { margin: 8px 0; font-size: 30px; }
            .stat p { color: #687087; margin: 0; }
            .panel { margin-top: 22px; overflow-x: auto; }
            .panel h2 { margin-top: 0; }
            table { width: 100%; border-collapse: collapse; min-width: 700px; }
            th, td {
                text-align: left;
                padding: 13px;
                border-bottom: 1px solid #edf0f5;
            }
            th { color: #65708a; font-size: 13px; }
            .badge {
                display: inline-block;
                border-radius: 20px;
                padding: 6px 11px;
                background: #edf0f7;
                font-size: 12px;
            }
            .Pending { background: #fff1cf; }
            .Reviewed { background: #e2edff; }
            .Accepted { background: #dff7e8; }
            .Rejected { background: #ffe2e2; }
            input, select, button {
                padding: 10px 12px;
                border: 1px solid #dce1eb;
                border-radius: 7px;
            }
            button, .action {
                background: #3157d5;
                color: white;
                border: 0;
                cursor: pointer;
                text-decoration: none;
                padding: 10px 13px;
                border-radius: 7px;
            }
            .danger { background: #d94343; }
            .filters { display: flex; flex-wrap: wrap; gap: 9px; margin-bottom: 18px; }
            .actions { display: flex; gap: 7px; flex-wrap: wrap; }
            .actions form { display: inline; }
            .small { color: #778096; font-size: 13px; }
        </style>
    </head>
    <body>
        <header>
            <div>
                <h2>Internshala Admin</h2>
                <span class="small" style="color:#d5defd">Management Dashboard</span>
            </div>
            <nav>
                <a href="/">View Website</a> &nbsp; | &nbsp;
                <a href="/admin/logout">Logout</a>
            </nav>
        </header>

        <main>
            <h1>Dashboard Overview</h1>
            <p class="small">Monitor students, internships and applications.</p>

            <section class="stats">
                <div class="stat"><p>Total Students</p><h2>{{ total_students }}</h2></div>
                <div class="stat"><p>Total Internships</p><h2>{{ total_internships }}</h2></div>
                <div class="stat"><p>Total Applications</p><h2>{{ total_applications }}</h2></div>
                <div class="stat"><p>Pending</p><h2>{{ pending }}</h2></div>
                <div class="stat"><p>Reviewed</p><h2>{{ reviewed }}</h2></div>
                <div class="stat"><p>Accepted</p><h2>{{ accepted }}</h2></div>
                <div class="stat"><p>Rejected</p><h2>{{ rejected }}</h2></div>
            </section>

            <section class="panel">
                <h2>Applications</h2>
                <form class="filters" method="GET" action="/admin/dashboard">
                    <input name="search" placeholder="Search student or internship" value="{{ search }}">
                    <select name="status">
                        <option value="">All statuses</option>
                        {% for s in ["Pending", "Reviewed", "Accepted", "Rejected"] %}
                        <option value="{{ s }}" {% if status_filter == s %}selected{% endif %}>{{ s }}</option>
                        {% endfor %}
                    </select>
                    <button type="submit">Filter</button>
                    <a class="action" href="/admin/dashboard">Reset</a>
                </form>

                <table>
                    <tr>
                        <th>Student</th><th>Internship</th><th>Applied</th>
                        <th>Status</th><th>Update Status</th>
                    </tr>
                    {% for a in applications %}
                    <tr>
                        <td>{{ users[a.user_id].name if a.user_id in users else "Unknown" }}</td>
                        <td>{{ internships[a.internship_id].title if a.internship_id in internships else "Unknown" }}</td>
                        <td>{{ a.applied_at.strftime("%d %b %Y") if a.applied_at else "-" }}</td>
                        <td><span class="badge {{ a.status }}">{{ a.status }}</span></td>
                        <td>
                            <form method="POST" action="/admin/applications/{{ a.id }}/status" class="actions">
                                <select name="status">
                                    {% for s in ["Pending", "Reviewed", "Accepted", "Rejected"] %}
                                    <option value="{{ s }}" {% if a.status == s %}selected{% endif %}>{{ s }}</option>
                                    {% endfor %}
                                </select>
                                <button type="submit">Save</button>
                            </form>
                        </td>
                    </tr>
                    {% else %}
                    <tr><td colspan="5">No applications found.</td></tr>
                    {% endfor %}
                </table>
            </section>

            <section class="panel">
                <h2>Manage Internships</h2>
                <p><a class="action" href="/admin/internships/add">+ Add Internship</a></p>
                <table>
                    <tr><th>Title</th><th>Company</th><th>Location</th><th>Action</th></tr>
                    {% for item in internship_list %}
                    <tr>
                        <td>{{ item.title }}</td>
                        <td>{{ item.company }}</td>
                        <td>{{ item.location }}</td>
                        <td>
                            <form method="POST" action="/admin/internships/{{ item.id }}/delete"
                                  onsubmit="return confirm('Delete this internship?')">
                                <button class="danger" type="submit">Delete</button>
                            </form>
                        </td>
                    </tr>
                    {% else %}
                    <tr><td colspan="4">No internships available.</td></tr>
                    {% endfor %}
                </table>
            </section>

            <section class="panel">
                <h2>Registered Students ({{ students|length }})</h2>
                <table>
                    <tr><th>Name</th><th>Email</th><th>Student ID</th></tr>
                    {% for student in students %}
                    <tr><td>{{ student.name }}</td><td>{{ student.email }}</td><td>{{ student.id }}</td></tr>
                    {% else %}
                    <tr><td colspan="3">No students registered yet.</td></tr>
                    {% endfor %}
                </table>
            </section>
        </main>
    </body>
    </html>
    """,
    total_students=total_students,
    total_internships=total_internships,
    total_applications=total_applications,
    pending=pending,
    reviewed=reviewed,
    accepted=accepted,
    rejected=rejected,
    applications=applications,
    students=students,
    internship_list=internships_list,
    users={u.id: u for u in User.query.all()},
    internships={i.id: i for i in Internship.query.all()},
    search=search,
    status_filter=status_filter
    )


# ---------------- ADMIN ADD INTERNSHIP ----------------

@app.route("/admin/internships/add", methods=["GET", "POST"])
@admin_required
def admin_add_internship():
    if request.method == "POST":
        item = Internship(
            title=request.form.get("title", "").strip(),
            company=request.form.get("company", "").strip(),
            location=request.form.get("location", "").strip(),
            category=request.form.get("category", "").strip(),
            work_mode=request.form.get("work_mode", "").strip(),
            stipend=request.form.get("stipend", "").strip(),
            duration=request.form.get("duration", "").strip(),
            description=request.form.get("description", "").strip()
        )

        if not item.title or not item.company:
            flash("Title and company are required.", "danger")
            return redirect(url_for("admin_add_internship"))

        db.session.add(item)
        db.session.commit()
        flash("Internship added successfully.", "success")
        return redirect(url_for("admin_dashboard"))

    return render_template_string("""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Add Internship</title>
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <style>
            body { font-family: Arial; background: #f3f5fb; padding: 30px; }
            form { background: white; max-width: 550px; margin: auto; padding: 25px; border-radius: 12px; }
            input, textarea, select, button {
                width: 100%; padding: 12px; margin: 8px 0;
                border: 1px solid #ddd; border-radius: 7px; box-sizing: border-box;
            }
            button { background: #3157d5; color: white; border: 0; cursor: pointer; }
        </style>
    </head>
    <body>
        <form method="POST">
            <h2>Add New Internship</h2>
            <input name="title" placeholder="Internship title" required>
            <input name="company" placeholder="Company name" required>
            <input name="location" placeholder="Location">
            <input name="category" placeholder="Category">
            <select name="work_mode">
                <option value="Remote">Remote</option>
                <option value="Hybrid">Hybrid</option>
                <option value="On-site">On-site</option>
            </select>
            <input name="stipend" placeholder="Stipend">
            <input name="duration" placeholder="Duration">
            <textarea name="description" placeholder="Description" rows="5"></textarea>
            <button type="submit">Add Internship</button>
            <p><a href="/admin/dashboard">Back to Dashboard</a></p>
        </form>
    </body>
    </html>
    """)


# ---------------- ADMIN DELETE INTERNSHIP ----------------

@app.route("/admin/internships/<int:internship_id>/delete", methods=["POST"])
@admin_required
def admin_delete_internship(internship_id):
    item = Internship.query.get_or_404(internship_id)

    Application.query.filter_by(
        internship_id=internship_id
    ).delete()

    db.session.delete(item)
    db.session.commit()

    flash("Internship deleted successfully.", "success")
    return redirect(url_for("admin_dashboard"))


# ---------------- ADMIN UPDATE APPLICATION STATUS ----------------

@app.route("/admin/applications/<int:application_id>/status", methods=["POST"])
@admin_required
def admin_update_status(application_id):
    application = Application.query.get_or_404(application_id)
    status = request.form.get("status", "")

    allowed_statuses = ["Pending", "Reviewed", "Accepted", "Rejected"]

    if status not in allowed_statuses:
        abort(400)

    application.status = status
    db.session.commit()

    flash("Application status updated.", "success")
    return redirect(url_for("admin_dashboard"))


# ---------------- ADMIN LOGOUT ----------------

@app.route("/admin/logout")
def admin_logout():
    session.pop("admin_id", None)
    return redirect(url_for("admin_login"))


# ---------------- ERROR PAGE ----------------

@app.errorhandler(404)
def page_not_found(error):
    return render_template("404.html"), 404


# ---------------- RUN APPLICATION ----------------

# Initialize database whenever the application is loaded,
# including when it is started by Gunicorn on Render.
with app.app_context():
    init_db()


if __name__ == "__main__":
    app.run(debug=True, port=5002)