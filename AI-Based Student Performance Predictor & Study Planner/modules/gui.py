"""
modules/gui.py

Minimal Tkinter GUI scaffold for the Student Performance Predictor & Study Planner.
This placeholder module exists so the application can import StudentPerformanceApp
successfully while the full GUI implementation is added later.

Python version: 3.11
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk


class StudentPerformanceApp:
    def __init__(
        self,
        root: tk.Tk,
        data_path: str,
        reports_dir: str,
        assets_dir: str,
    ) -> None:
        self.root = root
        self.data_path = data_path
        self.reports_dir = reports_dir
        self.assets_dir = assets_dir
        self._build_ui()

    def _build_ui(self) -> None:
        self.root.title("AI Student Performance Predictor & Study Planner")
        self.main_frame = ttk.Frame(self.root, padding=16)
        self.main_frame.pack(fill="both", expand=True)

        self.title_label = ttk.Label(
            self.main_frame,
            text="Student Performance Predictor & Study Planner",
            font=("Segoe UI", 14, "bold"),
        )
        self.title_label.pack(pady=(0, 24))

        self.info_label = ttk.Label(
            self.main_frame,
            text=(
                "This is a minimal placeholder GUI.\n"
                "The full application interface can be implemented here."
            ),
            justify="center",
        )
        self.info_label.pack(pady=(0, 12))

        self.close_button = ttk.Button(
            self.main_frame,
            text="Close",
            command=self.on_close,
        )
        self.close_button.pack(pady=(12, 0))

    def on_close(self) -> None:
        self.root.quit()
