"""
modules/student.py

Defines the Student class: an object-oriented representation of a
single student's academic record, wrapping the raw data (name, roll
number, attendance, marks) together with the calculation, prediction,
and study-plan logic from modules/utils.py.

Other modules (gui, charts, reports) should generally work with
Student instances rather than raw dictionaries, converting to/from
dictionaries only at the database boundary via to_dict()/from_dict().

Python version: 3.11
"""

from __future__ import annotations

from typing import Dict, List, Union

from modules.utils import (
    SUBJECTS,
    attendance_status,
    calculate_average,
    calculate_grade,
    calculate_percentage,
    calculate_total,
    generate_study_plan,
    predict_performance,
    safe_float,
    safe_int,
    weak_subjects,
)


class Student:
    """
    Represents a single student and all the derived academic metrics
    (total, average, percentage, grade, predicted performance, weak
    subjects, attendance status, and a personalized study plan) that
    can be computed from their raw marks and attendance.
    """

    def __init__(
        self,
        name: str,
        roll: Union[int, str],
        attendance: Union[int, float, str],
        marks: Dict[str, Union[int, float, str]],
    ) -> None:
        """
        Initialize a Student.

        Args:
            name: The student's full name.
            roll: The student's roll number (unique identifier).
            attendance: Attendance percentage (0-100).
            marks: Mapping of subject name -> marks (0-100). Any
                subject listed in utils.SUBJECTS that is missing from
                `marks` is defaulted to 0.0, so every Student always
                has a complete, well-typed marks dictionary.
        """
        self.name: str = str(name).strip()
        self.roll: int = safe_int(roll)
        self.attendance: float = safe_float(attendance)

        # Normalize marks into a complete, float-typed dictionary
        # covering exactly the subjects defined in utils.SUBJECTS, in
        # that canonical order.
        self.marks: Dict[str, float] = {
            subject: safe_float(marks.get(subject, 0.0)) for subject in SUBJECTS
        }

    # -----------------------------------------------------------------
    # Derived academic metrics
    # -----------------------------------------------------------------

    def total(self) -> float:
        """
        Calculate the total marks across all subjects.

        Returns:
            The sum of marks in all subjects, as a float.
        """
        return calculate_total(self.marks)

    def average(self) -> float:
        """
        Calculate the average mark across all subjects.

        Returns:
            The average mark, as a float.
        """
        return calculate_average(self.marks)

    def percentage(self) -> float:
        """
        Calculate the overall percentage (assuming each subject is out
        of 100).

        Returns:
            The percentage, as a float between 0.0 and 100.0.
        """
        return calculate_percentage(self.marks)

    def grade(self) -> str:
        """
        Determine the student's letter grade based on their average.

        Returns:
            A letter grade string (e.g. "A+", "B", "F"), as defined by
            utils.GRADE_RULES.
        """
        return calculate_grade(self.average())

    def performance(self) -> str:
        """
        Predict the student's overall performance category based on
        their average.

        Returns:
            One of "Outstanding", "Excellent", "Good", "Average",
            "Needs Improvement", as defined by utils.PERFORMANCE_RULES.
        """
        return predict_performance(self.average())

    def weak_subjects(self) -> List[str]:
        """
        Identify subjects where the student's marks are below the
        weak-subject threshold (utils.WEAK_MARK).

        Returns:
            A list of subject names the student is weak in.
        """
        return weak_subjects(self.marks)

    def attendance_status(self) -> str:
        """
        Classify the student's attendance as good or low.

        Returns:
            "Low Attendance" if below utils.ATTENDANCE_LIMIT, otherwise
            "Good Attendance".
        """
        return attendance_status(self.attendance)

    def study_plan(self) -> Dict[str, List[str]]:
        """
        Generate a personalized weekly study plan based on this
        student's weak subjects.

        Returns:
            A dictionary mapping each day of the week to a list of
            recommended study activities for that day.
        """
        return generate_study_plan(self.weak_subjects())

    # -----------------------------------------------------------------
    # Serialization helpers
    # -----------------------------------------------------------------

    def to_dict(self) -> Dict[str, Union[str, int, float]]:
        """
        Convert this Student into a flat dictionary suitable for CSV
        persistence (e.g. via modules.database.StudentDatabase) or for
        passing to GUI widgets, chart builders, and report generators.

        Returns:
            A dictionary with keys: "roll", "name", "attendance", and
            one entry per subject in utils.SUBJECTS.
        """
        record: Dict[str, Union[str, int, float]] = {
            "roll": self.roll,
            "name": self.name,
            "attendance": self.attendance,
        }
        for subject in SUBJECTS:
            record[subject] = self.marks[subject]
        return record

    @classmethod
    def from_dict(cls, data: Dict[str, Union[str, int, float]]) -> "Student":
        """
        Construct a Student instance from a flat dictionary, such as a
        row returned by modules.database.StudentDatabase.

        Args:
            data: A dictionary expected to contain "name", "roll",
                "attendance", and (optionally) one key per subject in
                utils.SUBJECTS. Missing subject keys default to 0.0.

        Returns:
            A new Student instance populated from `data`.
        """
        marks: Dict[str, Union[int, float, str]] = {
            subject: data.get(subject, 0.0) for subject in SUBJECTS
        }
        return cls(
            name=str(data.get("name", "")),
            roll=data.get("roll", 0),
            attendance=data.get("attendance", 0.0),
            marks=marks,
        )

    # -----------------------------------------------------------------
    # Convenience dunder methods
    # -----------------------------------------------------------------

    def __repr__(self) -> str:
        """
        Developer-friendly representation, useful for debugging and
        console output (e.g. when printing a list of Student objects).

        Returns:
            A concise string identifying the student, their roll
            number, and their current grade.
        """
        return (
            f"Student(roll={self.roll}, name={self.name!r}, "
            f"grade={self.grade()!r})"
        )

    def __eq__(self, other: object) -> bool:
        """
        Two Student instances are considered equal if they share the
        same roll number, since roll numbers are unique identifiers.

        Args:
            other: The object to compare against.

        Returns:
            True if `other` is a Student with the same roll number,
            False otherwise (including when `other` is not a Student).
        """
        if not isinstance(other, Student):
            return NotImplemented
        return self.roll == other.roll