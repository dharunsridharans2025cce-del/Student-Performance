"""
modules/predictor.py

Batch-level analysis and prediction logic for the Student Performance
Predictor & Study Planner.

While modules/student.py handles per-student calculations (total,
average, grade, weak subjects, etc.), this module operates across a
*collection* of Student objects: ranking students against each other,
computing class-wide statistics for the teacher dashboard, and
grouping students by predicted performance or attendance status.

Python version: 3.11 (pure Python, no third-party dependencies)
"""

from __future__ import annotations

from typing import Dict, List, Tuple

from modules.student import Student
from modules.utils import ATTENDANCE_LIMIT, PASS_MARK


class Predictor:
    """
    Performs batch analysis over a list of Student objects: ranking,
    aggregate statistics, and grouping by performance/attendance.

    An instance is built from a snapshot list of students; call
    refresh() if the underlying student list changes and you want this
    Predictor's cached ranking to stay in sync.
    """

    def __init__(self, students: List[Student]) -> None:
        """
        Initialize the Predictor with a list of students to analyze.

        Args:
            students: The list of Student objects representing the
                current class/batch to analyze.
        """
        self.students: List[Student] = list(students)

    def refresh(self, students: List[Student]) -> None:
        """
        Replace the current student list with a new snapshot, e.g.
        after records have been added, edited, or deleted in the
        database.

        Args:
            students: The updated list of Student objects.
        """
        self.students = list(students)

    # -----------------------------------------------------------------
    # Per-student predictions (thin wrappers for convenience/batch use)
    # -----------------------------------------------------------------

    def predict_all_performance(self) -> Dict[int, str]:
        """
        Predict the performance category for every student in the
        batch.

        Returns:
            A dictionary mapping roll number -> performance label
            (e.g. "Outstanding", "Good", "Needs Improvement").
        """
        return {student.roll: student.performance() for student in self.students}

    def grade_all(self) -> Dict[int, str]:
        """
        Compute the letter grade for every student in the batch.

        Returns:
            A dictionary mapping roll number -> letter grade.
        """
        return {student.roll: student.grade() for student in self.students}

    def weak_subjects_all(self) -> Dict[int, List[str]]:
        """
        Detect weak subjects for every student in the batch.

        Returns:
            A dictionary mapping roll number -> list of weak subject
            names for that student.
        """
        return {student.roll: student.weak_subjects() for student in self.students}

    def attendance_status_all(self) -> Dict[int, str]:
        """
        Classify attendance status for every student in the batch.

        Returns:
            A dictionary mapping roll number -> "Good Attendance" or
            "Low Attendance".
        """
        return {student.roll: student.attendance_status() for student in self.students}

    def low_attendance_students(self) -> List[Student]:
        """
        Identify all students whose attendance is below
        utils.ATTENDANCE_LIMIT, for use in dashboard warnings.

        Returns:
            A list of Student objects with low attendance.
        """
        return [s for s in self.students if s.attendance < ATTENDANCE_LIMIT]

    # -----------------------------------------------------------------
    # Ranking
    # -----------------------------------------------------------------

    def rank_students(self) -> List[Tuple[int, Student]]:
        """
        Rank all students by average marks, highest first. Ties are
        broken by roll number (ascending) to keep ranking deterministic.

        Returns:
            A list of (rank, Student) tuples, sorted from rank 1
            (highest average) downward. Students tied on average marks
            receive distinct, consecutive ranks (standard competition
            ranking is not used here; ties are broken by roll number
            instead, so ranks are always 1..N with no gaps).
        """
        sorted_students = sorted(
            self.students,
            key=lambda s: (-s.average(), s.roll),
        )
        return [(index + 1, student) for index, student in enumerate(sorted_students)]

    def get_rank(self, roll: int) -> int:
        """
        Get the rank of a specific student by roll number.

        Args:
            roll: The roll number of the student to look up.

        Returns:
            The student's 1-based rank within the batch.

        Raises:
            ValueError: If no student with the given roll number exists
                in this Predictor's student list.
        """
        for rank, student in self.rank_students():
            if student.roll == roll:
                return rank
        raise ValueError(f"No student found with roll number {roll}.")

    def topper(self) -> Student:
        """
        Identify the top-ranked student (highest average marks).

        Returns:
            The Student with rank 1.

        Raises:
            ValueError: If there are no students in the batch.
        """
        if not self.students:
            raise ValueError("Cannot determine topper: no students in the batch.")
        return self.rank_students()[0][1]

    # -----------------------------------------------------------------
    # Batch / class-wide statistics
    # -----------------------------------------------------------------

    def total_students(self) -> int:
        """
        Count the number of students in the current batch.

        Returns:
            The number of Student objects being analyzed.
        """
        return len(self.students)

    def class_average(self) -> float:
        """
        Compute the average of all students' average marks, i.e. the
        overall class performance level.

        Returns:
            The class-wide average mark, or 0.0 if there are no
            students.
        """
        if not self.students:
            return 0.0
        return sum(student.average() for student in self.students) / len(self.students)

    def pass_percentage(self) -> float:
        """
        Compute the percentage of students who passed every subject
        (i.e. no subject mark below utils.PASS_MARK).

        Returns:
            The pass percentage (0.0-100.0), or 0.0 if there are no
            students.
        """
        if not self.students:
            return 0.0
        passed = sum(1 for student in self.students if self._has_passed(student))
        return (passed / len(self.students)) * 100.0

    def average_attendance(self) -> float:
        """
        Compute the average attendance percentage across the batch.

        Returns:
            The class-wide average attendance, or 0.0 if there are no
            students.
        """
        if not self.students:
            return 0.0
        return sum(student.attendance for student in self.students) / len(self.students)

    def performance_distribution(self) -> Dict[str, int]:
        """
        Count how many students fall into each performance category.

        Returns:
            A dictionary mapping performance label -> count of
            students in that category (only categories with at least
            one student are included).
        """
        distribution: Dict[str, int] = {}
        for student in self.students:
            label = student.performance()
            distribution[label] = distribution.get(label, 0) + 1
        return distribution

    def grade_distribution(self) -> Dict[str, int]:
        """
        Count how many students received each letter grade.

        Returns:
            A dictionary mapping grade label -> count of students with
            that grade (only grades with at least one student are
            included).
        """
        distribution: Dict[str, int] = {}
        for student in self.students:
            label = student.grade()
            distribution[label] = distribution.get(label, 0) + 1
        return distribution

    def subject_wise_average(self) -> Dict[str, float]:
        """
        Compute the class-wide average mark for each subject
        individually, useful for identifying which subjects the class
        as a whole is struggling with.

        Returns:
            A dictionary mapping subject name -> average mark across
            all students for that subject. Empty if there are no
            students.
        """
        if not self.students:
            return {}

        subject_totals: Dict[str, float] = {}
        for student in self.students:
            for subject, mark in student.marks.items():
                subject_totals[subject] = subject_totals.get(subject, 0.0) + mark

        student_count = len(self.students)
        return {
            subject: total / student_count
            for subject, total in subject_totals.items()
        }

    def dashboard_summary(self) -> Dict[str, object]:
        """
        Build a single consolidated summary of class statistics,
        intended for direct use by the teacher dashboard in the GUI.

        Returns:
            A dictionary with keys: "total_students", "topper_name",
            "class_average", "pass_percentage", "average_attendance",
            "low_attendance_count", "performance_distribution", and
            "grade_distribution".
        """
        topper_name = "N/A"
        if self.students:
            topper_name = self.topper().name

        return {
            "total_students": self.total_students(),
            "topper_name": topper_name,
            "class_average": round(self.class_average(), 2),
            "pass_percentage": round(self.pass_percentage(), 2),
            "average_attendance": round(self.average_attendance(), 2),
            "low_attendance_count": len(self.low_attendance_students()),
            "performance_distribution": self.performance_distribution(),
            "grade_distribution": self.grade_distribution(),
        }

    # -----------------------------------------------------------------
    # Internal helpers
    # -----------------------------------------------------------------

    @staticmethod
    def _has_passed(student: Student) -> bool:
        """
        Determine whether a student has passed overall, defined as
        scoring at least utils.PASS_MARK in every single subject.

        Args:
            student: The Student to evaluate.

        Returns:
            True if all of the student's subject marks are greater
            than or equal to PASS_MARK, False otherwise.
        """
        return all(mark >= PASS_MARK for mark in student.marks.values())