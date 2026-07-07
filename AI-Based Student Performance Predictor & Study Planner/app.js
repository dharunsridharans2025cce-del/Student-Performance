const SUBJECTS = ["Math", "Java", "Python", "DBMS", "Cloud"];
const STORAGE_KEY = "student-performance-dashboard";

let students = loadStudents();
let editingRoll = null;

const form = document.getElementById("student-form");
const formTitle = document.getElementById("form-title");
const cancelEditButton = document.getElementById("cancel-edit");
const summaryCards = document.getElementById("summary-cards");
const studentsBody = document.getElementById("students-body");

init();

function init() {
  form.addEventListener("submit", handleSubmit);
  cancelEditButton.addEventListener("click", resetForm);
  studentsBody.addEventListener("click", handleTableAction);
  render();
}

function handleSubmit(event) {
  event.preventDefault();
  const payload = buildStudentPayload();

  if (!payload.name || !payload.roll || payload.attendance === "") {
    alert("Please fill in the required student details.");
    return;
  }

  if (editingRoll) {
    students = students.map((student) =>
      student.roll === editingRoll ? payload : student
    );
  } else {
    students.push(payload);
  }

  saveStudents();
  resetForm();
  render();
}

function buildStudentPayload() {
  const values = {
    name: document.getElementById("name").value.trim(),
    roll: Number(document.getElementById("roll").value),
    attendance: Number(document.getElementById("attendance").value),
  };

  SUBJECTS.forEach((subject) => {
    values[subject] = Number(document.getElementById(subject).value || 0);
  });

  const average = calculateAverage(values);
  values.average = average;
  values.grade = calculateGrade(average);
  values.performance = calculatePerformance(average);
  return values;
}

function calculateAverage(student) {
  const marks = SUBJECTS.map((subject) => student[subject] || 0);
  const total = marks.reduce((sum, value) => sum + value, 0);
  return marks.length ? total / marks.length : 0;
}

function calculateGrade(average) {
  if (average >= 90) return "A+";
  if (average >= 80) return "A";
  if (average >= 70) return "B+";
  if (average >= 60) return "B";
  if (average >= 50) return "C";
  if (average >= 35) return "D";
  return "F";
}

function calculatePerformance(average) {
  if (average >= 90) return "Outstanding";
  if (average >= 75) return "Excellent";
  if (average >= 60) return "Good";
  if (average >= 50) return "Average";
  return "Needs Improvement";
}

function render() {
  renderSummary();
  renderStudents();
}

function renderSummary() {
  const totalStudents = students.length;
  const averageAttendance =
    totalStudents > 0
      ? students.reduce((sum, student) => sum + student.attendance, 0) / totalStudents
      : 0;
  const averageMarks =
    totalStudents > 0
      ? students.reduce((sum, student) => sum + student.average, 0) / totalStudents
      : 0;
  const lowAttendance = students.filter((student) => student.attendance < 75).length;

  summaryCards.innerHTML = `
    <div class="summary-card">
      <div class="label">Students</div>
      <div class="value">${totalStudents}</div>
    </div>
    <div class="summary-card">
      <div class="label">Average Attendance</div>
      <div class="value">${averageAttendance.toFixed(1)}%</div>
    </div>
    <div class="summary-card">
      <div class="label">Average Marks</div>
      <div class="value">${averageMarks.toFixed(1)}%</div>
    </div>
    <div class="summary-card">
      <div class="label">Low Attendance</div>
      <div class="value">${lowAttendance}</div>
    </div>
  `;
}

function renderStudents() {
  if (!students.length) {
    studentsBody.innerHTML = '<tr><td colspan="11" class="empty">No student records yet.</td></tr>';
    return;
  }

  studentsBody.innerHTML = students
    .map(
      (student) => `
        <tr>
          <td>${escapeHtml(student.name)}</td>
          <td>${student.roll}</td>
          <td>${student.attendance}%</td>
          ${SUBJECTS.map((subject) => `<td>${student[subject] ?? 0}</td>`).join("")}
          <td>${student.average.toFixed(1)}</td>
          <td>${student.grade}</td>
          <td>
            <div class="actions">
              <button class="secondary" data-action="edit" data-roll="${student.roll}">Edit</button>
              <button class="danger" data-action="delete" data-roll="${student.roll}">Delete</button>
            </div>
          </td>
        </tr>
      `
    )
    .join("");
}

function handleTableAction(event) {
  const button = event.target.closest("button");
  if (!button) return;

  const action = button.getAttribute("data-action");
  const roll = Number(button.getAttribute("data-roll"));

  if (action === "delete") {
    students = students.filter((student) => student.roll !== roll);
    saveStudents();
    render();
    return;
  }

  if (action === "edit") {
    const student = students.find((entry) => entry.roll === roll);
    if (!student) return;

    editingRoll = roll;
    document.getElementById("name").value = student.name;
    document.getElementById("roll").value = student.roll;
    document.getElementById("attendance").value = student.attendance;
    SUBJECTS.forEach((subject) => {
      document.getElementById(subject).value = student[subject] ?? 0;
    });
    formTitle.textContent = "Edit Student";
    cancelEditButton.classList.remove("hidden");
    document.getElementById("name").focus();
  }
}

function resetForm() {
  form.reset();
  SUBJECTS.forEach((subject) => {
    document.getElementById(subject).value = 0;
  });
  editingRoll = null;
  formTitle.textContent = "Add Student";
  cancelEditButton.classList.add("hidden");
}

function saveStudents() {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(students));
}

function loadStudents() {
  const raw = localStorage.getItem(STORAGE_KEY);
  if (!raw) {
    return [
      {
        name: "Aisha Khan",
        roll: 101,
        attendance: 92,
        Math: 88,
        Java: 81,
        Python: 90,
        DBMS: 85,
        Cloud: 78,
        average: 84.4,
        grade: "A",
        performance: "Excellent",
      },
      {
        name: "Noah Patel",
        roll: 102,
        attendance: 71,
        Math: 74,
        Java: 68,
        Python: 79,
        DBMS: 72,
        Cloud: 70,
        average: 72.6,
        grade: "B+",
        performance: "Good",
      },
    ];
  }

  try {
    return JSON.parse(raw);
  } catch {
    return [];
  }
}

function escapeHtml(value) {
  return String(value)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/\"/g, "&quot;");
}
