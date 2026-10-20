
import tkinter as tk
from tkinter import ttk, messagebox
from decimal import Decimal
from datetime import date, datetime

from modules import billing as billing_backend
from modules import appointment as appointment_backend


COLORS = {
    "bg": "#F4F7FB",
    "card": "#FFFFFF",
    "primary": "#2563EB",
    "text": "#1E293B",
    "muted": "#64748B",
    "border": "#E2E8F0",
    "green": "#16A34A",
    "red": "#DC2626",
    "orange": "#D97706",
}


class BillingView(ttk.Frame):
    """Database-backed billing screen."""

    def __init__(self, parent):
        super().__init__(parent, padding=16)
        self.configure(style="Billing.TFrame")
        self.selected_bill_id = None
        self.bill_rows = []
        self.appointment_options = {}

        self._configure_styles()
        self._build_ui()
        self.refresh_bills()

    def _configure_styles(self):
        style = ttk.Style()

        style.configure(
            "Billing.TFrame",
            background=COLORS["bg"],
        )
        style.configure(
            "Billing.TLabel",
            background=COLORS["bg"],
            foreground=COLORS["text"],
            font=("Segoe UI", 10),
        )
        style.configure(
            "BillingTitle.TLabel",
            background=COLORS["bg"],
            foreground=COLORS["text"],
            font=("Segoe UI", 20, "bold"),
        )
        style.configure(
            "Billing.Treeview",
            font=("Segoe UI", 10),
            rowheight=30,
        )
        style.configure(
            "Billing.Treeview.Heading",
            font=("Segoe UI", 10, "bold"),
        )

    def _build_ui(self):
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        header = ttk.Frame(self, style="Billing.TFrame")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 14))
        header.columnconfigure(0, weight=1)

        ttk.Label(
            header,
            text="Billing Management",
            style="BillingTitle.TLabel",
        ).grid(row=0, column=0, sticky="w")

        ttk.Button(
            header,
            text="Refresh",
            command=self.refresh_bills,
        ).grid(row=0, column=1, padx=(8, 0))

        # Summary cards
        summary = ttk.Frame(self, style="Billing.TFrame")
        summary.grid(row=1, column=0, sticky="ew", pady=(0, 14))

        for column in range(3):
            summary.columnconfigure(column, weight=1)

        self.total_var = tk.StringVar(value="₹0.00")
        self.pending_var = tk.StringVar(value="₹0.00")
        self.paid_var = tk.StringVar(value="₹0.00")

        self._summary_card(summary, 0, "Total billed", self.total_var)
        self._summary_card(summary, 1, "Pending amount", self.pending_var)
        self._summary_card(summary, 2, "Paid amount", self.paid_var)

        # Main table and controls
        body = ttk.Frame(self, style="Billing.TFrame")
        body.grid(row=2, column=0, sticky="nsew")
        body.columnconfigure(0, weight=1)
        body.rowconfigure(1, weight=1)

        filters = ttk.Frame(body, style="Billing.TFrame")
        filters.grid(row=0, column=0, sticky="ew", pady=(0, 10))

        ttk.Label(
            filters,
            text="Payment status:",
            style="Billing.TLabel",
        ).pack(side="left", padx=(0, 6))

        self.status_filter = tk.StringVar(value="All")

        status_box = ttk.Combobox(
            filters,
            textvariable=self.status_filter,
            values=("All", "Pending", "Paid", "Cancelled"),
            state="readonly",
            width=14,
        )
        status_box.pack(side="left")
        status_box.bind(
            "<<ComboboxSelected>>",
            lambda _event: self._populate_table(),
        )

        ttk.Label(
            filters,
            text="Search:",
            style="Billing.TLabel",
        ).pack(side="left", padx=(18, 6))

        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(
            filters,
            textvariable=self.search_var,
            width=24,
        )
        search_entry.pack(side="left")
        search_entry.bind(
            "<KeyRelease>",
            lambda _event: self._populate_table(),
        )

        columns = (
            "bill_id",
            "appointment_id",
            "patient",
            "doctor",
            "date",
            "consultation",
            "medication",
            "other",
            "total",
            "status",
            "method",
        )

        table_frame = ttk.Frame(body)
        table_frame.grid(row=1, column=0, sticky="nsew")
        table_frame.columnconfigure(0, weight=1)
        table_frame.rowconfigure(0, weight=1)

        self.tree = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            style="Billing.Treeview",
            selectmode="browse",
        )

        headings = {
            "bill_id": "Bill ID",
            "appointment_id": "Appointment",
            "patient": "Patient",
            "doctor": "Doctor",
            "date": "Bill date",
            "consultation": "Consultation",
            "medication": "Medication",
            "other": "Other charges",
            "total": "Total",
            "status": "Status",
            "method": "Payment method",
        }

        widths = {
            "bill_id": 65,
            "appointment_id": 90,
            "patient": 145,
            "doctor": 145,
            "date": 100,
            "consultation": 100,
            "medication": 95,
            "other": 95,
            "total": 100,
            "status": 90,
            "method": 115,
        }

        for column in columns:
            self.tree.heading(
                column,
                text=headings[column],
                command=lambda col=column: self._sort_by(col),
            )
            self.tree.column(
                column,
                width=widths[column],
                minwidth=55,
                anchor="w" if column in {
                    "patient", "doctor", "status", "method"
                } else "center",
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
        self.tree.bind("<<TreeviewSelect>>", self._on_select)

        # Actions
        actions = ttk.Frame(self, style="Billing.TFrame")
        actions.grid(row=3, column=0, sticky="ew", pady=(12, 0))

        ttk.Button(
            actions,
            text="Create Bill",
            command=self._create_bill_dialog,
        ).pack(side="left", padx=(0, 8))

        ttk.Button(
            actions,
            text="Mark as Paid",
            command=self._mark_paid,
        ).pack(side="left", padx=(0, 8))

        ttk.Button(
            actions,
            text="Cancel Pending Bill",
            command=self._cancel_bill,
        ).pack(side="left")

        self.message_var = tk.StringVar(value="")
        ttk.Label(
            actions,
            textvariable=self.message_var,
            style="Billing.TLabel",
        ).pack(side="right")

    def _summary_card(self, parent, column, title, variable):
        card = ttk.LabelFrame(
            parent,
            text=title,
            padding=12,
        )
        card.grid(
            row=0,
            column=column,
            sticky="ew",
            padx=(0 if column == 0 else 6, 6),
        )

        ttk.Label(
            card,
            textvariable=variable,
            font=("Segoe UI", 16, "bold"),
            foreground=COLORS["primary"],
        ).pack(anchor="w")

    @staticmethod
    def _money(value):
        return f"₹{Decimal(str(value or 0)):,.2f}"

    @staticmethod
    def _display_date(value):
        if isinstance(value, (datetime, date)):
            return value.strftime("%Y-%m-%d")
        return str(value or "")[:10]

    def refresh_bills(self):
        try:
            self.bill_rows = billing_backend.get_all_bills()
            self._update_summary()
            self._populate_table()
            self.message_var.set(
                f"{len(self.bill_rows)} bill(s) loaded"
            )
        except Exception as exc:
            messagebox.showerror(
                "Billing Error",
                f"Could not load bills from the database.\n\n{exc}",
                parent=self,
            )

    def _update_summary(self):
        total = Decimal("0.00")
        pending = Decimal("0.00")
        paid = Decimal("0.00")

        for bill in self.bill_rows:
            amount = Decimal(str(bill["total_amount"] or 0))
            total += amount

            if bill["payment_status"] == "Pending":
                pending += amount
            elif bill["payment_status"] == "Paid":
                paid += amount

        self.total_var.set(self._money(total))
        self.pending_var.set(self._money(pending))
        self.paid_var.set(self._money(paid))

    def _populate_table(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        status = self.status_filter.get()
        query = self.search_var.get().strip().casefold()

        for bill in self.bill_rows:
            if status != "All" and bill["payment_status"] != status:
                continue

            searchable = " ".join(
                str(bill.get(key, "") or "")
                for key in (
                    "bill_id",
                    "appointment_id",
                    "patient_name",
                    "doctor_name",
                    "payment_status",
                    "payment_method",
                )
            ).casefold()

            if query and query not in searchable:
                continue

            self.tree.insert(
                "",
                "end",
                iid=str(bill["bill_id"]),
                values=(
                    bill["bill_id"],
                    bill["appointment_id"],
                    bill["patient_name"],
                    bill["doctor_name"],
                    self._display_date(bill["bill_date"]),
                    self._money(bill["consultation_fee"]),
                    self._money(bill["medication_charges"]),
                    self._money(bill["other_charges"]),
                    self._money(bill["total_amount"]),
                    bill["payment_status"],
                    bill["payment_method"] or "—",
                ),
            )

    def _on_select(self, _event=None):
        selection = self.tree.selection()
        self.selected_bill_id = int(selection[0]) if selection else None

    def _sort_by(self, column):
        reverse = getattr(self, "_sort_reverse", False)
        self._sort_reverse = not reverse

        key_map = {
            "bill_id": "bill_id",
            "appointment_id": "appointment_id",
            "patient": "patient_name",
            "doctor": "doctor_name",
            "date": "bill_date",
            "consultation": "consultation_fee",
            "medication": "medication_charges",
            "other": "other_charges",
            "total": "total_amount",
            "status": "payment_status",
            "method": "payment_method",
        }

        key = key_map[column]
        self.bill_rows.sort(
            key=lambda row: (row.get(key) is None, row.get(key)),
            reverse=reverse,
        )
        self._populate_table()

    def _create_bill_dialog(self):
        try:
            appointments = appointment_backend.get_all_appointments()
        except Exception as exc:
            messagebox.showerror(
                "Database Error",
                f"Could not load appointments.\n\n{exc}",
                parent=self,
            )
            return

        if not appointments:
            messagebox.showinfo(
                "No Appointments",
                "Create an appointment before creating a bill.",
                parent=self,
            )
            return

        dialog = tk.Toplevel(self)
        dialog.title("Create Bill")
        dialog.configure(bg=COLORS["bg"])
        dialog.transient(self.winfo_toplevel())
        dialog.grab_set()
        dialog.resizable(False, False)

        frame = ttk.Frame(dialog, padding=18)
        frame.grid(row=0, column=0, sticky="nsew")
        frame.columnconfigure(1, weight=1)

        appointment_map = {}
        appointment_labels = []

        for appointment in appointments:
            label = (
                f'#{appointment["appointment_id"]} | '
                f'{appointment["patient_name"]} | '
                f'{appointment["doctor_name"]} | '
                f'{self._display_date(appointment["appointment_date"])}'
            )
            appointment_map[label] = appointment
            appointment_labels.append(label)

        fields = {}

        ttk.Label(frame, text="Appointment").grid(
            row=0, column=0, sticky="w", pady=6, padx=(0, 12)
        )

        appointment_var = tk.StringVar()
        appointment_box = ttk.Combobox(
            frame,
            textvariable=appointment_var,
            values=appointment_labels,
            state="readonly",
            width=48,
        )
        appointment_box.grid(
            row=0, column=1, sticky="ew", pady=6
        )

        def choose_appointment(_event=None):
            selected = appointment_map.get(appointment_var.get())
            if selected:
                fields["consultation"].set(
                    str(selected.get("consultation_fee", ""))
                )

        appointment_box.bind(
            "<<ComboboxSelected>>",
            choose_appointment,
        )

        for row, (key, label, default) in enumerate(
            (
                ("consultation", "Consultation fee (₹)", ""),
                ("medication", "Medication charges (₹)", "0.00"),
                ("other", "Other charges (₹)", "0.00"),
            ),
            start=1,
        ):
            ttk.Label(frame, text=label).grid(
                row=row, column=0, sticky="w", pady=6, padx=(0, 12)
            )
            variable = tk.StringVar(value=default)
            fields[key] = variable
            ttk.Entry(
                frame,
                textvariable=variable,
                width=28,
            ).grid(row=row, column=1, sticky="ew", pady=6)

        # Only appointments with a matching doctor can determine the
        # consultation fee; use the backend doctor record as source.
        doctor_fees = {}
        try:
            from modules import doctor as doctor_backend
            for doctor in doctor_backend.get_all_doctors():
                doctor_fees[doctor["doctor_id"]] = doctor["consultation_fee"]
        except Exception as exc:
            messagebox.showerror(
                "Database Error",
                f"Could not load consultation fees.\n\n{exc}",
                parent=dialog,
            )
            dialog.destroy()
            return

        def submit():
            selected = appointment_map.get(appointment_var.get())
            if not selected:
                messagebox.showwarning(
                    "Missing Appointment",
                    "Select an appointment first.",
                    parent=dialog,
                )
                return

            try:
                appointment_id = int(selected["appointment_id"])
                doctor_id = int(selected["doctor_id"])
                fee = doctor_fees.get(doctor_id)

                if fee is None:
                    raise ValueError(
                        "Could not find the selected doctor's consultation fee."
                    )

                consultation_text = fields["consultation"].get().strip()
                if not consultation_text:
                    consultation_text = str(fee)

                bill_id = billing_backend.create_bill(
                    appointment_id=appointment_id,
                    consultation_fee=consultation_text,
                    medication_charges=fields["medication"].get().strip(),
                    other_charges=fields["other"].get().strip(),
                )

            except (ValueError, TypeError) as exc:
                messagebox.showerror(
                    "Invalid Bill",
                    str(exc),
                    parent=dialog,
                )
                return
            except Exception as exc:
                messagebox.showerror(
                    "Database Error",
                    f"Could not create the bill.\n\n{exc}",
                    parent=dialog,
                )
                return

            dialog.destroy()
            self.refresh_bills()
            messagebox.showinfo(
                "Bill Created",
                f"Bill #{bill_id} created with Pending status.",
                parent=self,
            )

        buttons = ttk.Frame(frame)
        buttons.grid(
            row=4, column=0, columnspan=2,
            sticky="e", pady=(14, 0)
        )

        ttk.Button(
            buttons,
            text="Cancel",
            command=dialog.destroy,
        ).pack(side="right", padx=(8, 0))

        ttk.Button(
            buttons,
            text="Create",
            command=submit,
        ).pack(side="right")

    def _get_selected_bill(self):
        selection = self.tree.selection()

        if not selection:
            messagebox.showwarning(
                "Select a Bill",
                "Select a bill from the table first.",
                parent=self,
            )
            return None

        bill_id = int(selection[0])

        try:
            bill = billing_backend.get_bill_by_id(bill_id)
        except Exception as exc:
            messagebox.showerror(
                "Database Error",
                f"Could not retrieve the selected bill.\n\n{exc}",
                parent=self,
            )
            return None

        if bill is None:
            messagebox.showerror(
                "Bill Not Found",
                "The selected bill no longer exists.",
                parent=self,
            )
            self.refresh_bills()
            return None

        return bill

    def _mark_paid(self):
        bill = self._get_selected_bill()
        if bill is None:
            return

        if bill["payment_status"] != "Pending":
            messagebox.showinfo(
                "Status Unchanged",
                "Only Pending bills can be marked as Paid.",
                parent=self,
            )
            return

        dialog = tk.Toplevel(self)
        dialog.title("Confirm Payment")
        dialog.transient(self.winfo_toplevel())
        dialog.grab_set()
        dialog.resizable(False, False)

        frame = ttk.Frame(dialog, padding=18)
        frame.grid(row=0, column=0, sticky="nsew")

        ttk.Label(
            frame,
            text=f'Bill #{bill["bill_id"]} — {self._money(bill["total_amount"])}',
            font=("Segoe UI", 11, "bold"),
        ).grid(row=0, column=0, columnspan=2, pady=(0, 12))

        ttk.Label(frame, text="Payment method").grid(
            row=1, column=0, sticky="w", padx=(0, 12), pady=6
        )

        method_var = tk.StringVar(value="UPI")
        ttk.Combobox(
            frame,
            textvariable=method_var,
            values=("Cash", "Card", "UPI", "Other"),
            state="readonly",
            width=18,
        ).grid(row=1, column=1, sticky="ew", pady=6)

        def confirm():
            try:
                updated = billing_backend.update_payment_status(
                    bill_id=int(bill["bill_id"]),
                    new_status="Paid",
                    payment_method=method_var.get(),
                )
                if not updated:
                    messagebox.showwarning(
                        "Not Updated",
                        "The bill may already have been updated.",
                        parent=dialog,
                    )
                    dialog.destroy()
                    self.refresh_bills()
                    return
            except Exception as exc:
                messagebox.showerror(
                    "Payment Error",
                    f"Could not mark the bill as Paid.\n\n{exc}",
                    parent=dialog,
                )
                return

            dialog.destroy()
            self.refresh_bills()
            messagebox.showinfo(
                "Payment Recorded",
                "The bill has been marked as Paid.",
                parent=self,
            )

        buttons = ttk.Frame(frame)
        buttons.grid(
            row=2, column=0, columnspan=2,
            sticky="e", pady=(14, 0)
        )

        ttk.Button(
            buttons,
            text="Cancel",
            command=dialog.destroy,
        ).pack(side="right", padx=(8, 0))

        ttk.Button(
            buttons,
            text="Confirm Paid",
            command=confirm,
        ).pack(side="right")

    def _cancel_bill(self):
        bill = self._get_selected_bill()
        if bill is None:
            return

        if bill["payment_status"] != "Pending":
            messagebox.showinfo(
                "Status Unchanged",
                "Only Pending bills can be cancelled.",
                parent=self,
            )
            return

        confirmed = messagebox.askyesno(
            "Cancel Bill",
            f'Cancel pending bill #{bill["bill_id"]}?',
            parent=self,
        )
        if not confirmed:
            return

        try:
            updated = billing_backend.update_payment_status(
                bill_id=int(bill["bill_id"]),
                new_status="Cancelled",
            )
            if not updated:
                messagebox.showwarning(
                    "Not Updated",
                    "The bill may already have been updated.",
                    parent=self,
                )
        except Exception as exc:
            messagebox.showerror(
                "Database Error",
                f"Could not cancel the bill.\n\n{exc}",
                parent=self,
            )
            return

        self.refresh_bills()

    def pack(self, *args, **kwargs):
        # Keep ttk.Frame's normal pack behavior.
        return super().pack(*args, **kwargs)


if __name__ == "__main__":
    root = tk.Tk()
    root.title("Billing Management")
    root.geometry("1250x650")
    BillingView(root).pack(fill="both", expand=True)
    root.mainloop()
