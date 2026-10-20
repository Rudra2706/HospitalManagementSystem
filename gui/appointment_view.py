
"""Database-backed Appointment Management View."""

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime

from modules import appointment as appointment_backend
from modules import patient as patient_backend
from modules import doctor as doctor_backend


COLORS = {
    "background": "#F4F7FB",
    "surface": "#FFFFFF",
    "text": "#1F2937",
    "muted": "#64748B",
}

APPOINTMENT_STATUSES = ("Scheduled", "Completed", "Cancelled")


class AppointmentView(ttk.Frame):
    """Appointment management connected to the MySQL backend."""

    FIELDS = (
        ("appointment_id", "Appointment ID"),
        ("patient_name", "Patient Name"),
        ("doctor_name", "Doctor Name"),
        ("date", "Date"),
        ("time", "Time"),
        ("status", "Status"),
    )

    COLUMNS = tuple(key for key, _label in FIELDS)

    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)

        self.search_var = tk.StringVar()
        self.status_var = tk.StringVar(value="Ready")
        self._sort_state = {}
        self._row_records = {}
        self.appointments = []

        self._configure_styles()
        self._build_interface()
        self.refresh_table()

    def _configure_styles(self):
        style = ttk.Style(self)

        style.configure(
            "AppointmentView.TFrame",
            background=COLORS["background"],
        )
        style.configure(
            "AppointmentView.TLabel",
            background=COLORS["background"],
            foreground=COLORS["text"],
            font=("Segoe UI", 10),
        )
        style.configure(
            "AppointmentTitle.TLabel",
            background=COLORS["background"],
            foreground=COLORS["text"],
            font=("Segoe UI", 21, "bold"),
        )
        style.configure(
            "AppointmentSubtitle.TLabel",
            background=COLORS["background"],
            foreground=COLORS["muted"],
            font=("Segoe UI", 10),
        )
        style.configure(
            "AppointmentView.Treeview",
            background=COLORS["surface"],
            fieldbackground=COLORS["surface"],
            foreground=COLORS["text"],
            rowheight=32,
            font=("Segoe UI", 10),
        )
        style.configure(
            "AppointmentView.Treeview.Heading",
            font=("Segoe UI", 10, "bold"),
            padding=(8, 10),
        )

    def _build_interface(self):
        self.configure(style="AppointmentView.TFrame")
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        heading = ttk.Frame(self, style="AppointmentView.TFrame")
        heading.grid(
            row=0, column=0, sticky="ew",
            padx=24, pady=(22, 8),
        )

        ttk.Label(
            heading,
            text="Appointment Management",
            style="AppointmentTitle.TLabel",
        ).grid(row=0, column=0, sticky="w")

        ttk.Label(
            heading,
            text="Schedule visits and manage appointment status.",
            style="AppointmentSubtitle.TLabel",
        ).grid(row=1, column=0, sticky="w", pady=(4, 0))

        toolbar = ttk.Frame(self, style="AppointmentView.TFrame")
        toolbar.grid(
            row=1, column=0, sticky="ew",
            padx=24, pady=12,
        )
        toolbar.columnconfigure(0, weight=1)

        search_frame = ttk.Frame(
            toolbar, style="AppointmentView.TFrame"
        )
        search_frame.grid(row=0, column=0, sticky="ew")
        search_frame.columnconfigure(1, weight=1)

        ttk.Label(
            search_frame,
            text="Search:",
            style="AppointmentView.TLabel",
        ).grid(row=0, column=0, padx=(0, 8))

        self.search_entry = ttk.Entry(
            search_frame, textvariable=self.search_var
        )
        self.search_entry.grid(row=0, column=1, sticky="ew")
        self.search_entry.bind(
            "<Return>", lambda _event: self.search_appointments()
        )

        ttk.Button(
            search_frame,
            text="Search",
            command=self.search_appointments,
        ).grid(row=0, column=2, padx=(8, 4))

        ttk.Button(
            search_frame,
            text="Clear",
            command=self.clear_search,
        ).grid(row=0, column=3, padx=4)

        actions = ttk.Frame(toolbar, style="AppointmentView.TFrame")
        actions.grid(row=1, column=0, sticky="w", pady=(12, 0))

        ttk.Button(
            actions,
            text="+ Add Appointment",
            command=self.add_appointment,
        ).grid(row=0, column=0, padx=(0, 8))

        ttk.Button(
            actions,
            text="Update Status",
            command=self.update_status,
        ).grid(row=0, column=1, padx=8)

        ttk.Button(
            actions,
            text="Refresh",
            command=self.refresh_table,
        ).grid(row=0, column=2, padx=8)

        table_frame = ttk.Frame(self, style="AppointmentView.TFrame")
        table_frame.grid(
            row=2, column=0, sticky="nsew",
            padx=24, pady=(4, 8),
        )
        table_frame.columnconfigure(0, weight=1)
        table_frame.rowconfigure(0, weight=1)

        self.tree = ttk.Treeview(
            table_frame,
            columns=self.COLUMNS,
            show="headings",
            selectmode="browse",
            style="AppointmentView.Treeview",
        )

        headings = {
            "appointment_id": "Appointment ID",
            "patient_name": "Patient Name",
            "doctor_name": "Doctor Name",
            "date": "Date",
            "time": "Time",
            "status": "Status",
        }

        widths = {
            "appointment_id": 115,
            "patient_name": 175,
            "doctor_name": 175,
            "date": 115,
            "time": 85,
            "status": 115,
        }

        for column in self.COLUMNS:
            self.tree.heading(
                column,
                text=headings[column],
                command=lambda col=column: self.sort_by_column(col),
            )
            self.tree.column(
                column,
                width=widths[column],
                minwidth=75,
                anchor="w",
            )

        self.tree.grid(row=0, column=0, sticky="nsew")

        vertical_scrollbar = ttk.Scrollbar(
            table_frame,
            orient="vertical",
            command=self.tree.yview,
        )
        vertical_scrollbar.grid(row=0, column=1, sticky="ns")

        horizontal_scrollbar = ttk.Scrollbar(
            table_frame,
            orient="horizontal",
            command=self.tree.xview,
        )
        horizontal_scrollbar.grid(row=1, column=0, sticky="ew")

        self.tree.configure(
            yscrollcommand=vertical_scrollbar.set,
            xscrollcommand=horizontal_scrollbar.set,
        )

        status_bar = ttk.Frame(self, style="AppointmentView.TFrame")
        status_bar.grid(
            row=3, column=0, sticky="ew",
            padx=24, pady=(0, 14),
        )
        status_bar.columnconfigure(0, weight=1)

        self.count_label = ttk.Label(
            status_bar,
            text="Showing: 0",
            style="AppointmentView.TLabel",
        )
        self.count_label.grid(row=0, column=0, sticky="w")

        ttk.Label(
            status_bar,
            textvariable=self.status_var,
            style="AppointmentView.TLabel",
        ).grid(row=0, column=1, sticky="e")

    @staticmethod
    def _format_date(value):
        if hasattr(value, "strftime"):
            return value.strftime("%Y-%m-%d")
        return str(value)

    @staticmethod
    def _format_time(value):
        if hasattr(value, "strftime"):
            return value.strftime("%H:%M")
        return str(value)[:5]

    @staticmethod
    def _format_error(error):
        return str(error) or error.__class__.__name__

    def refresh_table(self):
        """Reload appointment records from MySQL."""
        try:
            records = appointment_backend.get_all_appointments()
        except Exception as error:
            messagebox.showerror(
                "Database Error",
                "Could not load appointments.\n\n"
                + self._format_error(error),
                parent=self.winfo_toplevel(),
            )
            self.status_var.set("Failed to load appointments.")
            return

        self.appointments = []

        for record in records:
            item = dict(record)
            item["date"] = self._format_date(
                item["appointment_date"]
            )
            item["time"] = self._format_time(
                item["appointment_time"]
            )
            self.appointments.append(item)

        self._render_table()
        self.status_var.set("Appointment list refreshed.")

    def _render_table(self):
        for row in self.tree.get_children():
            self.tree.delete(row)

        self._row_records.clear()
        query = self.search_var.get().strip().casefold()
        visible_count = 0

        for appointment in self.appointments:
            searchable_values = (
                appointment.get("appointment_id", ""),
                appointment.get("patient_name", ""),
                appointment.get("doctor_name", ""),
                appointment.get("date", ""),
                appointment.get("time", ""),
                appointment.get("status", ""),
            )

            if query and not any(
                query in str(value).casefold()
                for value in searchable_values
            ):
                continue

            values = (
                appointment["appointment_id"],
                appointment["patient_name"],
                appointment["doctor_name"],
                appointment["date"],
                appointment["time"],
                appointment["status"],
            )

            row_id = f"appointment_row_{visible_count}"
            self.tree.insert("", "end", iid=row_id, values=values)
            self._row_records[row_id] = appointment
            visible_count += 1

        self.count_label.configure(
            text=f"Showing: {visible_count} of {len(self.appointments)}"
        )

    def search_appointments(self):
        self._render_table()
        self.status_var.set("Search results updated.")

    def clear_search(self):
        self.search_var.set("")
        self._render_table()
        self.search_entry.focus_set()

    def _selected_appointment(self):
        selected = self.tree.selection()

        if not selected:
            messagebox.showwarning(
                "No Selection",
                "Select an appointment from the table first.",
                parent=self.winfo_toplevel(),
            )
            return None

        return self._row_records.get(selected[0])

    def _open_add_form(self):
        """Return validated appointment input, or None."""
        try:
            patients = patient_backend.get_all_patients()
            doctors = [
                item for item in doctor_backend.get_all_doctors()
                if item.get("available") in (True, 1)
            ]
        except Exception as error:
            messagebox.showerror(
                "Database Error",
                "Could not load patients or doctors.\n\n"
                + self._format_error(error),
                parent=self.winfo_toplevel(),
            )
            return None

        if not patients:
            messagebox.showwarning(
                "No Patients",
                "Add a patient before scheduling an appointment.",
                parent=self.winfo_toplevel(),
            )
            return None

        if not doctors:
            messagebox.showwarning(
                "No Available Doctors",
                "Add or mark a doctor as available before scheduling.",
                parent=self.winfo_toplevel(),
            )
            return None

        dialog = tk.Toplevel(self)
        dialog.title("Add Appointment")
        dialog.transient(self.winfo_toplevel())
        dialog.resizable(False, False)
        dialog.configure(background=COLORS["background"])

        patient_options = {
            f"{p['patient_id']} — {p['full_name']}": p["patient_id"]
            for p in patients
        }
        doctor_options = {
            f"{d['doctor_id']} — {d['full_name']} "
            f"({d['specialization']})": d["doctor_id"]
            for d in doctors
        }

        patient_var = tk.StringVar(value=next(iter(patient_options)))
        doctor_var = tk.StringVar(value=next(iter(doctor_options)))
        date_var = tk.StringVar()
        time_var = tk.StringVar()
        reason_var = tk.StringVar()

        ttk.Label(
            dialog,
            text="Add Appointment",
            font=("Segoe UI", 15, "bold"),
        ).grid(
            row=0, column=0, columnspan=2, sticky="w",
            padx=18, pady=(18, 12),
        )

        fields = [
            ("Patient", patient_var, tuple(patient_options)),
            ("Doctor", doctor_var, tuple(doctor_options)),
            ("Date (YYYY-MM-DD)", date_var, None),
            ("Time (HH:MM, 24-hour)", time_var, None),
            ("Reason (optional)", reason_var, None),
        ]

        for row, (label_text, variable, options) in enumerate(
            fields, start=1
        ):
            ttk.Label(dialog, text=label_text).grid(
                row=row, column=0, sticky="w",
                padx=(18, 12), pady=7,
            )

            if options is not None:
                widget = ttk.Combobox(
                    dialog,
                    textvariable=variable,
                    values=options,
                    state="readonly",
                    width=38,
                )
            else:
                widget = ttk.Entry(
                    dialog, textvariable=variable, width=41
                )

            widget.grid(
                row=row, column=1, sticky="ew",
                padx=(0, 18), pady=7,
            )

        dialog.columnconfigure(1, weight=1)
        result = {"value": None}

        def submit():
            selected_patient = patient_var.get()
            selected_doctor = doctor_var.get()
            date_text = date_var.get().strip()
            time_text = time_var.get().strip()
            reason = reason_var.get().strip() or None

            if selected_patient not in patient_options:
                messagebox.showerror(
                    "Invalid Patient",
                    "Select a patient from the list.",
                    parent=dialog,
                )
                return

            if selected_doctor not in doctor_options:
                messagebox.showerror(
                    "Invalid Doctor",
                    "Select a doctor from the list.",
                    parent=dialog,
                )
                return

            try:
                parsed_date = datetime.strptime(
                    date_text, "%Y-%m-%d"
                ).date()
                if parsed_date.isoformat() != date_text:
                    raise ValueError
            except ValueError:
                messagebox.showerror(
                    "Invalid Date",
                    "Enter a valid date in YYYY-MM-DD format.",
                    parent=dialog,
                )
                return

            try:
                parsed_time = datetime.strptime(
                    time_text, "%H:%M"
                ).time()
                if parsed_time.strftime("%H:%M") != time_text:
                    raise ValueError
            except ValueError:
                messagebox.showerror(
                    "Invalid Time",
                    "Enter a valid time in 24-hour HH:MM format.",
                    parent=dialog,
                )
                return

            if reason and len(reason) > 500:
                messagebox.showerror(
                    "Reason Too Long",
                    "The reason cannot exceed 500 characters.",
                    parent=dialog,
                )
                return

            result["value"] = {
                "patient_id": patient_options[selected_patient],
                "doctor_id": doctor_options[selected_doctor],
                "appointment_date": parsed_date,
                "appointment_time": parsed_time,
                "reason": reason,
            }
            dialog.destroy()

        buttons = ttk.Frame(dialog)
        buttons.grid(
            row=len(fields) + 1,
            column=0, columnspan=2, sticky="e",
            padx=18, pady=18,
        )

        ttk.Button(
            buttons, text="Cancel", command=dialog.destroy
        ).grid(row=0, column=0, padx=(0, 8))

        ttk.Button(
            buttons, text="Save", command=submit
        ).grid(row=0, column=1)

        dialog.bind("<Escape>", lambda _event: dialog.destroy())
        dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)
        dialog.grab_set()

        first_widget = dialog.grid_slaves(row=1, column=1)
        if first_widget:
            first_widget[0].focus_set()

        self.wait_window(dialog)
        return result["value"]

    def add_appointment(self):
        data = self._open_add_form()
        if data is None:
            return

        try:
            appointment_id = appointment_backend.add_appointment(
                patient_id=data["patient_id"],
                doctor_id=data["doctor_id"],
                appointment_date=data["appointment_date"],
                appointment_time=data["appointment_time"],
                reason=data["reason"],
            )
        except (ValueError, TypeError) as error:
            messagebox.showerror(
                "Cannot Schedule Appointment",
                self._format_error(error),
                parent=self.winfo_toplevel(),
            )
            return
        except Exception as error:
            messagebox.showerror(
                "Database Error",
                "The appointment could not be saved.\n\n"
                + self._format_error(error),
                parent=self.winfo_toplevel(),
            )
            return

        self.search_var.set("")
        self.refresh_table()
        self.status_var.set(f"Created appointment {appointment_id}.")

        messagebox.showinfo(
            "Appointment Created",
            f"Appointment #{appointment_id} was saved successfully.",
            parent=self.winfo_toplevel(),
        )

    def update_status(self):
        appointment = self._selected_appointment()
        if appointment is None:
            return

        if appointment["status"] != "Scheduled":
            messagebox.showinfo(
                "Status Cannot Be Changed",
                "Only Scheduled appointments can be changed to "
                "Completed or Cancelled.",
                parent=self.winfo_toplevel(),
            )
            return

        dialog = tk.Toplevel(self)
        dialog.title("Update Appointment Status")
        dialog.transient(self.winfo_toplevel())
        dialog.resizable(False, False)

        ttk.Label(
            dialog,
            text=f"Appointment #{appointment['appointment_id']}",
            font=("Segoe UI", 12, "bold"),
        ).grid(row=0, column=0, columnspan=2, padx=18, pady=(18, 8))

        ttk.Label(
            dialog,
            text="Select the new status:",
        ).grid(row=1, column=0, padx=18, pady=8, sticky="w")

        status_var = tk.StringVar(value="Completed")
        status_box = ttk.Combobox(
            dialog,
            textvariable=status_var,
            values=("Completed", "Cancelled"),
            state="readonly",
            width=18,
        )
        status_box.grid(row=1, column=1, padx=(0, 18), pady=8)

        def save_status():
            new_status = status_var.get()
            if new_status not in ("Completed", "Cancelled"):
                return

            confirmed = messagebox.askyesno(
                "Confirm Status Change",
                f"Change appointment #{appointment['appointment_id']} "
                f"to {new_status}?",
                parent=dialog,
            )
            if not confirmed:
                return

            try:
                updated = appointment_backend.update_appointment_status(
                    int(appointment["appointment_id"]),
                    new_status,
                )
            except Exception as error:
                messagebox.showerror(
                    "Update Failed",
                    self._format_error(error),
                    parent=dialog,
                )
                return

            if not updated:
                messagebox.showwarning(
                    "Not Updated",
                    "The appointment may already have been changed.",
                    parent=dialog,
                )
                dialog.destroy()
                self.refresh_table()
                return

            dialog.destroy()
            self.refresh_table()
            self.status_var.set(
                f"Appointment marked {new_status.lower()}."
            )

        buttons = ttk.Frame(dialog)
        buttons.grid(
            row=2, column=0, columnspan=2,
            sticky="e", padx=18, pady=18,
        )

        ttk.Button(
            buttons, text="Cancel", command=dialog.destroy
        ).grid(row=0, column=0, padx=(0, 8))

        ttk.Button(
            buttons, text="Save", command=save_status
        ).grid(row=0, column=1)

        dialog.bind("<Escape>", lambda _event: dialog.destroy())
        dialog.grab_set()
        self.wait_window(dialog)

    def sort_by_column(self, column):
        rows = [
            (self.tree.set(item, column), item)
            for item in self.tree.get_children("")
        ]

        reverse = self._sort_state.get(column, False)

        def sort_key(pair):
            value = pair[0]

            if column == "appointment_id":
                try:
                    return (0, int(value))
                except (TypeError, ValueError):
                    return (1, str(value).casefold())

            if column == "date":
                try:
                    return (0, datetime.strptime(value, "%Y-%m-%d"))
                except ValueError:
                    return (1, value.casefold())

            if column == "time":
                try:
                    return (0, datetime.strptime(value, "%H:%M"))
                except ValueError:
                    return (1, value.casefold())

            return (0, str(value).casefold())

        rows.sort(key=sort_key, reverse=reverse)

        for index, (_value, item) in enumerate(rows):
            self.tree.move(item, "", index)

        self._sort_state[column] = not reverse


def main():
    """Run this view in a standalone test window."""
    root = tk.Tk()
    root.title("Hospital Management System - Appointment Management")
    root.geometry("1150x650")
    root.minsize(850, 500)
    root.configure(background=COLORS["background"])

    view = AppointmentView(root)
    view.pack(fill="both", expand=True)
    root.mainloop()


if __name__ == "__main__":
    main()
