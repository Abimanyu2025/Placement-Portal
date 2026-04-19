from flask import Flask, render_template, request, redirect, session
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)
app.secret_key = "secret"


app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///database.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100))
    password = db.Column(db.String(100))
    role = db.Column(db.String(20))


class Student(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer)
    name = db.Column(db.String(100))
    branch = db.Column(db.String(100))
    contact = db.Column(db.String(20))
    email = db.Column(db.String(100))
    cgpa = db.Column(db.String(10))


class Company(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer)
    name = db.Column(db.String(100))
    contact = db.Column(db.String(20))
    email = db.Column(db.String(100))
    status = db.Column(db.String(20))


class Drive(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    company_id = db.Column(db.Integer)
    title = db.Column(db.String(100))
    eligibility = db.Column(db.String(200))   
    deadline = db.Column(db.String(50))     
    status = db.Column(db.String(20))


class Application(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer)
    drive_id = db.Column(db.Integer)
    status = db.Column(db.String(20))


with app.app_context():
    db.create_all()

    if not User.query.filter_by(role="admin").first():
        admin = User(username="admin", password="admin", role="admin")
        db.session.add(admin)
        db.session.commit()

@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        role = request.form["role"] 

        user = User.query.filter_by(
            username=username,
            password=password,
            role=role
        ).first()

        if user:
            session["user_id"] = user.id
            session["role"] = user.role

            if user.role == "admin":
                return redirect("/admin")
            elif user.role == "company":
                return redirect("/company")
            elif user.role == "student":
                return redirect("/student")

        return "Invalid login"

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


@app.route("/register/<role>", methods=["GET", "POST"])
def register(role):
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        user = User(username=username, password=password, role=role)
        db.session.add(user)
        db.session.commit()

        if role == "student":
            student = Student(
                user_id=user.id,
                name=username,
                branch=request.form["branch"],
                contact=request.form["contact"],
                email=request.form["email"],
                cgpa=request.form["cgpa"]
            )
            db.session.add(student)

        elif role == "company":
            company = Company(
                user_id=user.id,
                name=username,
                contact=request.form["contact"],
                email=request.form["email"],
                status="pending"
            )
            db.session.add(company)

        db.session.commit()
        return redirect("/")

    return render_template("register.html", role=role)

@app.route("/admin")
def admin():
    if "role" not in session or session["role"] != "admin":
        return "Unauthorized"

    students = Student.query.all()
    companies = Company.query.all()
    applications = Application.query.all()
    drives = Drive.query.all()

    student_count = Student.query.count()
    company_count = Company.query.count()
    drive_count = Drive.query.count()
    application_count = Application.query.count()
    drive_map = {d.id: d for d in drives}

    student_apps_map = {}
    for app in applications:
        if app.student_id not in student_apps_map:
            student_apps_map[app.student_id] = []
        student_apps_map[app.student_id].append(app)

    return render_template(
        "admin.html",
        students=students,
        companies=companies,
        drives=drives,
        applications=applications,
        drive_map=drive_map,
        student_apps_map=student_apps_map,
        student_count=student_count,
        company_count=company_count,
        drive_count=drive_count,
        application_count=application_count 
    )
@app.route("/approve_company/<int:id>")
def approve_company(id):
    company = Company.query.get(id)
    company.status = "approved"
    db.session.commit()
    return redirect("/admin")


@app.route("/approve_drive/<int:id>")
def approve_drive(id):
    drive = Drive.query.get(id)
    drive.status = "approved"
    db.session.commit()
    return redirect("/admin")

@app.route("/update_application/<int:id>/<status>")
def update_application(id, status):
    if "role" not in session or session["role"] != "company":
        return "Unauthorized"

    app_entry = Application.query.get(id)
    app_entry.status = status
    db.session.commit()

    return redirect("/company_applications")


@app.route("/student")
def student():
    if "role" not in session or session["role"] != "student":
        return "Unauthorized"

    student = Student.query.filter_by(user_id=session["user_id"]).first()
    if not student:
        return "Student not found"

    drives = Drive.query.filter_by(status="approved").all()
    apps = Application.query.filter_by(student_id=student.id).all()

    return render_template(
        "student_dashboard.html",
        student=student,
        drives=drives,
        apps=apps
    )


@app.route("/edit_student", methods=["GET", "POST"])
def edit_student():
    if "role" not in session or session["role"] != "student":
        return "Unauthorized"

    student = Student.query.filter_by(user_id=session["user_id"]).first()

    if request.method == "POST":
        student.branch = request.form["branch"]
        student.contact = request.form["contact"]
        student.email = request.form["email"]
        student.cgpa = request.form["cgpa"]

        db.session.commit()
        return redirect("/student")

    return render_template("edit_student.html", student=student)

from datetime import datetime

@app.route("/company", methods=["GET", "POST"])
def company():
    if "role" not in session or session["role"] != "company":
        return "Unauthorized"

    company = Company.query.filter_by(user_id=session["user_id"]).first()
    if not company:
        return "Company not found"

    if company.status != "approved":
        return "Waiting for admin approval"

    if request.method == "POST":
        title = request.form["title"]
        eligibility = request.form["eligibility"]   
        deadline = request.form["deadline"]         

        drive = Drive(
            company_id=company.id,
            title=title,
            eligibility=eligibility,
            deadline=deadline,
            status="pending"
        )

        db.session.add(drive)
        db.session.commit()

    drives = Drive.query.filter_by(company_id=company.id).all()

    return render_template(
        "company_dashboard.html",
        company=company,
        drives=drives
    )

@app.route("/edit_company", methods=["GET", "POST"])
def edit_company():
    if "role" not in session or session["role"] != "company":
        return "Unauthorized"

    company = Company.query.filter_by(user_id=session["user_id"]).first()

    if request.method == "POST":
        company.contact = request.form["contact"]
        company.email = request.form["email"]

        db.session.commit()
        return redirect("/company")

    return render_template("edit_company.html", company=company)

@app.route("/company_applications")
def company_applications():
    if "role" not in session or session["role"] != "company":
        return "Unauthorized"

    company = Company.query.filter_by(user_id=session["user_id"]).first()

    drives = Drive.query.filter_by(company_id=company.id).all()
    applications = Application.query.all()
    students = Student.query.all()

    student_map = {s.id: s for s in students}

    return render_template(
        "company_applications.html",
        drives=drives,
        applications=applications,
        student_map=student_map
    )

@app.route("/apply/<int:drive_id>")
def apply(drive_id):
    if "role" not in session or session["role"] != "student":
        return "Unauthorized"

    student = Student.query.filter_by(user_id=session["user_id"]).first()

    existing = Application.query.filter_by(
        student_id=student.id,
        drive_id=drive_id
    ).first()

    if existing:
        return "Already applied"

    app_entry = Application(
        student_id=student.id,
        drive_id=drive_id,
        status="applied"
    )

    db.session.add(app_entry)
    db.session.commit()

    return redirect("/student")


if __name__ == "__main__":
    app.run(debug=True)