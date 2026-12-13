
import mysql.connector
import os
from dotenv import load_dotenv

load_dotenv()


def get_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password=os.getenv("DATABASE_PASSWORD"),
        database="student_study_planner"
    )


# Get courses belonging to the logged-in student
def get_courses(user_id):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT course_id, course_name, course_code
        FROM Courses
        WHERE user_id = %s
        ORDER BY course_code, course_name
    """, (user_id,))

    courses = cursor.fetchall()

    cursor.close()
    connection.close()

    return courses


# Add a new course
def add_course(user_id, course_name, course_code):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO Courses (course_name, course_code, user_id)
        VALUES (%s, %s, %s)
    """, (course_name, course_code or None, user_id))

    connection.commit()

    cursor.close()
    connection.close()


# Check that a course belongs to the logged-in student
def course_belongs_to_user(user_id, course_id):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT course_id
        FROM Courses
        WHERE course_id = %s AND user_id = %s
    """, (course_id, user_id))

    result = cursor.fetchone()

    cursor.close()
    connection.close()

    return result is not None


# Get assignments
def get_assignments(user_id):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            Assignments.assignment_id,
            Assignments.assignment_name,
            Assignments.description,
            Assignments.due_date,
            Assignments.status,
            Courses.course_name,
            Courses.course_code,
            Courses.course_id
        FROM Assignments
        JOIN Courses
            ON Assignments.course_id = Courses.course_id
        WHERE Assignments.user_id = %s
        ORDER BY Assignments.due_date ASC
    """, (user_id,))

    assignments = cursor.fetchall()

    for assignment in assignments:
        assignment["due_date"] = assignment["due_date"].isoformat()

    cursor.close()
    connection.close()

    return assignments


# Add assignment
def add_assignment(user_id, name, description, due_date, course_id):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO Assignments
        (assignment_name, description, due_date, course_id, user_id)
        VALUES (%s, %s, %s, %s, %s)
    """, (name, description, due_date, course_id, user_id))

    connection.commit()

    cursor.close()
    connection.close()


# Edit assignment
def update_assignment(user_id, assignment_id, name,
                      description, due_date, course_id):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        UPDATE Assignments
        SET assignment_name = %s,
            description = %s,
            due_date = %s,
            course_id = %s
        WHERE assignment_id = %s
        AND user_id = %s
        AND status = 'Pending'
    """, (
        name, description, due_date,
        course_id, assignment_id, user_id
    ))

    connection.commit()
    updated = cursor.rowcount > 0

    cursor.close()
    connection.close()

    return updated


# Delete assignment
def delete_assignment(user_id, assignment_id):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        DELETE FROM Assignments
        WHERE assignment_id = %s AND user_id = %s
    """, (assignment_id, user_id))

    connection.commit()
    deleted = cursor.rowcount > 0

    cursor.close()
    connection.close()

    return deleted


# Change assignment status
def set_assignment_status(user_id, assignment_id, status):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        UPDATE Assignments
        SET status = %s
        WHERE assignment_id = %s AND user_id = %s
    """, (status, assignment_id, user_id))

    connection.commit()
    updated = cursor.rowcount > 0

    cursor.close()
    connection.close()

    return updated
