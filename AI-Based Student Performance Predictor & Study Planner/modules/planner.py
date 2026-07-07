"""
modules/planner.py

Generates personalized weekly study plans for students, building on
the basic day-by-day skeleton from modules/utils.generate_study_plan()
and enriching it with time allocation, subject rotation across all
subjects (not just weak ones), dedicated revision and mock-test slots,
and a motivational quote.

Python version: 3.11 (pure Python, no third-party dependencies)
"""

from __future__ import annotations

from typing import Dict, List

from modules.student import Student
from modules.utils import (
    SUBJECTS,
    generate_study_plan,
    random_motivation_quote,
)

# Ordered list of weekday names used throughout this module, matching
# the order produced by utils.generate_study_plan().
DAYS: List[str] = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
]

# Default total study minutes recommended per weekday. Kept modest on
# weekdays and slightly longer on the weekend, reflecting a realistic
# student schedule around regular classes.
DEFAULT_MINUTES_PER_DAY: Dict[str, int] = {
    "Monday": 60,
    "Tuesday": 60,
    "Wednesday": 60,
    "Thursday": 60,
    "Friday": 60,
    "Saturday": 90,
    "Sunday": 90,
}


class StudyPlanner:
    """
    Builds a rich, personalized weekly study plan for a single Student,
    combining:
        - Focused sessions on weak subjects (via utils.generate_study_plan)
        - A rotating review of all subjects across the week
        - A dedicated revision block
        - A weekly mock test
        - Per-day time allocation (in minutes)
        - A motivational quote to close out the plan
    """

    def __init__(self, student: Student) -> None:
        """
        Initialize the planner for a specific student.

        Args:
            student: The Student to generate a weekly study plan for.
        """
        self.student: Student = student

    # -----------------------------------------------------------------
    # Public API
    # -----------------------------------------------------------------

    def build_weekly_plan(self) -> Dict[str, object]:
        """
        Build the complete weekly study plan for this planner's student.

        Returns:
            A dictionary with keys:
                - "student_name": the student's name
                - "weak_subjects": list of weak subject names
                - "schedule": dict mapping each day name -> a dict with
                  "focus" (list of activity strings), "minutes" (int
                  total time allocated that day), and "type"
                  ("Focused Study", "Revision", or "Mock Test")
                - "motivation_quote": a randomly chosen motivational
                  quote string
        """
        weak_subjects = self.student.weak_subjects()
        base_plan = generate_study_plan(weak_subjects)  # Mon-Sat focus + Sun revision

        schedule: Dict[str, Dict[str, object]] = {}

        for day in DAYS:
            if day == "Sunday":
                schedule[day] = self._build_sunday_entry(base_plan.get(day, []))
            else:
                schedule[day] = self._build_weekday_entry(
                    day=day,
                    weak_subjects=weak_subjects,
                    fallback_focus=base_plan.get(day, []),
                )

        return {
            "student_name": self.student.name,
            "weak_subjects": weak_subjects,
            "schedule": schedule,
            "motivation_quote": random_motivation_quote(),
        }

    def format_plan_text(self) -> str:
        """
        Render the weekly plan as a human-readable, multi-line string,
        suitable for display in a GUI text widget or inclusion in a
        PDF report card.

        Returns:
            A formatted string describing the full weekly study plan.
        """
        plan = self.build_weekly_plan()
        lines: List[str] = [
            f"Weekly Study Plan for {plan['student_name']}",
            "=" * 40,
        ]

        weak_subjects = plan["weak_subjects"]
        if weak_subjects:
            lines.append(f"Weak Subjects: {', '.join(weak_subjects)}")
        else:
            lines.append("Weak Subjects: None - great job! Plan focuses on revision.")
        lines.append("")

        schedule: Dict[str, Dict[str, object]] = plan["schedule"]
        for day in DAYS:
            entry = schedule[day]
            lines.append(f"{day} ({entry['type']}, {entry['minutes']} min):")
            for activity in entry["focus"]:
                lines.append(f"    - {activity}")
            lines.append("")

        lines.append(f"Motivation: \"{plan['motivation_quote']}\"")
        return "\n".join(lines)

    # -----------------------------------------------------------------
    # Internal helpers
    # -----------------------------------------------------------------

    def _build_weekday_entry(
        self,
        day: str,
        weak_subjects: List[str],
        fallback_focus: List[str],
    ) -> Dict[str, object]:
        """
        Build the schedule entry for a Monday-Saturday weekday,
        combining a focused weak-subject session (if any) with a
        rotating review of a different subject from the full subject
        list, so every subject gets touched across the week.

        Args:
            day: The weekday name (e.g. "Monday").
            weak_subjects: The student's weak subjects.
            fallback_focus: The activity list produced for this day by
                utils.generate_study_plan(), used as the weak-subject
                focus activities.

        Returns:
            A dictionary with "focus" (list of str), "minutes" (int),
            and "type" (str) describing this day's plan.
        """
        day_index = DAYS.index(day)
        minutes = DEFAULT_MINUTES_PER_DAY[day]

        focus: List[str] = list(fallback_focus)

        # Rotate through the FULL subject list (not just weak ones) so
        # that strong subjects still get periodic light review and
        # aren't neglected all week.
        rotating_subject = SUBJECTS[day_index % len(SUBJECTS)]
        if rotating_subject not in weak_subjects:
            focus.append(
                f"Quick review / practice: {rotating_subject} (15-20 min)"
            )

        if not focus:
            # No weak subjects and the rotating subject already covered
            # above (edge case where lists overlap) - ensure the day
            # is never empty.
            focus.append(f"General review: {rotating_subject} (20 min)")

        return {
            "focus": focus,
            "minutes": minutes,
            "type": "Focused Study",
        }

    def _build_sunday_entry(self, fallback_focus: List[str]) -> Dict[str, object]:
        """
        Build the schedule entry for Sunday, combining full-week
        revision with a mock test covering weak subjects (or all
        subjects, if the student has none).

        Args:
            fallback_focus: The Sunday activity list produced by
                utils.generate_study_plan(), typically containing a
                revision line and a self-assessment line.

        Returns:
            A dictionary with "focus" (list of str), "minutes" (int),
            and "type" (str) describing Sunday's plan.
        """
        focus: List[str] = list(fallback_focus)

        # Always ensure an explicit mock test activity is present, even
        # if utils.generate_study_plan()'s wording changes in future.
        mock_test_subjects = self.student.weak_subjects() or SUBJECTS
        mock_test_line = (
            "Mock test covering: " + ", ".join(mock_test_subjects)
        )
        if not any("mock test" in item.lower() for item in focus):
            focus.append(mock_test_line)

        return {
            "focus": focus,
            "minutes": DEFAULT_MINUTES_PER_DAY["Sunday"],
            "type": "Revision & Mock Test",
        }