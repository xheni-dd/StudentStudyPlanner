
from flask import Flask, render_template, request, jsonify, redirect, url_for, session, flash
from functools import wraps
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv
import mysql.connector
import os
import database

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("APP_SECRET_KEY", "change-this-secret-key")


def login_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            if request.path.startswith("/api/"):
                return jsonify({"error": "Please log in first."}), 401
            return redirect(url_for("login"))

        return function(*args, **kwargs)

    return wrapper


# LOGIN
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        connection = database.get_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            "SELECT * FROM Users WHERE email = %s",
            (email,)
        )

        user = cursor.fetchone()

        cursor.close()
        connection.close()

        if user and check_password_hash(
            user["password_hash"], password
        ):
            session["user_id"] = user["user_id"]
            session["first_name"] = user["first_name"]

            return redirect(url_for("home"))

        flash("Incorrect email or password.")

    return render_template("login.html")


# REGISTER
@app.route("/register", methods=["POST"])
def register():

    first_name = request.form.get("first_name", "").strip()
    last_name = request.form.get("last_name", "").strip()
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    if not first_name or not last_name or not email or not password:
        flash("Please fill in all fields.")
        return redirect(url_for("login"))

    if len(password) < 8:
        flash("Password must have at least 8 characters.")
        return redirect(url_for("login"))

    # Hash password before storing it
    password_hash = generate_password_hash(password)

    connection = database.get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            INSERT INTO Users
            (first_name, last_name, email, password_hash)
            VALUES (%s, %s, %s, %s)
        """, (first_name, last_name, email, password_hash))

        connection.commit()
        flash("Account created! You can now log in.")

    except mysql.connector.IntegrityError:
        connection.rollback()
        flash("This email is already registered.")

    finally:
        cursor.close()
        connection.close()

    return redirect(url_for("login"))


# LOGOUT
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# HOME
@app.route("/")
@login_required
def home():
    return render_template("index.html")


# DASHBOARD
@app.route("/api/dashboard")
@login_required
def dashboard():

    user_id = session["user_id"]

    return jsonify({
        "assignments": database.get_assignments(user_id),
        "courses": database.get_courses(user_id)
    })


# ADD COURSE
@app.route("/api/courses", methods=["POST"])
@login_required
def create_course():

    data = request.get_json() or {}

    course_name = data.get("course_name", "").strip()
    course_code = data.get("course_code", "").strip()

    if not course_name:
        return jsonify({"error": "Enter a course name."}), 400

    database.add_course(
        session["user_id"],
        course_name,
        course_code
    )

    return jsonify({"message": "Course added successfully!"}), 201


# ADD ASSIGNMENT
@app.route("/api/assignments", methods=["POST"])
@login_required
def add_assignment():

    data = request.get_json() or {}

    name = data.get("assignment_name", "").strip()
    description = data.get("description", "")
    due_date = data.get("due_date")
    course_id = data.get("course_id")

    if not name or not due_date or not course_id:
        return jsonify({"error": "Fill in all required fields."}), 400

    try:
        course_id = int(course_id)
    except (ValueError, TypeError):
        return jsonify({"error": "Invalid course."}), 400

    user_id = session["user_id"]

    if not database.course_belongs_to_user(user_id, course_id):
        return jsonify({"error": "Select one of your courses."}), 400

    database.add_assignment(
        user_id, name, description, due_date, course_id
    )

    return jsonify({"message": "Assignment added successfully!"}), 201


# EDIT ASSIGNMENT
@app.route("/api/assignments/<int:assignment_id>", methods=["PUT"])
@login_required
def edit_assignment(assignment_id):

    data = request.get_json() or {}

    name = data.get("assignment_name", "").strip()
    description = data.get("description", "")
    due_date = data.get("due_date")
    course_id = data.get("course_id")

    if not name or not due_date or not course_id:
        return jsonify({"error": "Fill in all required fields."}), 400

    try:
        course_id = int(course_id)
    except (ValueError, TypeError):
        return jsonify({"error": "Invalid course."}), 400

    user_id = session["user_id"]

    if not database.course_belongs_to_user(user_id, course_id):
        return jsonify({"error": "Select one of your courses."}), 400

    updated = database.update_assignment(
        user_id, assignment_id, name,
        description, due_date, course_id
    )

    if not updated:
        return jsonify({"error": "Assignment not found or completed."}), 404

    return jsonify({"message": "Assignment updated successfully!"})


# DELETE ASSIGNMENT
@app.route("/api/assignments/<int:assignment_id>", methods=["DELETE"])
@login_required
def remove_assignment(assignment_id):

    deleted = database.delete_assignment(
        session["user_id"], assignment_id
    )

    if not deleted:
        return jsonify({"error": "Assignment not found."}), 404

    return jsonify({"message": "Assignment deleted successfully!"})


# COMPLETE OR UNDO ASSIGNMENT
@app.route("/api/assignments/<int:assignment_id>/status", methods=["PATCH"])
@login_required
def change_assignment_status(assignment_id):

    data = request.get_json() or {}
    status = data.get("status")

    if status not in ["Pending", "Completed"]:
        return jsonify({"error": "Invalid status."}), 400

    updated = database.set_assignment_status(
        session["user_id"],
        assignment_id,
        status
    )

    if not updated:
        return jsonify({"error": "Assignment not found."}), 404

    return jsonify({"message": "Assignment status updated!"})


if __name__ == "__main__":
    app.run(debug=True)
