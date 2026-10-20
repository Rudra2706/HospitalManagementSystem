import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

from reports.report_generator import (
    export_to_csv,
    get_patient_report,
    get_doctor_report,
    get_appointment_report,
    get_billing_report,
    get_payment_summary,
)


REPORTS = {
    "Patients": (
        get_patient_report,
        [
            "patient_id", "full_name", "age", "gender", "phone",
            "address", "blood_group", "created_at", "appointment_count",
        ],
    ),
    "Doctors": (
        get_doctor_report,
        [
            "doctor_id", "full_name", "specialization", "phone",
            "email", "consultation_fee", "available",
            "appointment_count",
        ],
    ),
    "Appointments": (
        get_appointment_report,
        [
            "appointment_id", "appointment_date", "appointment_time",
            "status", "reason", "patient_id", "patient_name",
            "doctor_id", "doctor_name", "specialization",
        ],
    ),
    "Billing": (
        get_billing_report,
        [
            "bill_id", "appointment_id", "patient_id", "patient_name",
            "doctor_id", "doctor_name", "appointment_date",
            "consultation_fee", "medication_charges", "other_charges",
            "total_amount", "payment_status", "payment_method",
            "bill_date",
        ],
    ),
    "Payment Summary": (
        get_payment_summary,
        ["payment_status", "bill_count", "total_amount"],
    ),
}


def format_value(value):
    """Convert database values into readable table values."""
    if isinstance(value, datetime):
        return value.strftime("%d-%b-%Y %H:%M")
    if isinstance(value, date):
        return value.strftime("%d-%b-%Y")
    if isinstance(value, timedelta):
        seconds = int(value.total_seconds())
        return f"{seconds // 3600:02d}:{(seconds % 3600) // 60:02d}"
    if isinstance(value, Decimal):
        return f"{value:.2f}"
    if isinstance(value, bool):
        return "Yes" if value else "No"
    return "" if value is None else str(value)


class ReportsView(tk.Frame):
    """Report viewer and CSV export screen."""

    def __init__(self, parent):
        super().__init__(parent, bg="#F3F6FB")

        self.current_rows = []
        self.current_fields = []
        self.current_report = None

        self._build_ui()
        self.load_report()

    def _build_ui(self):
        header = tk.Frame(self, bg="#F3F6FB")
        header.pack(fill="x", pady=(0, 14))

        tk.Label(
            header,
            text="Reports & Data Export",
            font=("Segoe UI", 18, "bold"),
            bg="#F3F6FB",
            fg="#1E293B",
        ).pack(anchor="w")

        tk.Label(
            header,
            text="View hospital records and export reports to CSV.",
            font=("Segoe UI", 10),
            bg="#F3F6FB",
            fg="#64748B",
        ).pack(anchor="w", pady=(4, 0))

        controls = ttk.LabelFrame(self, text="Report Options", padding=12)
        controls.pack(fill="x", pady=(0, 12))

        tk.Label(controls, text="Report:", bg="#F3F6FB").grid(
            row=0, column=0, sticky="w", padx=(0, 6)
        )

        self.report_var = tk.StringVar(value="Patients")
        self.report_combo = ttk.Combobox(
            controls,
            textvariable=self.report_var,
            values=list(REPORTS.keys()),
            state="readonly",
            width=20,
        )
        self.report_combo.grid(row=0, column=1, padx=(0, 12))
        self.report_combo.bind(
            "<<ComboboxSelected>>",
            lambda event: self._update_date_controls(),
        )

        tk.Label(controls, text="Start date:", bg="#F3F6FB").grid(
            row=0, column=2, padx=(0, 5)
        )
        self.start_var = tk.StringVar()
        self.start_entry = ttk.Entry(
            controls, textvariable=self.start_var, width=13
        )
        self.start_entry.grid(row=0, column=3, padx=(0, 10))

        tk.Label(controls, text="End date:", bg="#F3F6FB").grid(
            row=0, column=4, padx=(0, 5)
        )
        self.end_var = tk.StringVar()
        self.end_entry = ttk.Entry(
            controls, textvariable=self.end_var, width=13
        )
        self.end_entry.grid(row=0, column=5, padx=(0, 10))

        ttk.Button(
            controls,
            text="Generate Report",
            command=self.load_report,
        ).grid(row=0, column=6, padx=(0, 6))

        ttk.Button(
            controls,
            text="Export CSV",
            command=self.export_report,
        ).grid(row=0, column=7)

        tk.Label(
            controls,
            text="Dates use YYYY-MM-DD. Leave both blank for all dates.",
            bg="#F3F6FB",
            fg="#64748B",
            font=("Segoe UI", 9),
        ).grid(row=1, column=0, columnspan=8, sticky="w", pady=(10, 0))

        self.status_label = tk.Label(
            self,
            text="",
            bg="#F3F6FB",
            fg="#3156A6",
            anchor="w",
        )
        self.status_label.pack(fill="x", pady=(0, 8))

        table_frame = tk.Frame(self, bg="#FFFFFF")
        table_frame.pack(fill="both", expand=True)

        table_frame.grid_rowconfigure(0, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)

        self.table = ttk.Treeview(
            table_frame,
            show="headings",
            selectmode="browse",
        )

        vertical = ttk.Scrollbar(
            table_frame,
            orient="vertical",
            command=self.table.yview,
        )
        horizontal = ttk.Scrollbar(
            table_frame,
            orient="horizontal",
            command=self.table.xview,
        )

        self.table.configure(
            yscrollcommand=vertical.set,
            xscrollcommand=horizontal.set,
        )

        self.table.grid(row=0, column=0, sticky="nsew")
        vertical.grid(row=0, column=1, sticky="ns")
        horizontal.grid(row=1, column=0, sticky="ew")

    def _update_date_controls(self):
        """Enable date filters only for date-filterable reports."""
        enabled = self.report_var.get() in {"Appointments", "Billing"}
        state = "normal" if enabled else "disabled"

        self.start_entry.configure(state=state)
        self.end_entry.configure(state=state)

        self.load_report()

    def _get_date_filters(self):
        """Parse optional ISO-format dates."""
        report_name = self.report_var.get()

        if report_name not in {"Appointments", "Billing"}:
            return None, None

        start_text = self.start_var.get().strip()
        end_text = self.end_var.get().strip()

        try:
            start_date = date.fromisoformat(start_text) if start_text else None
            end_date = date.fromisoformat(end_text) if end_text else None
        except ValueError as exc:
            raise ValueError(
                "Enter dates in YYYY-MM-DD format."
            ) from exc

        if start_date and end_date and start_date > end_date:
            raise ValueError("Start date cannot be after end date.")

        return start_date, end_date

    def load_report(self):
        """Fetch and display the selected report."""
        report_name = self.report_var.get()

        try:
            start_date, end_date = self._get_date_filters()
            report_function, fields = REPORTS[report_name]

            if report_name in {"Appointments", "Billing"}:
                rows = report_function(
                    start_date=start_date,
                    end_date=end_date,
                )
            else:
                rows = report_function()

            self.current_report = report_name
            self.current_rows = rows
            self.current_fields = fields

            self.table.delete(*self.table.get_children())
            self.table["columns"] = fields

            for field in fields:
                self.table.heading(field, text=field.replace("_", " ").title())
                self.table.column(
                    field,
                    width=145,
                    minwidth=90,
                    anchor="w",
                    stretch=False,
                )

            for row in rows:
                self.table.insert(
                    "",
                    "end",
                    values=[format_value(row.get(field)) for field in fields],
                )

            self.status_label.configure(
                text=f"{report_name}: {len(rows)} record(s) found."
            )

        except (ValueError, TypeError) as exc:
            messagebox.showerror("Invalid Report Options", str(exc))
        except Exception as exc:
            messagebox.showerror(
                "Report Error",
                f"Could not generate the report.\n\n{exc}",
            )

    def export_report(self):
        """Export the currently loaded report to a chosen CSV file."""
        if self.current_report is None:
            messagebox.showwarning(
                "No Report",
                "Generate a report before exporting.",
            )
            return

        filename = filedialog.asksaveasfilename(
            title="Export Report to CSV",
            defaultextension=".csv",
            initialfile=f"{self.current_report.lower().replace(' ', '_')}_report.csv",
            filetypes=[("CSV files", "*.csv")],
        )

        if not filename:
            return

        try:
            output_path = Path(filename)

            saved_path = export_to_csv(
                self.current_rows,
                self.current_fields,
                output_path.name,
                output_dir=output_path.parent,
            )

            messagebox.showinfo(
                "Export Successful",
                f"Report saved to:\n{saved_path}",
            )

        except Exception as exc:
            messagebox.showerror(
                "Export Error",
                f"Could not export the report.\n\n{exc}",
            )