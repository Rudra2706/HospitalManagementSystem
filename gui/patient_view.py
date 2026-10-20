
"""Database-backed Patient Management View."""

import tkinter as tk
from tkinter import ttk, messagebox

from modules import patient as patient_backend


COLORS = {
    "background": "#F4F7FB",
    "surface": "#FFFFFF",
    "primary": "#2457A7",
    "primary_hover": "#1B4382",
    "text": "#1F2937",
    "muted": "#64748B",
    "border": "#DCE3ED",
    "danger": "#B42318",
    "success": "#18794E",
}


class PatientView(ttk.Frame):
    """Patient management screen connected to MySQL."""

    def __init__(self, parent, patients=None, **kwargs):
        super().__init__(parent, **kwargs)
        self.configure(style="PatientView.TFrame")

        # Patient records are always loaded from the database.
        self.patients = []
        self.search_var = tk.StringVar()
        self.status_var = tk.StringVar(value="Ready")
        self._sort_state = {}

        self._configure_styles()
        self._build_interface()
        self.refresh_table()

    def _configure_styles(self):
        style = ttk.Style(self)
        style.configure(
            "PatientView.TFrame", background=COLORS["background"]
        )
        style.configure(
            "PatientView.TLabel",
            background=COLORS["background"],
            foreground=COLORS["text"],
            font=("Segoe UI", 10),
        )
        style.configure(
            "PatientTitle.TLabel",
            background=COLORS["background"],
            foreground=COLORS["text"],
            font=("Segoe UI", 21, "bold"),
        )
        style.configure(
            "PatientSubtitle.TLabel",
            background=COLORS["background"],
            foreground=COLORS["muted"],
            font=("Segoe UI", 10),
        )
        style.configure(
            "PatientView.Treeview",
            background=COLORS["surface"],
            fieldbackground=COLORS["surface"],
            foreground=COLORS["text"],
            rowheight=32,
            font=("Segoe UI", 10),
        )
        style.configure(
            "PatientView.Treeview.Heading",
            font=("Segoe UI", 10, "bold"),
            padding=(8, 10),
        )

    def _build_interface(self):
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        heading = ttk.Frame(self, style="PatientView.TFrame")
        heading.grid(row=0, column=0, sticky="ew", padx=24, pady=(22, 8))
        heading.columnconfigure(0, weight=1)

        ttk.Label(
            heading,
            text="Patient Management",
            style="PatientTitle.TLabel",
        ).grid(row=0, column=0, sticky="w")

        ttk.Label(
            heading,
            text="View, search, add, edit, and remove patient records.",
            style="PatientSubtitle.TLabel",
        ).grid(row=1, column=0, sticky="w", pady=(4, 0))

        toolbar = ttk.Frame(self, style="PatientView.TFrame")
        toolbar.grid(row=1, column=0, sticky="ew", padx=24, pady=12)
        toolbar.columnconfigure(0, weight=1)

        search_box = ttk.Frame(toolbar, style="PatientView.TFrame")
        search_box.grid(row=0, column=0, sticky="ew")
        search_box.columnconfigure(1, weight=1)

        ttk.Label(
            search_box, text="Search:", style="PatientView.TLabel"
        ).grid(row=0, column=0, padx=(0, 8))

        self.search_entry = ttk.Entry(
            search_box, textvariable=self.search_var, width=30
        )
        self.search_entry.grid(row=0, column=1, sticky="ew")
        self.search_entry.bind(
            "<Return>", lambda _event: self.search_patients()
        )

        ttk.Button(
            search_box, text="Search", command=self.search_patients
        ).grid(row=0, column=2, padx=(8, 4))

        ttk.Button(
            search_box, text="Clear", command=self.clear_search
        ).grid(row=0, column=3, padx=4)

        actions = ttk.Frame(toolbar, style="PatientView.TFrame")
        actions.grid(row=1, column=0, sticky="w", pady=(12, 0))

        for column, label, command in (
            (0, "+ Add Patient", self.add_patient),
            (1, "Edit Selected", self.edit_patient),
            (2, "Delete Selected", self.delete_patient),
            (3, "Refresh", self.refresh_table),
        ):
            ttk.Button(
                actions, text=label, command=command
            ).grid(row=0, column=column, padx=8)

        table_frame = ttk.Frame(self, style="PatientView.TFrame")
        table_frame.grid(
            row=2, column=0, sticky="nsew",
            padx=24, pady=(4, 8)
        )
        table_frame.columnconfigure(0, weight=1)
        table_frame.rowconfigure(0, weight=1)

        self.columns = (
            "patient_id", "name", "age", "gender",
            "phone", "address", "blood_group"
        )

        self.tree = ttk.Treeview(
            table_frame,
            columns=self.columns,
            show="headings",
            selectmode="browse",
            style="PatientView.Treeview",
        )

        headings = {
            "patient_id": "Patient ID",
            "name": "Full Name",
            "age": "Age",
            "gender": "Gender",
            "phone": "Phone",
            "address": "Address",
            "blood_group": "Blood Group",
        }
        widths = {
            "patient_id": 90,
            "name": 190,
            "age": 60,
            "gender": 90,
            "phone": 125,
            "address": 170,
            "blood_group": 100,
        }

        for column in self.columns:
            self.tree.heading(
                column,
                text=headings[column],
                command=lambda col=column: self.sort_by_column(col),
            )
            self.tree.column(
                column, width=widths[column],
                minwidth=55, anchor="w"
            )

        self.tree.grid(row=0, column=0, sticky="nsew")

        scrollbar_y = ttk.Scrollbar(
            table_frame, orient="vertical", command=self.tree.yview
        )
        scrollbar_y.grid(row=0, column=1, sticky="ns")

        scrollbar_x = ttk.Scrollbar(
            table_frame, orient="horizontal", command=self.tree.xview
        )
        scrollbar_x.grid(row=1, column=0, sticky="ew")

        self.tree.configure(
            yscrollcommand=scrollbar_y.set,
            xscrollcommand=scrollbar_x.set,
        )
        self.tree.bind(
            "<Double-1>", lambda _event: self.edit_patient()
        )

        status_bar = ttk.Frame(self, style="PatientView.TFrame")
        status_bar.grid(
            row=3, column=0, sticky="ew", padx=24, pady=(0, 14)
        )
        status_bar.columnconfigure(0, weight=1)

        self.count_label = ttk.Label(
            status_bar, text="Patients: 0",
            style="PatientView.TLabel"
        )
        self.count_label.grid(row=0, column=0, sticky="w")

        ttk.Label(
            status_bar, textvariable=self.status_var,
            style="PatientView.TLabel"
        ).grid(row=0, column=1, sticky="e")

    def refresh_table(self):
        """Reload patient records from MySQL."""
        try:
            records = patient_backend.get_all_patients()
        except Exception as exc:
            messagebox.showerror(
                "Database Error",
                f"Could not load patients.\n\n{exc}",
                parent=self.winfo_toplevel(),
            )
            self.status_var.set("Database load failed.")
            return

        # Adapt backend field names to the existing GUI field names.
        self.patients = [
            {
                "patient_id": str(p["patient_id"]),
                "name": p["full_name"],
                "age": p["age"],
                "gender": p["gender"],
                "phone": p["phone"],
                "address": p["address"] or "",
                "blood_group": p["blood_group"] or "",
            }
            for p in records
        ]
        self.search_patients()
        self.status_var.set("Patient list loaded from database.")

    def search_patients(self):
        query = self.search_var.get().strip().casefold()

        for item in self.tree.get_children():
            self.tree.delete(item)

        visible = 0
        for patient in self.patients:
            searchable = (
                patient["patient_id"], patient["name"],
                patient["phone"], patient["blood_group"]
            )
            if query and not any(
                query in str(value).casefold() for value in searchable
            ):
                continue

            values = tuple(patient.get(c, "") for c in self.columns)
            self.tree.insert(
                "", "end", iid=patient["patient_id"], values=values
            )
            visible += 1

        self.count_label.configure(
            text=f"Showing: {visible} of {len(self.patients)}"
        )

    def clear_search(self):
        self.search_var.set("")
        self.search_patients()
        self.search_entry.focus_set()

    def _selected_patient(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning(
                "No Selection",
                "Please select a patient first.",
                parent=self.winfo_toplevel(),
            )
            return None

        patient_id = selected[0]
        return next(
            (p for p in self.patients
             if p["patient_id"] == patient_id),
            None,
        )

    def _open_patient_form(self, title, patient=None):
        """Collect patient fields; IDs are generated by MySQL."""
        existing = patient or {}
        dialog = tk.Toplevel(self)
        dialog.title(title)
        dialog.transient(self.winfo_toplevel())
        dialog.resizable(False, False)
        dialog.configure(background=COLORS["background"])

        fields = [
            ("name", "Full Name"),
            ("age", "Age"),
            ("gender", "Gender"),
            ("phone", "Phone Number"),
            ("address", "Address"),
            ("blood_group", "Blood Group"),
        ]
        variables = {
            key: tk.StringVar(value=str(existing.get(key, "")))
            for key, _ in fields
        }

        ttk.Label(
            dialog, text=title, font=("Segoe UI", 15, "bold")
        ).grid(
            row=0, column=0, columnspan=2,
            sticky="w", padx=18, pady=(18, 12)
        )

        for row, (key, label) in enumerate(fields, start=1):
            ttk.Label(dialog, text=label).grid(
                row=row, column=0, sticky="w",
                padx=(18, 12), pady=7
            )

            if key == "gender":
                widget = ttk.Combobox(
                    dialog, textvariable=variables[key],
                    values=("Male", "Female", "Other",
                            "Prefer not to say"),
                    state="readonly", width=27
                )
            elif key == "blood_group":
                widget = ttk.Combobox(
                    dialog, textvariable=variables[key],
                    values=("", "A+", "A-", "B+", "B-",
                            "AB+", "AB-", "O+", "O-"),
                    state="readonly", width=27
                )
            else:
                widget = ttk.Entry(
                    dialog, textvariable=variables[key], width=30
                )

            widget.grid(
                row=row, column=1, sticky="ew",
                padx=(0, 18), pady=7
            )

        result = {"value": None}

        def submit():
            data = {
                key: variable.get().strip()
                for key, variable in variables.items()
            }

            if not data["name"] or not data["gender"] or not data["phone"]:
                messagebox.showerror(
                    "Missing Information",
                    "Name, gender, and phone number are required.",
                    parent=dialog,
                )
                return

            try:
                data["age"] = int(data["age"])
                if not 0 <= data["age"] <= 130:
                    raise ValueError
            except ValueError:
                messagebox.showerror(
                    "Invalid Age",
                    "Enter a whole-number age from 0 to 130.",
                    parent=dialog,
                )
                return

            phone = data["phone"].replace(" ", "").replace("-", "")
            if not phone.isdigit() or not 7 <= len(phone) <= 15:
                messagebox.showerror(
                    "Invalid Phone",
                    "Enter 7 to 15 digits. Spaces and hyphens are allowed.",
                    parent=dialog,
                )
                return

            data["phone"] = phone
            result["value"] = data
            dialog.destroy()

        buttons = ttk.Frame(dialog)
        buttons.grid(
            row=len(fields) + 1, column=0, columnspan=2,
            sticky="e", padx=18, pady=18
        )
        ttk.Button(
            buttons, text="Cancel", command=dialog.destroy
        ).grid(row=0, column=0, padx=(0, 8))
        ttk.Button(
            buttons, text="Save", command=submit
        ).grid(row=0, column=1)

        dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)
        dialog.bind("<Escape>", lambda _event: dialog.destroy())
        dialog.grab_set()
        dialog.wait_window()
        return result["value"]

    def add_patient(self):
        data = self._open_patient_form("Add Patient")
        if data is None:
            return

        try:
            new_id = patient_backend.add_patient(
                full_name=data["name"],
                age=data["age"],
                gender=data["gender"],
                phone=data["phone"],
                address=data["address"] or None,
                blood_group=data["blood_group"] or None,
            )
        except Exception as exc:
            messagebox.showerror(
                "Could Not Add Patient", str(exc),
                parent=self.winfo_toplevel()
            )
            return

        self.search_var.set("")
        self.refresh_table()
        self.status_var.set(f"Added patient ID {new_id}.")

    def edit_patient(self):
        patient = self._selected_patient()
        if patient is None:
            messagebox.showwarning(
                "No Selection", "Select a patient to edit.",
                parent=self.winfo_toplevel()
            )
            return

        data = self._open_patient_form("Edit Patient", patient)
        if data is None:
            return

        try:
            updated = patient_backend.update_patient(
                patient_id=int(patient["patient_id"]),
                full_name=data["name"],
                age=data["age"],
                gender=data["gender"],
                phone=data["phone"],
                address=data["address"] or None,
                blood_group=data["blood_group"] or None,
            )
        except Exception as exc:
            messagebox.showerror(
                "Could Not Update Patient", str(exc),
                parent=self.winfo_toplevel()
            )
            return

        if not updated:
            messagebox.showwarning(
                "Not Found", "That patient no longer exists.",
                parent=self.winfo_toplevel()
            )

        self.refresh_table()
        self.status_var.set(
            f"Updated patient ID {patient['patient_id']}."
            if updated else "No patient updated."
        )

    def delete_patient(self):
        patient = self._selected_patient()
        if patient is None:
            messagebox.showwarning(
                "No Selection", "Select a patient to delete.",
                parent=self.winfo_toplevel()
            )
            return

        confirmed = messagebox.askyesno(
            "Confirm Deletion",
            f"Delete {patient['name']} (ID {patient['patient_id']})?\n\n"
            "The database may prevent deletion if related records exist.",
            parent=self.winfo_toplevel(),
        )
        if not confirmed:
            return

        try:
            deleted = patient_backend.delete_patient(
                int(patient["patient_id"])
            )
        except Exception as exc:
            messagebox.showerror(
                "Could Not Delete Patient",
                "The patient may have linked appointments or bills.\n\n"
                f"Database details: {exc}",
                parent=self.winfo_toplevel(),
            )
            return

        self.refresh_table()
        self.status_var.set(
            f"Deleted patient ID {patient['patient_id']}."
            if deleted else "Patient was not found."
        )

    def sort_by_column(self, column):
        rows = [
            (self.tree.set(item, column), item)
            for item in self.tree.get_children("")
        ]
        reverse = self._sort_state.get(column, False)

        def key(pair):
            value = pair[0]
            if column in ("age", "patient_id"):
                try:
                    return (0, int(value))
                except (ValueError, TypeError):
                    return (1, str(value).casefold())
            return (0, str(value).casefold())

        rows.sort(key=key, reverse=reverse)
        for index, (_value, item) in enumerate(rows):
            self.tree.move(item, "", index)
        self._sort_state[column] = not reverse


def main():
    """Run this screen independently for testing."""
    root = tk.Tk()
    root.title("Hospital Management System - Patient Management")
    root.geometry("1100x650")
    root.minsize(850, 500)

    view = PatientView(root)
    view.pack(fill="both", expand=True)
    root.mainloop()


if __name__ == "__main__":
    main()
