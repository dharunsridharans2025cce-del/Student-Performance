"""
modules/charts.py

Matplotlib-based chart generation for the Student Performance
Predictor & Study Planner.

This module contains ONLY chart-building logic: every function takes
plain data (or Student objects) as input and saves a PNG image to
disk, returning the file path. It does not embed charts into any GUI
widget - that responsibility belongs to modules/gui.py, which can load
the resulting PNG files (e.g. into a Tkinter Label/PhotoImage) or embed
a Matplotlib Figure itself using these functions as a reference.

Python version: 3.11
Dependency: matplotlib
"""

from __future__ import annotations

import os
from typing import Dict, List

import matplotlib
# Use a non-interactive backend since this module only saves PNG files
# and never displays a window itself; this also avoids requiring a
# display/DISPLAY environment when charts are generated headlessly.
matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402  (import after backend set)

from modules.student import Student
from modules.utils import SUBJECTS

# Consistent color palette used across all charts for visual coherence.
_BAR_COLOR: str = "#4C72B0"
_PIE_COLORS: List[str] = [
    "#4C72B0", "#DD8452", "#55A868", "#C44E52", "#8172B2",
    "#937860", "#DA8BC3", "#8C8C8C", "#CCB974", "#64B5CD",
]
_ATTENDANCE_GOOD_COLOR: str = "#55A868"
_ATTENDANCE_LOW_COLOR: str = "#C44E52"


def _ensure_directory(path: str) -> None:
    """
    Ensure the parent directory of `path` exists, creating it if
    necessary, so save calls never fail due to a missing folder.

    Args:
        path: The full file path a chart is about to be saved to.
    """
    directory = os.path.dirname(path)
    if directory and not os.path.isdir(directory):
        os.makedirs(directory, exist_ok=True)


def generate_marks_bar_chart(student: Student, output_path: str) -> str:
    """
    Generate a bar chart of a single student's marks across all
    subjects and save it as a PNG.

    Args:
        student: The Student whose subject-wise marks should be
            plotted.
        output_path: Full file path (including filename and .png
            extension) to save the chart to.

    Returns:
        The path the chart was saved to (same as `output_path`).
    """
    _ensure_directory(output_path)

    subjects = list(student.marks.keys())
    marks = [student.marks[subject] for subject in subjects]

    figure, axes = plt.subplots(figsize=(7, 4.5))
    bars = axes.bar(subjects, marks, color=_BAR_COLOR)

    # Annotate each bar with its numeric value for readability.
    for bar, mark in zip(bars, marks):
        axes.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 1.5,
            f"{mark:.0f}",
            ha="center",
            va="bottom",
            fontsize=9,
        )

    axes.set_title(f"Subject-wise Marks: {student.name}")
    axes.set_xlabel("Subject")
    axes.set_ylabel("Marks (out of 100)")
    axes.set_ylim(0, 110)
    axes.grid(axis="y", linestyle="--", alpha=0.4)

    figure.tight_layout()
    figure.savefig(output_path, dpi=150)
    plt.close(figure)

    return output_path


def generate_marks_pie_chart(student: Student, output_path: str) -> str:
    """
    Generate a pie chart showing each subject's proportional share of
    a single student's total marks, and save it as a PNG.

    Args:
        student: The Student whose marks distribution should be
            plotted.
        output_path: Full file path (including filename and .png
            extension) to save the chart to.

    Returns:
        The path the chart was saved to (same as `output_path`).
    """
    _ensure_directory(output_path)

    subjects = list(student.marks.keys())
    marks = [student.marks[subject] for subject in subjects]
    total = sum(marks)

    figure, axes = plt.subplots(figsize=(6, 6))

    if total <= 0:
        # Avoid a divide-by-zero / empty pie chart; show a placeholder
        # instead so the function never raises on an all-zero record.
        axes.text(
            0.5, 0.5, "No marks recorded",
            ha="center", va="center", fontsize=12,
        )
        axes.axis("off")
    else:
        axes.pie(
            marks,
            labels=subjects,
            autopct="%1.1f%%",
            colors=_PIE_COLORS[: len(subjects)],
            startangle=90,
            wedgeprops={"edgecolor": "white", "linewidth": 1},
        )
        axes.axis("equal")  # Ensure the pie is drawn as a circle.

    axes.set_title(f"Marks Distribution: {student.name}")

    figure.tight_layout()
    figure.savefig(output_path, dpi=150)
    plt.close(figure)

    return output_path


def generate_attendance_chart(students: List[Student], output_path: str) -> str:
    """
    Generate a bar chart comparing attendance percentage across a list
    of students, color-coded by whether each student meets the
    attendance threshold, and save it as a PNG.

    Args:
        students: The list of Student objects to plot attendance for.
        output_path: Full file path (including filename and .png
            extension) to save the chart to.

    Returns:
        The path the chart was saved to (same as `output_path`).
    """
    _ensure_directory(output_path)

    names = [student.name for student in students]
    attendances = [student.attendance for student in students]
    colors = [
        _ATTENDANCE_LOW_COLOR if student.attendance < 75 else _ATTENDANCE_GOOD_COLOR
        for student in students
    ]

    figure, axes = plt.subplots(figsize=(max(7, len(students) * 0.6), 4.5))

    if not students:
        axes.text(
            0.5, 0.5, "No student data available",
            ha="center", va="center", fontsize=12,
        )
        axes.axis("off")
    else:
        axes.bar(names, attendances, color=colors)
        axes.axhline(
            y=75, color="black", linestyle="--", linewidth=1,
            label="Attendance Threshold (75%)",
        )
        axes.set_ylim(0, 100)
        axes.set_ylabel("Attendance (%)")
        axes.set_xlabel("Student")
        axes.set_title("Student Attendance Overview")
        axes.legend(loc="lower right", fontsize=8)
        axes.grid(axis="y", linestyle="--", alpha=0.4)
        plt.setp(axes.get_xticklabels(), rotation=45, ha="right")

    figure.tight_layout()
    figure.savefig(output_path, dpi=150)
    plt.close(figure)

    return output_path


def generate_grade_distribution_chart(
    grade_counts: Dict[str, int], output_path: str
) -> str:
    """
    Generate a bar chart showing how many students received each
    letter grade across the class, and save it as a PNG.

    Args:
        grade_counts: A dictionary mapping grade label (e.g. "A+",
            "B", "F") to the number of students who received that
            grade, typically produced by
            modules.predictor.Predictor.grade_distribution().
        output_path: Full file path (including filename and .png
            extension) to save the chart to.

    Returns:
        The path the chart was saved to (same as `output_path`).
    """
    _ensure_directory(output_path)

    # Present grades in a fixed, meaningful order rather than whatever
    # arbitrary order the dictionary happens to have.
    grade_order = ["A+", "A", "B+", "B", "C", "D", "F"]
    ordered_grades = [g for g in grade_order if g in grade_counts]
    counts = [grade_counts[g] for g in ordered_grades]

    figure, axes = plt.subplots(figsize=(6.5, 4.5))

    if not ordered_grades:
        axes.text(
            0.5, 0.5, "No grade data available",
            ha="center", va="center", fontsize=12,
        )
        axes.axis("off")
    else:
        bars = axes.bar(ordered_grades, counts, color=_PIE_COLORS[: len(ordered_grades)])
        for bar, count in zip(bars, counts):
            axes.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height() + 0.05,
                str(count),
                ha="center",
                va="bottom",
                fontsize=9,
            )
        axes.set_title("Class Grade Distribution")
        axes.set_xlabel("Grade")
        axes.set_ylabel("Number of Students")
        axes.grid(axis="y", linestyle="--", alpha=0.4)

    figure.tight_layout()
    figure.savefig(output_path, dpi=150)
    plt.close(figure)

    return output_path


def generate_performance_distribution_chart(
    performance_counts: Dict[str, int], output_path: str
) -> str:
    """
    Generate a pie chart showing the proportion of students in each
    predicted performance category (e.g. Outstanding, Excellent, Good,
    Average, Needs Improvement), and save it as a PNG.

    Args:
        performance_counts: A dictionary mapping performance label to
            the number of students in that category, typically
            produced by
            modules.predictor.Predictor.performance_distribution().
        output_path: Full file path (including filename and .png
            extension) to save the chart to.

    Returns:
        The path the chart was saved to (same as `output_path`).
    """
    _ensure_directory(output_path)

    # Present categories in a fixed, meaningful order.
    category_order = ["Outstanding", "Excellent", "Good", "Average", "Needs Improvement"]
    ordered_categories = [c for c in category_order if c in performance_counts]
    counts = [performance_counts[c] for c in ordered_categories]

    figure, axes = plt.subplots(figsize=(6.5, 6.5))

    if not ordered_categories or sum(counts) <= 0:
        axes.text(
            0.5, 0.5, "No performance data available",
            ha="center", va="center", fontsize=12,
        )
        axes.axis("off")
    else:
        axes.pie(
            counts,
            labels=ordered_categories,
            autopct="%1.1f%%",
            colors=_PIE_COLORS[: len(ordered_categories)],
            startangle=90,
            wedgeprops={"edgecolor": "white", "linewidth": 1},
        )
        axes.axis("equal")

    axes.set_title("Class Performance Distribution")

    figure.tight_layout()
    figure.savefig(output_path, dpi=150)
    plt.close(figure)

    return output_path


def generate_subject_average_chart(
    subject_averages: Dict[str, float], output_path: str
) -> str:
    """
    Generate a bar chart showing the class-wide average marks for each
    subject, useful for identifying which subjects the class as a
    whole is struggling with.

    Args:
        subject_averages: A dictionary mapping subject name to the
            class-wide average mark for that subject, typically
            produced by
            modules.predictor.Predictor.subject_wise_average().
        output_path: Full file path (including filename and .png
            extension) to save the chart to.

    Returns:
        The path the chart was saved to (same as `output_path`).
    """
    _ensure_directory(output_path)

    # Present subjects in the canonical SUBJECTS order where possible.
    ordered_subjects = [s for s in SUBJECTS if s in subject_averages]
    averages = [subject_averages[s] for s in ordered_subjects]

    figure, axes = plt.subplots(figsize=(7, 4.5))

    if not ordered_subjects:
        axes.text(
            0.5, 0.5, "No subject data available",
            ha="center", va="center", fontsize=12,
        )
        axes.axis("off")
    else:
        bars = axes.bar(ordered_subjects, averages, color=_BAR_COLOR)
        for bar, avg in zip(bars, averages):
            axes.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height() + 1.5,
                f"{avg:.1f}",
                ha="center",
                va="bottom",
                fontsize=9,
            )
        axes.set_title("Class Average by Subject")
        axes.set_xlabel("Subject")
        axes.set_ylabel("Average Marks")
        axes.set_ylim(0, 110)
        axes.grid(axis="y", linestyle="--", alpha=0.4)

    figure.tight_layout()
    figure.savefig(output_path, dpi=150)
    plt.close(figure)

    return output_path