import tkinter as tk
from tkinter import ttk, messagebox
from decimal import Decimal, InvalidOperation

from modules import doctor as doctor_backend


COLORS = {
    "bg": "#F4F7FB",
    "card": "#FFFFFF",
    "primary": "#2563EB",
    "primary_hover": "#1D4ED8",
    "text": "#172033",
    "muted": "#64748B",
    "border": "#DCE4EF",
    "danger": "#DC2626",
    "success": "#15803D",
}


class DoctorView(ttk.Frame):
    FIELDS = (
        ("name", "Full Name"),
        ("specialization", "Specialization"),
        ("phone", "Phone Number"),
        ("email", "Email"),
        ("consultation_fee", "Consultation Fee"),
        ("available", "Available"),
    )

    def __init__(self, parent, doctors=None):
        super().__init__(parent, padding=20)
        self.configure(style="Doctor.TFrame")

        self.search_var = tk.StringVar()
        self.status_var = tk.StringVar(value="Ready")
        self._sort_state = {}
        self._row_records = {}

        self._configure_styles()
        self._build_ui()
        self.refresh_table()

    def _configure_styles(self):
        style = ttk.Style(self)
        style.configure("Doctor.TFrame", background=COLORS["bg"])
        style.configure(
            "Doctor.Treeview",
            background=COLORS["card"],
            fieldbackground=COLORS["card"],
            foreground=COLORS["text"],
            rowheight=34,
            borderwidth=0,
        )
        style.configure(
            "Doctor.Treeview.Heading",
            background="#EAF0F8",
            foreground=COLORS["text"],
            font=("Segoe UI", 10, "bold"),
            padding=9,
        )
        style.map(
            "Doctor.Treeview",
            background=[("selected", "#DBEAFE")],
            foreground=[("selected", COLORS["text"])],
        )

    def _build_ui(self):
        header = ttk.Frame(self, style="Doctor.TFrame")
        header.pack(fill="x", pady=(0, 18))

        ttk.Label(
            header,
            text="Doctor Management",
            font=("Segoe UI", 22, "bold"),
            background=COLORS["bg"],
            foreground=COLORS["text"],
        ).pack(anchor="w")

        ttk.Label(
            header,
            text="Manage doctor profiles and professional details",
            font=("Segoe UI", 10),
            background=COLORS["bg"],
            foreground=COLORS["muted"],
        ).pack(anchor="w", pady=(5, 0))

        toolbar = ttk.Frame(self, style="Doctor.TFrame")
        toolbar.pack(fill="x", pady=(0, 12))

        search_box = ttk.Frame(toolbar, style="Doctor.TFrame")
        search_box.pack(side="left", fill="x", expand=True)

        ttk.Label(
            search_box,
            text="Search doctors",
            background=COLORS["bg"],
            foreground=COLORS["text"],
        ).pack(anchor="w")

        search_row = ttk.Frame(search_box, style="Doctor.TFrame")
        search_row.pack(fill="x", pady=(5, 0))

        search_entry = ttk.Entry(
            search_row,
            textvariable=self.search_var,
            font=("Segoe UI", 10),
        )
        search_entry.pack(side="left", fill="x", expand=True, ipady=5)
        search_entry.bind("<KeyRelease>", lambda _event: self.refresh_table())

        ttk.Button(
            search_row,
            text="Clear",
            command=self._clear_search,
        ).pack(side="left", padx=(8, 0))

        actions = ttk.Frame(toolbar, style="Doctor.TFrame")
        actions.pack(side="right", padx=(16, 0), anchor="s")

        ttk.Button(
            actions,
            text="Add Doctor",
            command=self.add_doctor,
        ).pack(side="left", padx=(0, 6))

        ttk.Button(
            actions,
            text="Edit Selected",
            command=self.edit_doctor,
        ).pack(side="left", padx=6)

        ttk.Button(
            actions,
            text="Delete Selected",
            command=self.delete_doctor,
        ).pack(side="left", padx=6)

        ttk.Button(
            actions,
            text="Refresh",
            command=self.refresh_table,
        ).pack(side="left", padx=(6, 0))

        table_frame = ttk.Frame(self)
        table_frame.pack(fill="both", expand=True)

        columns = (
            "doctor_id",
            "name",
            "specialization",
            "phone",
            "email",
            "consultation_fee",
            "available",
        )

        self.tree = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            style="Doctor.Treeview",
            selectmode="browse",
        )

        headings = {
            "doctor_id": ("Doctor ID", 85),
            "name": ("Full Name", 175),
            "specialization": ("Specialization", 145),
            "phone": ("Phone Number", 125),
            "email": ("Email", 190),
            "consultation_fee": ("Consultation Fee", 125),
            "available": ("Available", 90),
        }

        for column, (heading, width) in headings.items():
            self.tree.heading(
                column,
                text=heading,
                command=lambda c=column: self.sort_by_column(c),
            )
            self.tree.column(
                column,
                width=width,
                minwidth=70,
                anchor="w",
            )

        scrollbar_y = ttk.Scrollbar(
            table_frame,
            orient="vertical",
            command=self.tree.yview,
        )
        scrollbar_x = ttk.Scrollbar(
            table_frame,
            orient="horizontal",
            command=self.tree.xview,
        )

        self.tree.configure(
            yscrollcommand=scrollbar_y.set,
            xscrollcommand=scrollbar_x.set,
        )

        self.tree.grid(row=0, column=0, sticky="nsew")
        scrollbar_y.grid(row=0, column=1, sticky="ns")
        scrollbar_x.grid(row=1, column=0, sticky="ew")

        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)

        self.tree.bind("<Double-1>", lambda _event: self.edit_doctor())

        status_bar = ttk.Frame(self, style="Doctor.TFrame")
        status_bar.pack(fill="x", pady=(10, 0))

        ttk.Label(
            status_bar,
            textvariable=self.status_var,
            background=COLORS["bg"],
            foreground=COLORS["muted"],
        ).pack(side="left")

    def _clear_search(self):
        self.search_var.set("")
        self.refresh_table()

    def refresh_table(self):
        try:
            doctors = doctor_backend.get_all_doctors()
            term = self.search_var.get().strip().casefold()

            for item in self.tree.get_children():
                self.tree.delete(item)

            self._row_records.clear()

            if term:
                doctors = [
                    doctor
                    for doctor in doctors
                    if any(
                        term in str(doctor.get(field) or "").casefold()
                        for field in (
                            "doctor_id",
                            "full_name",
                            "specialization",
                            "phone",
                            "email",
                            "consultation_fee",
                        )
                    )
                    or term in (
                        "yes" if doctor.get("available") else "no"
                    )
                ]

            for doctor in doctors:
                row_id = f"doctor_row_{doctor['doctor_id']}"
                fee = Decimal(str(doctor["consultation_fee"] or 0))

                values = (
                    doctor["doctor_id"],
                    doctor["full_name"],
                    doctor["specialization"],
                    doctor["phone"],
                    doctor.get("email") or "",
                    f"{fee:.2f}",
                    "Yes" if doctor["available"] else "No",
                )

                self.tree.insert("", "end", iid=row_id, values=values)
                self._row_records[row_id] = doctor

            self.status_var.set(
                f"Showing {len(doctors)} doctor(s)"
            )

        except Exception as exc:
            self.status_var.set("Could not load doctors")
            messagebox.showerror(
                "Database Error",
                f"Could not load doctors.\n\n{exc}",
                parent=self,
            )

    def _selected_doctor(self):
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning(
                "No Selection",
                "Select a doctor first.",
                parent=self,
            )
            return None

        return self._row_records.get(selection[0])

    def _open_doctor_form(self, doctor=None):
        editing = doctor is not None

        window = tk.Toplevel(self)
        window.title("Edit Doctor" if editing else "Add Doctor")
        window.configure(bg=COLORS["bg"])
        window.transient(self.winfo_toplevel())
        window.grab_set()
        window.resizable(False, False)

        form = ttk.Frame(window, padding=22, style="Doctor.TFrame")
        form.pack(fill="both", expand=True)

        ttk.Label(
            form,
            text="Edit Doctor" if editing else "Add Doctor",
            font=("Segoe UI", 18, "bold"),
            background=COLORS["bg"],
            foreground=COLORS["text"],
        ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 18))

        entries = {}
        row = 1

        if editing:
            ttk.Label(
                form,
                text="Doctor ID",
                background=COLORS["bg"],
                foreground=COLORS["text"],
            ).grid(row=row, column=0, sticky="w", padx=(0, 18), pady=7)

            ttk.Label(
                form,
                text=str(doctor["doctor_id"]),
                background=COLORS["bg"],
                foreground=COLORS["muted"],
            ).grid(row=row, column=1, sticky="ew", pady=7)
            row += 1

        for field, label in self.FIELDS:
            ttk.Label(
                form,
                text=label,
                background=COLORS["bg"],
                foreground=COLORS["text"],
            ).grid(
                row=row,
                column=0,
                sticky="w",
                padx=(0, 18),
                pady=7,
            )

            if field == "available":
                variable = tk.StringVar(
                    value=(
                        "Yes"
                        if not editing or doctor["available"]
                        else "No"
                    )
                )
                widget = ttk.Combobox(
                    form,
                    textvariable=variable,
                    values=("Yes", "No"),
                    state="readonly",
                    width=32,
                )
                entries[field] = variable
            else:
                initial = ""
                if editing:
                    source_field = {
                        "name": "full_name",
                    }.get(field, field)

                    value = doctor.get(source_field)
                    if field == "consultation_fee" and value is not None:
                        value = f"{Decimal(str(value)):.2f}"

                    initial = "" if value is None else str(value)

                widget = ttk.Entry(form, width=35)
                widget.insert(0, initial)
                entries[field] = widget

            widget.grid(row=row, column=1, sticky="ew", pady=7)
            row += 1

        form.columnconfigure(1, weight=1)

        def save():
            name = entries["name"].get().strip()
            specialization = entries["specialization"].get().strip()
            phone = entries["phone"].get().strip()
            email = entries["email"].get().strip()
            fee_text = entries["consultation_fee"].get().strip()
            available = entries["available"].get() == "Yes"

            if not name or not specialization or not phone:
                messagebox.showerror(
                    "Validation Error",
                    "Name, specialization, and phone are required.",
                    parent=window,
                )
                return

            if not phone.replace(" ", "").replace("-", "").isdigit():
                messagebox.showerror(
                    "Validation Error",
                    "Phone number must contain digits, spaces, or hyphens only.",
                    parent=window,
                )
                return

            normalized_phone = phone.replace(" ", "").replace("-", "")
            if not 7 <= len(normalized_phone) <= 15:
                messagebox.showerror(
                    "Validation Error",
                    "Phone number must contain 7 to 15 digits.",
                    parent=window,
                )
                return

            if email and (
                "@" not in email
                or email.startswith("@")
                or email.endswith("@")
                or "." not in email.rsplit("@", 1)[-1]
            ):
                messagebox.showerror(
                    "Validation Error",
                    "Enter a valid email address or leave it blank.",
                    parent=window,
                )
                return

            try:
                fee = Decimal(fee_text)
                if not fee.is_finite() or fee < 0:
                    raise InvalidOperation
                if fee.as_tuple().exponent < -2:
                    messagebox.showerror(
                        "Validation Error",
                        "Consultation fee can have at most 2 decimal places.",
                        parent=window,
                    )
                    return
            except (InvalidOperation, ValueError):
                messagebox.showerror(
                    "Validation Error",
                    "Enter a valid, non-negative consultation fee.",
                    parent=window,
                )
                return

            try:
                if editing:
                    updated = doctor_backend.update_doctor(
                        doctor_id=int(doctor["doctor_id"]),
                        full_name=name,
                        specialization=specialization,
                        phone=normalized_phone,
                        email=email or None,
                        consultation_fee=fee,
                        available=available,
                    )
                    if not updated:
                        messagebox.showwarning(
                            "Not Found",
                            "This doctor no longer exists.",
                            parent=window,
                        )
                        window.destroy()
                        self.refresh_table()
                        return
                    message = "Doctor details updated successfully."
                else:
                    doctor_id = doctor_backend.add_doctor(
                        full_name=name,
                        specialization=specialization,
                        phone=normalized_phone,
                        email=email or None,
                        consultation_fee=fee,
                        available=available,
                    )
                    message = f"Doctor added successfully. ID: {doctor_id}"

                window.destroy()
                self.refresh_table()
                self.status_var.set(message)
                messagebox.showinfo(
                    "Success",
                    message,
                    parent=self.winfo_toplevel(),
                )

            except Exception as exc:
                messagebox.showerror(
                    "Save Failed",
                    f"Could not save doctor details.\n\n{exc}",
                    parent=window,
                )

        buttons = ttk.Frame(form, style="Doctor.TFrame")
        buttons.grid(
            row=row,
            column=0,
            columnspan=2,
            sticky="e",
            pady=(18, 0),
        )

        ttk.Button(
            buttons,
            text="Cancel",
            command=window.destroy,
        ).pack(side="left", padx=(0, 8))

        ttk.Button(
            buttons,
            text="Save Doctor",
            command=save,
        ).pack(side="left")

        window.bind("<Escape>", lambda _event: window.destroy())
        window.bind("<Control-Return>", lambda _event: save())

        first_field = entries["name"]
        if isinstance(first_field, ttk.Entry):
            first_field.focus_set()

    def add_doctor(self):
        self._open_doctor_form()

    def edit_doctor(self):
        doctor = self._selected_doctor()
        if doctor is not None:
            self._open_doctor_form(doctor)

    def delete_doctor(self):
        doctor = self._selected_doctor()
        if doctor is None:
            return

        doctor_id = int(doctor["doctor_id"])
        name = doctor["full_name"]

        confirmed = messagebox.askyesno(
            "Confirm Delete",
            f"Delete Dr. {name} (ID {doctor_id})?\n\n"
            "This may fail if appointments already reference this doctor.",
            parent=self,
        )

        if not confirmed:
            return

        try:
            deleted = doctor_backend.delete_doctor(doctor_id)

            if deleted:
                self.refresh_table()
                self.status_var.set(f"Deleted doctor ID {doctor_id}")
            else:
                messagebox.showwarning(
                    "Not Found",
                    "This doctor no longer exists.",
                    parent=self,
                )
                self.refresh_table()

        except Exception as exc:
            messagebox.showerror(
                "Delete Failed",
                "Could not delete this doctor. They may have linked "
                f"appointments.\n\nDetails: {exc}",
                parent=self,
            )

    def sort_by_column(self, column):
        rows = [
            (self.tree.item(item, "values"), item)
            for item in self.tree.get_children()
        ]

        descending = self._sort_state.get(column, False)

        def sort_key(row):
            value = row[0][
                {
                    "doctor_id": 0,
                    "name": 1,
                    "specialization": 2,
                    "phone": 3,
                    "email": 4,
                    "consultation_fee": 5,
                    "available": 6,
                }[column]
            ]

            if column == "doctor_id":
                return int(value)
            if column == "consultation_fee":
                return Decimal(value)
            if column == "available":
                return value == "Yes"
            return str(value).casefold()

        rows.sort(key=sort_key, reverse=descending)

        for index, (_values, item) in enumerate(rows):
            self.tree.move(item, "", index)

        self._sort_state[column] = not descending


def main():
    root = tk.Tk()
    root.title("Hospital Management System - Doctor Management")
    root.geometry("1250x700")
    root.minsize(900, 550)
    root.configure(bg=COLORS["bg"])

    DoctorView(root).pack(fill="both", expand=True)
    root.mainloop()


if __name__ == "__main__":
    main()
