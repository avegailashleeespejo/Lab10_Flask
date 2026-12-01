import os

from flask import Flask, render_template, redirect, url_for, request, flash
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash

from forms import RegisterForm, LoginForm
from models import db, User, Student


app = Flask(__name__, instance_relative_config=True)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "my-secret-key")
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///app.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"
login_manager.login_message = "Please log in to access this page."


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


@app.route("/")
def home():
    return render_template(
        "home.html",
        name="Espejo",
        section="BSECE",
    )


@app.route("/about")
def about():
    return render_template("about.html")


@app.route("/contact")
def contact():
    return render_template("contact.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    form = RegisterForm()
    if form.validate_on_submit():
        existing_user = User.query.filter_by(email=form.email.data).first()
        if existing_user:
            flash("Email already registered.")
            return redirect(url_for("register"))

        hashed_pw = generate_password_hash(form.password.data)
        role = "admin" if User.query.count() == 0 else "viewer"
        user = User(email=form.email.data, password=hashed_pw, role=role)
        db.session.add(user)
        db.session.commit()
        flash("Registration successful!")
        return redirect(url_for("login"))
    return render_template("register.html", form=form)


@app.route("/login", methods=["GET", "POST"])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user and check_password_hash(user.password, form.password.data):
            login_user(user)
            flash("Logged in successfully.")
            return redirect(url_for("students"))
        flash("Invalid email or password.")
    return render_template("login.html", form=form)


@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been logged out.")
    return redirect(url_for("home"))


@app.route("/students")
@login_required
def students():
    student_list = Student.query.order_by(Student.full_name.asc()).all()
    return render_template("students.html", students=student_list)


@app.route("/add-student", methods=["POST"])
@login_required
def add_student():
    if getattr(current_user, "role", "viewer") != "admin":
        flash("Only admin users can add students.")
        return redirect(url_for("students"))

    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip()
    if not name or not email:
        flash("Name and email are required.")
        return redirect(url_for("students"))

    existing_student = Student.query.filter_by(email=email).first()
    if existing_student:
        flash("A student with that email already exists.")
        return redirect(url_for("students"))

    db.session.add(Student(full_name=name, email=email))
    db.session.commit()
    flash("Student added successfully.")
    return redirect(url_for("students"))


@app.route("/delete-student/<int:id>")
@login_required
def delete_student(id):
    if getattr(current_user, "role", "viewer") != "admin":
        flash("Only admin users can delete students.")
        return redirect(url_for("students"))

    student = db.session.get(Student, id)
    if student is None:
        flash("Student not found.")
        return redirect(url_for("students"))

    db.session.delete(student)
    db.session.commit()
    flash("Student deleted successfully.")
    return redirect(url_for("students"))


@app.errorhandler(404)
def page_not_found(error):
    return render_template("404.html"), 404


with app.app_context():
    os.makedirs(app.instance_path, exist_ok=True)
    db.create_all()


if __name__ == "__main__":
    app.run(debug=True)
