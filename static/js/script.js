
let assignments = [];
let courses = [];

const form = document.getElementById("assignment-form");
const courseForm = document.getElementById("course-form");

const nameInput = document.getElementById("assignment-name");
const courseInput = document.getElementById("course");
const dateInput = document.getElementById("due-date");
const descriptionInput = document.getElementById("description");

const assignmentIdInput = document.getElementById("assignment-id");
const saveButton = document.getElementById("save-button");
const cancelButton = document.getElementById("cancel-button");


// LOAD DASHBOARD
async function loadDashboard(selectedCourseId = null) {

    try {
        const response = await fetch("/api/dashboard");
        const data = await response.json();

        if (!response.ok) {
            alert(data.error || "Could not load dashboard.");
            return;
        }

        assignments = data.assignments;
        courses = data.courses;

        displayCourses(selectedCourseId);
        displayDashboard();

    } catch (error) {
        console.error("Dashboard error:", error);
        alert("Could not connect to the server.");
    }
}


// DISPLAY COURSES
function displayCourses(selectedCourseId = null) {

    courseInput.innerHTML = '<option value="">Select a course</option>';

    courses.forEach(course => {

        const option = document.createElement("option");

        option.value = course.course_id;

        option.textContent = course.course_code
            ? course.course_code + " - " + course.course_name
            : course.course_name;

        courseInput.appendChild(option);
    });

    if (selectedCourseId !== null) {
        courseInput.value = String(selectedCourseId);
    }
}


// ADD COURSE
courseForm.addEventListener("submit", async function(event) {

    event.preventDefault();

    const course = {
        course_name: document.getElementById("course-name").value.trim(),
        course_code: document.getElementById("course-code").value.trim()
    };

    if (!course.course_name) {
        document.getElementById("course-message").textContent =
            "Please enter a course name.";
        return;
    }

    try {

        const response = await fetch("/api/courses", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(course)
        });

        const result = await response.json();

        if (!response.ok) {
            document.getElementById("course-message").textContent =
                result.error || "Could not add course.";
            return;
        }

        courseForm.reset();

        document.getElementById("course-message").textContent =
            result.message || "Course added successfully!";

        await loadDashboard(result.course_id || null);

    } catch (error) {
        console.error("Add course error:", error);
        document.getElementById("course-message").textContent =
            "Could not connect to the server.";
    }
});


// ADD OR EDIT ASSIGNMENT
form.addEventListener("submit", async function(event) {

    event.preventDefault();

    const assignment = {
        assignment_name: nameInput.value.trim(),
        course_id: courseInput.value,
        due_date: dateInput.value,
        description: descriptionInput.value
    };

    const id = assignmentIdInput.value;

    const url = id
        ? `/api/assignments/${id}`
        : "/api/assignments";

    const method = id ? "PUT" : "POST";

    try {

        const response = await fetch(url, {
            method: method,
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(assignment)
        });

        const result = await response.json();

        document.getElementById("message").textContent =
            result.message || result.error;

        if (!response.ok) return;

        resetForm();
        await loadDashboard();

    } catch (error) {
        console.error("Assignment error:", error);
        document.getElementById("message").textContent =
            "Could not connect to the server.";
    }
});


// EDIT ASSIGNMENT
function editAssignment(id) {

    const assignment = assignments.find(
        item => item.assignment_id === id
    );

    if (!assignment || assignment.status === "Completed") return;

    assignmentIdInput.value = assignment.assignment_id;

    nameInput.value = assignment.assignment_name;
    courseInput.value = assignment.course_id;
    dateInput.value = assignment.due_date;
    descriptionInput.value = assignment.description || "";

    document.getElementById("form-title").textContent =
        "Edit Assignment";

    saveButton.textContent = "Update Assignment";
    cancelButton.hidden = false;

    window.scrollTo({ top: 0, behavior: "smooth" });
}


// RESET FORM
function resetForm() {

    form.reset();

    assignmentIdInput.value = "";

    document.getElementById("form-title").textContent =
        "Add New Assignment";

    saveButton.textContent = "Add Assignment";

    cancelButton.hidden = true;
}

cancelButton.addEventListener("click", resetForm);


// DELETE ASSIGNMENT
async function deleteAssignment(id) {

    if (!confirm("Are you sure you want to delete this assignment?")) {
        return;
    }

    try {

        const response = await fetch(`/api/assignments/${id}`, {
            method: "DELETE"
        });

        const result = await response.json();

        document.getElementById("message").textContent =
            result.message || result.error;

        if (response.ok) await loadDashboard();

    } catch (error) {
        console.error("Delete error:", error);
        document.getElementById("message").textContent =
            "Could not connect to the server.";
    }
}


// COMPLETE OR UNDO COMPLETION
async function changeAssignmentStatus(id, status) {

    try {

        const response = await fetch(`/api/assignments/${id}/status`, {
            method: "PATCH",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ status: status })
        });

        const result = await response.json();

        document.getElementById("message").textContent =
            result.message || result.error;

        if (response.ok) await loadDashboard();

    } catch (error) {
        console.error("Status error:", error);
        document.getElementById("message").textContent =
            "Could not connect to the server.";
    }
}


// DISPLAY DASHBOARD
function displayDashboard() {

    const dueSoon = document.getElementById("due-soon-list");
    const upcoming = document.getElementById("upcoming-list");
    const completed = document.getElementById("completed-list");
    const missed = document.getElementById("missed-list");

    dueSoon.innerHTML = "";
    upcoming.innerHTML = "";
    completed.innerHTML = "";
    missed.innerHTML = "";

    const today = new Date();
    today.setHours(0, 0, 0, 0);

    assignments.forEach(assignment => {

        const dueDate = new Date(assignment.due_date + "T00:00:00");

        const daysLeft = Math.round(
            (dueDate - today) / (1000 * 60 * 60 * 24)
        );

        if (assignment.status === "Completed") {
            createAssignmentCard(assignment, completed);
        }
        else if (daysLeft < 0) {
            createAssignmentCard(assignment, missed);
        }
        else if (daysLeft <= 7) {
            createAssignmentCard(assignment, dueSoon);
        }
        else {
            createAssignmentCard(assignment, upcoming);
        }
    });

    [dueSoon, upcoming, completed, missed].forEach(list => {

        if (list.children.length === 0) {
            list.textContent = "No assignments in this section.";
        }
    });

    updateProgress();
}


// CREATE ASSIGNMENT CARD
function createAssignmentCard(assignment, container) {

    const card = document.createElement("div");

    // ASSIGN COLORS
    if (assignment.status === "Completed") {
        card.className = "assignment-card completed-card";
    }
    else if (container.id === "missed-list") {
        card.className = "assignment-card missed-card";
    }
    else if (container.id === "due-soon-list") {
        card.className = "assignment-card due-soon-card";
    }
    else if (container.id === "upcoming-list") {
        card.className = "assignment-card upcoming-card";
    }

    const title = document.createElement("h3");
    title.textContent = assignment.assignment_name;

    const course = document.createElement("p");
    course.textContent = "Course: " + assignment.course_name;

    const date = document.createElement("p");
    date.textContent = "Due Date: " + assignment.due_date;

    const description = document.createElement("p");
    description.textContent =
        "Description: " + (assignment.description || "None");

    const status = document.createElement("p");
    status.textContent = "Status: " + assignment.status;

    card.append(title, course, date, description, status);

    if (assignment.status === "Completed") {

        const undoButton = document.createElement("button");
        undoButton.textContent = "Mark as Pending";

        undoButton.onclick = () => {
            changeAssignmentStatus(
                assignment.assignment_id,
                "Pending"
            );
        };

        card.appendChild(undoButton);

    } else {

        const editButton = document.createElement("button");
        editButton.textContent = "Edit";

        editButton.onclick = () => {
            editAssignment(assignment.assignment_id);
        };

        const deleteButton = document.createElement("button");
        deleteButton.textContent = "Delete";

        deleteButton.onclick = () => {
            deleteAssignment(assignment.assignment_id);
        };

        const completeButton = document.createElement("button");
        completeButton.textContent = "Mark Completed";

        completeButton.onclick = () => {
            changeAssignmentStatus(
                assignment.assignment_id,
                "Completed"
            );
        };

        card.append(editButton, deleteButton, completeButton);
    }

    container.appendChild(card);
}


// UPDATE PROGRESS
function updateProgress() {

    const total = assignments.length;

    const completed = assignments.filter(
        item => item.status === "Completed"
    ).length;

    const percentage = total > 0
        ? Math.round((completed / total) * 100)
        : 0;

    document.getElementById("progress-fill").style.width =
        percentage + "%";

    document.getElementById("progress-text").textContent =
        percentage + "% Completed (" + completed + " of " + total + ")";
}


// START APPLICATION
loadDashboard();
