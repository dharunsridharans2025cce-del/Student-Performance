"""
modules/utils.py

Shared constants, validation helpers, and small pure-function utilities
used across the Student Performance Predictor & Study Planner.

This module intentionally contains no GUI, file I/O (beyond simple date
formatting), or third-party dependencies, so it can be safely imported
by every other module (database, prediction, charts, reports, gui)
without creating circular imports.

Python version: 3.11
"""

from __future__ import annotations

import random
from datetime import datetime
from typing import Dict, List, Tuple, Union

# ---------------------------------------------------------------------------
# 1. CONSTANTS
# ---------------------------------------------------------------------------

# The five subjects tracked for every student. Order matters: it is used
# consistently for CSV column ordering, GUI form field ordering, and
# report generation.
SUBJECTS: List[str] = ["Math", "Java", "Python", "DBMS", "Cloud"]

# Minimum mark (out of 100) required to pass an individual subject.
PASS_MARK: int = 50

# A subject with marks below this threshold is considered "weak" and will
# be flagged for inclusion in the personalized study plan, even if the
# student technically passed it.
WEAK_MARK: int = 70

# Attendance percentage below this threshold triggers a low-attendance
# warning in the GUI and dashboard.
ATTENDANCE_LIMIT: int = 75

# Grade boundaries, expressed as (minimum_average_inclusive, grade_label).
# Must be sorted from HIGHEST minimum average to LOWEST, because
# calculate_grade() walks the list top-down and returns the first match.
GRADE_RULES: List[Tuple[float, str]] = [
    (90.0, "A+"),
    (80.0, "A"),
    (70.0, "B+"),
    (60.0, "B"),
    (50.0, "C"),
    (35.0, "D"),
    (0.0, "F"),
]

# Performance-prediction boundaries, expressed as
# (minimum_average_inclusive, performance_label).
# Must be sorted from HIGHEST minimum average to LOWEST, for the same
# top-down matching reason as GRADE_RULES.
PERFORMANCE_RULES: List[Tuple[float, str]] = [
    (90.0, "Outstanding"),
    (75.0, "Excellent"),
    (60.0, "Good"),
    (50.0, "Average"),
    (0.0, "Needs Improvement"),
]

# Motivational quotes shown to students/teachers in the GUI or on report
# cards. Kept short and generic so they fit comfortably in dashboard
# labels and PDF report footers.
_MOTIVATION_QUOTES: List[str] = [
    "Success is the sum of small efforts, repeated day in and day out.",
    "The expert in anything was once a beginner.",
    "Don't watch the clock; do what it does. Keep going.",
    "Push yourself, because no one else is going to do it for you.",
    "Great things never come from comfort zones.",
    "Believe you can, and you're halfway there.",
    "It always seems impossible until it's done.",
    "Discipline is the bridge between goals and accomplishment.",
    "Small steps every day lead to big results.",
    "Your only limit is you. Keep learning, keep growing.",
]

# Type alias for a subject-name -> marks mapping, used throughout this
# module's function signatures for clarity.
MarksDict = Dict[str, float]


# ---------------------------------------------------------------------------
# 2. CALCULATION FUNCTIONS
# ---------------------------------------------------------------------------


def calculate_total(marks: MarksDict) -> float:
    """
    Sum the marks across all subjects present in the given dictionary.

    Args:
        marks: Mapping of subject name -> marks (0-100).

    Returns:
        The total marks as a float (e.g. 425.0 for 5 subjects).
    """
    return float(sum(marks.values()))


def calculate_average(marks: MarksDict) -> float:
    """
    Compute the average mark across all subjects present in `marks`.

    Args:
        marks: Mapping of subject name -> marks (0-100).

    Returns:
        The average as a float, or 0.0 if `marks` is empty (avoids a
        ZeroDivisionError for an incomplete/empty record).
    """
    if not marks:
        return 0.0
    return calculate_total(marks) / len(marks)


def calculate_percentage(marks: MarksDict) -> float:
    """
    Compute the overall percentage, assuming each subject is marked out
    of 100.

    Args:
        marks: Mapping of subject name -> marks (0-100).

    Returns:
        Percentage as a float between 0.0 and 100.0. Since each subject
        is out of 100, percentage is numerically equal to the average,
        but this function is kept separate from calculate_average() to
        keep the domain concept explicit and to make it easy to change
        the max-marks-per-subject assumption in one place later.
    """
    if not marks:
        return 0.0
    max_possible = len(marks) * 100.0
    return (calculate_total(marks) / max_possible) * 100.0


def calculate_grade(avg: float) -> str:
    """
    Convert a numeric average into a letter grade using GRADE_RULES.

    Args:
        avg: The student's average mark (0-100).

    Returns:
        The letter grade string (e.g. "A+", "B", "F").
    """
    for minimum, label in GRADE_RULES:
        if avg >= minimum:
            return label
    # Defensive fallback; GRADE_RULES always has a (0.0, "F") entry so
    # this line should be unreachable for any non-negative avg.
    return "F"


def predict_performance(avg: float) -> str:
    """
    Predict a qualitative performance category from the numeric average
    using PERFORMANCE_RULES.

    Args:
        avg: The student's average mark (0-100).

    Returns:
        One of: "Outstanding", "Excellent", "Good", "Average",
        "Needs Improvement".
    """
    for minimum, label in PERFORMANCE_RULES:
        if avg >= minimum:
            return label
    # Defensive fallback; PERFORMANCE_RULES always has a (0.0, ...) entry.
    return "Needs Improvement"


def weak_subjects(marks: MarksDict) -> List[str]:
    """
    Identify subjects where the student's marks fall below WEAK_MARK.

    Args:
        marks: Mapping of subject name -> marks (0-100).

    Returns:
        A list of subject names (preserving SUBJECTS order where
        possible) whose marks are strictly below WEAK_MARK.
    """
    weak: List[str] = []
    for subject in SUBJECTS:
        if subject in marks and marks[subject] < WEAK_MARK:
            weak.append(subject)
    # Include any subjects not in the canonical SUBJECTS list as well,
    # so the function stays correct even if custom subjects are used.
    for subject, mark in marks.items():
        if subject not in SUBJECTS and mark < WEAK_MARK:
            weak.append(subject)
    return weak


def attendance_status(attendance: float) -> str:
    """
    Classify attendance percentage as "Good" or "Low".

    Args:
        attendance: Attendance percentage (0-100).

    Returns:
        "Low Attendance" if attendance is below ATTENDANCE_LIMIT,
        otherwise "Good Attendance".
    """
    if attendance < ATTENDANCE_LIMIT:
        return "Low Attendance"
    return "Good Attendance"


def generate_study_plan(weak_subject_list: List[str]) -> Dict[str, List[str]]:
    """
    Build a simple personalized weekly study plan for a student's weak
    subjects, spreading focus across the 7 days of the week.

    Args:
        weak_subject_list: Subjects the student is weak in (as returned
            by weak_subjects()).

    Returns:
        A dictionary mapping each day name ("Monday" ... "Sunday") to a
        list of recommended focus activities for that day. If there are
        no weak subjects, every day recommends general revision instead.
    """
    days = [
        "Monday",
        "Tuesday",
        "Wednesday",
        "Thursday",
        "Friday",
        "Saturday",
        "Sunday",
    ]

    plan: Dict[str, List[str]] = {}

    if not weak_subject_list:
        # No weak subjects: recommend light, well-rounded revision so
        # the plan is never empty/misleading.
        for day in days:
            plan[day] = ["General revision of all subjects (30-45 min)"]
        return plan

    # Cycle through weak subjects across the week so each one gets
    # dedicated focus time, and reserve Sunday for revision/practice
    # tests covering everything weak.
    study_days = days[:-1]  # Monday - Saturday
    for index, day in enumerate(study_days):
        subject = weak_subject_list[index % len(weak_subject_list)]
        plan[day] = [
            f"Focused study session: {subject} (45-60 min)",
            f"Practice problems / exercises: {subject} (30 min)",
        ]

    # Sunday: consolidated revision + a mock test of all weak subjects.
    plan["Sunday"] = [
        "Revise all weak subjects: " + ", ".join(weak_subject_list),
        "Take a short self-assessment/mock test on weak subjects",
    ]

    return plan


# ---------------------------------------------------------------------------
# 3. VALIDATION FUNCTIONS
# ---------------------------------------------------------------------------


def validate_marks(value: Union[str, int, float]) -> bool:
    """
    Check whether `value` is a valid mark: numeric and within [0, 100].

    Args:
        value: Raw input, typically a string from a GUI entry field, but
            an int/float is also accepted.

    Returns:
        True if `value` can be interpreted as a float in [0, 100],
        False otherwise (including non-numeric input).
    """
    try:
        number = float(value)
    except (TypeError, ValueError):
        return False
    return 0.0 <= number <= 100.0


def validate_attendance(value: Union[str, int, float]) -> bool:
    """
    Check whether `value` is a valid attendance percentage in [0, 100].

    Args:
        value: Raw input, typically a string from a GUI entry field, but
            an int/float is also accepted.

    Returns:
        True if `value` can be interpreted as a float in [0, 100],
        False otherwise.
    """
    try:
        number = float(value)
    except (TypeError, ValueError):
        return False
    return 0.0 <= number <= 100.0


def validate_name(name: str) -> bool:
    """
    Check whether `name` is a plausible student name: non-empty after
    stripping whitespace, and containing only letters, spaces, dots,
    apostrophes, or hyphens (covers names like "Mary-Jane" or "O'Neil").

    Args:
        name: The raw name string to validate.

    Returns:
        True if the name looks valid, False otherwise.
    """
    if not isinstance(name, str):
        return False
    trimmed = name.strip()
    if not trimmed:
        return False
    allowed_extra_chars = {" ", ".", "'", "-"}
    return all(char.isalpha() or char in allowed_extra_chars for char in trimmed)


def validate_roll(roll: Union[str, int]) -> bool:
    """
    Check whether `roll` is a valid roll number: a positive integer
    (optionally supplied as a numeric string).

    Args:
        roll: The raw roll number, as a string or int.

    Returns:
        True if `roll` represents a positive integer, False otherwise.
    """
    try:
        number = int(str(roll).strip())
    except (TypeError, ValueError):
        return False
    return number > 0


# ---------------------------------------------------------------------------
# 4. SAFE CONVERSION / DATE HELPERS
# ---------------------------------------------------------------------------


def current_date() -> str:
    """
    Get today's date formatted for display in the GUI and PDF reports.

    Returns:
        The current date as a string in "DD-MM-YYYY" format.
    """
    return datetime.now().strftime("%d-%m-%Y")


def safe_int(value: Union[str, int, float, None], default: int = 0) -> int:
    """
    Safely convert `value` to an int, falling back to `default` if the
    conversion is not possible (e.g. empty string, None, non-numeric text).

    Args:
        value: The raw value to convert.
        default: The fallback value to return on failure. Defaults to 0.

    Returns:
        The converted int, or `default` if conversion fails.
    """
    try:
        if value is None:
            return default
        # Convert via float first so strings like "85.0" also succeed.
        return int(float(value))
    except (TypeError, ValueError):
        return default


def safe_float(value: Union[str, int, float, None], default: float = 0.0) -> float:
    """
    Safely convert `value` to a float, falling back to `default` if the
    conversion is not possible (e.g. empty string, None, non-numeric text).

    Args:
        value: The raw value to convert.
        default: The fallback value to return on failure. Defaults to 0.0.

    Returns:
        The converted float, or `default` if conversion fails.
    """
    try:
        if value is None:
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


# ---------------------------------------------------------------------------
# 5. MISC HELPERS
# ---------------------------------------------------------------------------


def format_student_record(record: Dict[str, Union[str, int, float]]) -> str:
    """
    Build a human-readable, multi-line summary of a single student
    record, suitable for display in a details panel, tooltip, or
    console/debug output.

    Args:
        record: A dictionary expected to contain at least "name",
            "roll", "attendance", and one key per subject in SUBJECTS.
            Missing keys are gracefully reported as "N/A".

    Returns:
        A formatted multi-line string summarizing the student.
    """
    name = record.get("name", "N/A")
    roll = record.get("roll", "N/A")
    attendance = record.get("attendance", "N/A")

    # Build the marks-per-subject portion of the summary.
    marks: MarksDict = {
        subject: safe_float(record.get(subject))
        for subject in SUBJECTS
        if subject in record
    }

    lines: List[str] = [
        f"Name       : {name}",
        f"Roll No    : {roll}",
        f"Attendance : {attendance}%",
        "Marks      :",
    ]
    for subject in SUBJECTS:
        if subject in record:
            lines.append(f"    {subject:<8}: {safe_float(record[subject]):.1f}")

    if marks:
        total = calculate_total(marks)
        average = calculate_average(marks)
        percentage = calculate_percentage(marks)
        grade = calculate_grade(average)
        performance = predict_performance(average)

        lines.append(f"Total      : {total:.1f}")
        lines.append(f"Average    : {average:.2f}")
        lines.append(f"Percentage : {percentage:.2f}%")
        lines.append(f"Grade      : {grade}")
        lines.append(f"Performance: {performance}")

    return "\n".join(lines)


def random_motivation_quote() -> str:
    """
    Pick a random motivational quote, e.g. for display on the dashboard
    or at the bottom of a generated PDF report card.

    Returns:
        A randomly selected quote string from _MOTIVATION_QUOTES.
    """
    return random.choice(_MOTIVATION_QUOTES)


def percentage_to_gpa(percentage: float) -> float:
    """
    Convert an overall percentage (0-100) into an approximate 10-point
    GPA scale, using the common linear formula: GPA = percentage / 9.5.

    Args:
        percentage: Overall percentage (0-100).

    Returns:
        The GPA rounded to 2 decimal places, clamped to the [0.0, 10.0]
        range to guard against out-of-range input.
    """
    gpa = percentage / 9.5
    clamped_gpa = max(0.0, min(10.0, gpa))
    return round(clamped_gpa, 2)