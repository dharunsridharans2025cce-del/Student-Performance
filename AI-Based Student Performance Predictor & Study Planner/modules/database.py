"""
modules/database.py

CSV-backed persistence layer for the Student Performance Predictor &
Study Planner.

This module defines a single class, StudentDatabase, that encapsulates
all read/write access to the students.csv file. No other module should
touch the CSV file directly; they should go through this class so that
file structure, validation, and duplicate-prevention logic stays in one
place.

Python version: 3.11
"""

from __future__ import annotations

import csv
import os
from typing import Dict, List, Optional, Union

from modules.utils import SUBJECTS, safe_float, safe_int

# Type alias for a single student record as stored/returned by this module.
# Keys: "roll", "name", "attendance", and one entry per subject in SUBJECTS.
StudentRecord = Dict[str, Union[str, int, float]]


class DatabaseError(Exception):
    """
    Raised for database-level problems that calling code (typically the
    GUI layer) should catch and present to the user, e.g. duplicate
    roll numbers, missing records, or unrecoverable file I/O errors.
    """


class StudentDatabase:
    """
    Encapsulates all CRUD (Create, Read, Update, Delete) operations for
    student records, persisted as rows in a CSV file.

    The CSV file's column order is always:
        roll, name, attendance, <SUBJECTS...>

    Roll numbers are treated as unique primary keys: no two records may
    share the same roll number.
    """

    # Columns stored in the CSV, in order. Built once from utils.SUBJECTS
    # so that adding/removing a subject only requires editing utils.py.
    FIELDNAMES: List[str] = ["roll", "name", "attendance", *SUBJECTS]

    def __init__(self, csv_path: str) -> None:
        """
        Initialize the database wrapper and ensure the backing CSV file
        exists with the correct header row.

        Args:
            csv_path: Full path to the students.csv file (e.g.
                "<project_root>/data/students.csv").
        """
        self.csv_path: str = csv_path
        self._ensure_csv_exists()

    # -----------------------------------------------------------------
    # Internal helpers
    # -----------------------------------------------------------------

    def _ensure_csv_exists(self) -> None:
        """
        Create the CSV file (and its parent directory, if missing) with
        a header row, but only if it does not already exist. This
        guarantees every other method can assume the file is present.

        Raises:
            DatabaseError: If the directory or file cannot be created
                due to a filesystem error (e.g. permissions).
        """
        try:
            directory = os.path.dirname(self.csv_path)
            if directory and not os.path.isdir(directory):
                os.makedirs(directory, exist_ok=True)

            if not os.path.isfile(self.csv_path):
                with open(self.csv_path, mode="w", newline="", encoding="utf-8") as file:
                    writer = csv.DictWriter(file, fieldnames=self.FIELDNAMES)
                    writer.writeheader()
        except OSError as exc:
            raise DatabaseError(
                f"Could not create the student database file at "
                f"'{self.csv_path}': {exc}"
            ) from exc

    def _read_all_rows(self) -> List[StudentRecord]:
        """
        Read every row from the CSV file and convert numeric fields
        (roll, attendance, and each subject's marks) from string to
        their proper numeric types.

        Returns:
            A list of student record dictionaries, in file order.

        Raises:
            DatabaseError: If the file cannot be read.
        """
        records: List[StudentRecord] = []
        try:
            with open(self.csv_path, mode="r", newline="", encoding="utf-8") as file:
                reader = csv.DictReader(file)
                for row in reader:
                    records.append(self._row_to_record(row))
        except OSError as exc:
            raise DatabaseError(
                f"Could not read the student database file at "
                f"'{self.csv_path}': {exc}"
            ) from exc
        return records

    def _write_all_rows(self, records: List[StudentRecord]) -> None:
        """
        Overwrite the entire CSV file with the given list of records.
        Used internally by update/delete, which operate on the full
        record set and rewrite it atomically-ish (single write call).

        Args:
            records: The complete, up-to-date list of student records
                to persist.

        Raises:
            DatabaseError: If the file cannot be written.
        """
        try:
            with open(self.csv_path, mode="w", newline="", encoding="utf-8") as file:
                writer = csv.DictWriter(file, fieldnames=self.FIELDNAMES)
                writer.writeheader()
                for record in records:
                    writer.writerow(record)
        except OSError as exc:
            raise DatabaseError(
                f"Could not write to the student database file at "
                f"'{self.csv_path}': {exc}"
            ) from exc

    @staticmethod
    def _row_to_record(row: Dict[str, str]) -> StudentRecord:
        """
        Convert a raw CSV row (all strings) into a StudentRecord with
        properly typed numeric fields.

        Args:
            row: A dictionary of column name -> string value, as
                produced by csv.DictReader.

        Returns:
            A StudentRecord with "roll" as int, "attendance" and each
            subject as float, and "name" as a stripped string.
        """
        record: StudentRecord = {
            "roll": safe_int(row.get("roll")),
            "name": (row.get("name") or "").strip(),
            "attendance": safe_float(row.get("attendance")),
        }
        for subject in SUBJECTS:
            record[subject] = safe_float(row.get(subject))
        return record

    def _find_index_by_roll(
        self, records: List[StudentRecord], roll: int
    ) -> Optional[int]:
        """
        Locate the index of the record with the given roll number.

        Args:
            records: The list of records to search.
            roll: The roll number to find.

        Returns:
            The index of the matching record, or None if not found.
        """
        for index, record in enumerate(records):
            if int(record["roll"]) == int(roll):
                return index
        return None

    # -----------------------------------------------------------------
    # CRUD: Create
    # -----------------------------------------------------------------

    def add_student(
        self,
        roll: Union[int, str],
        name: str,
        attendance: Union[int, float, str],
        marks: Dict[str, Union[int, float, str]],
    ) -> StudentRecord:
        """
        Add a new student record to the database.

        Args:
            roll: The student's roll number (must be unique).
            name: The student's full name.
            attendance: Attendance percentage (0-100).
            marks: Mapping of subject name -> marks. Any subject in
                SUBJECTS that is missing from `marks` defaults to 0.0.

        Returns:
            The newly created StudentRecord (with normalized types).

        Raises:
            DatabaseError: If a student with the same roll number
                already exists, or if the file cannot be read/written.
        """
        roll_int = safe_int(roll)
        records = self._read_all_rows()

        if self._find_index_by_roll(records, roll_int) is not None:
            raise DatabaseError(
                f"A student with roll number {roll_int} already exists."
            )

        new_record: StudentRecord = {
            "roll": roll_int,
            "name": str(name).strip(),
            "attendance": safe_float(attendance),
        }
        for subject in SUBJECTS:
            new_record[subject] = safe_float(marks.get(subject, 0.0))

        records.append(new_record)
        self._write_all_rows(records)
        return new_record

    # -----------------------------------------------------------------
    # CRUD: Read
    # -----------------------------------------------------------------

    def get_all_students(self) -> List[StudentRecord]:
        """
        Retrieve every student record in the database.

        Returns:
            A list of all StudentRecord dictionaries, in file order.

        Raises:
            DatabaseError: If the file cannot be read.
        """
        return self._read_all_rows()

    def search_student(
        self, keyword: Union[str, int]
    ) -> List[StudentRecord]:
        """
        Search for students by roll number (exact match) or by name
        (case-insensitive substring match).

        Args:
            keyword: Either a roll number (int or numeric string) or a
                partial/full name string to search for.

        Returns:
            A list of matching StudentRecord dictionaries. Empty if no
            matches are found.

        Raises:
            DatabaseError: If the file cannot be read.
        """
        records = self._read_all_rows()
        keyword_str = str(keyword).strip()

        # If the keyword looks like a valid roll number, prioritize an
        # exact roll match first.
        try:
            roll_keyword = int(keyword_str)
            exact_matches = [r for r in records if int(r["roll"]) == roll_keyword]
            if exact_matches:
                return exact_matches
        except ValueError:
            pass  # Not a numeric keyword; fall through to name search.

        keyword_lower = keyword_str.lower()
        return [
            record
            for record in records
            if keyword_lower in str(record["name"]).lower()
        ]

    def get_student_by_roll(self, roll: Union[int, str]) -> Optional[StudentRecord]:
        """
        Retrieve a single student record by exact roll number.

        Args:
            roll: The roll number to look up.

        Returns:
            The matching StudentRecord, or None if no student with that
            roll number exists.

        Raises:
            DatabaseError: If the file cannot be read.
        """
        roll_int = safe_int(roll)
        records = self._read_all_rows()
        index = self._find_index_by_roll(records, roll_int)
        return records[index] if index is not None else None

    # -----------------------------------------------------------------
    # CRUD: Update
    # -----------------------------------------------------------------

    def update_student(
        self,
        roll: Union[int, str],
        name: Optional[str] = None,
        attendance: Optional[Union[int, float, str]] = None,
        marks: Optional[Dict[str, Union[int, float, str]]] = None,
    ) -> StudentRecord:
        """
        Update an existing student's details. Only fields explicitly
        provided (non-None) are changed; all others are left as-is.

        Args:
            roll: The roll number of the student to update. The roll
                number itself is used only to locate the record and is
                not changed by this method.
            name: New name, if provided.
            attendance: New attendance percentage, if provided.
            marks: Mapping of subject name -> new marks for any subset
                of SUBJECTS. Subjects not included are left unchanged.

        Returns:
            The updated StudentRecord.

        Raises:
            DatabaseError: If no student with the given roll number
                exists, or if the file cannot be read/written.
        """
        roll_int = safe_int(roll)
        records = self._read_all_rows()
        index = self._find_index_by_roll(records, roll_int)

        if index is None:
            raise DatabaseError(f"No student found with roll number {roll_int}.")

        record = records[index]

        if name is not None:
            record["name"] = str(name).strip()
        if attendance is not None:
            record["attendance"] = safe_float(attendance)
        if marks is not None:
            for subject, value in marks.items():
                if subject in SUBJECTS:
                    record[subject] = safe_float(value)

        records[index] = record
        self._write_all_rows(records)
        return record

    # -----------------------------------------------------------------
    # CRUD: Delete
    # -----------------------------------------------------------------

    def delete_student(self, roll: Union[int, str]) -> None:
        """
        Delete a student record by roll number.

        Args:
            roll: The roll number of the student to delete.

        Raises:
            DatabaseError: If no student with the given roll number
                exists, or if the file cannot be read/written.
        """
        roll_int = safe_int(roll)
        records = self._read_all_rows()
        index = self._find_index_by_roll(records, roll_int)

        if index is None:
            raise DatabaseError(f"No student found with roll number {roll_int}.")

        del records[index]
        self._write_all_rows(records)

    # -----------------------------------------------------------------
    # Convenience
    # -----------------------------------------------------------------

    def count_students(self) -> int:
        """
        Count the total number of student records currently stored.

        Returns:
            The number of student records in the database.

        Raises:
            DatabaseError: If the file cannot be read.
        """
        return len(self._read_all_rows())

    def roll_exists(self, roll: Union[int, str]) -> bool:
        """
        Check whether a student with the given roll number exists.

        Args:
            roll: The roll number to check.

        Returns:
            True if a student with that roll number exists, else False.

        Raises:
            DatabaseError: If the file cannot be read.
        """
        return self.get_student_by_roll(roll) is not None