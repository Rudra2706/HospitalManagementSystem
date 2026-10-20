import tkinter as tk
from tkinter import ttk, messagebox
from gui.appointment_view import AppointmentView
from gui.patient_view import PatientView
from gui.doctor_view import DoctorView
from gui.billing_view import BillingView
from gui.reports_view import ReportsView
from datetime import date, datetime, time, timedelta
from modules import patient as patient_backend
from modules import doctor as doctor_backend
from modules import appointment as appointment_backend
from modules import billing as billing_backend
# ============================================================
# 1. APPLICATION SETTINGS
# ============================================================

APP_TITLE = "Hospital Management System"
WINDOW_SIZE = "1200x760"
MIN_WINDOW_WIDTH = 950
MIN_WINDOW_HEIGHT = 620

COLORS = {
    "background": "#F3F6FB",
    "sidebar": "#172554",
    "sidebar_hover": "#263B70",
    "sidebar_active": "#3659A8",
    "primary": "#3156A6",
    "primary_hover": "#244487",
    "white": "#FFFFFF",
    "text": "#1E293B",
    "muted": "#64748B",
    "border": "#E2E8F0",
    "success": "#15803D",
    "success_bg": "#DCFCE7",
    "warning": "#B45309",
    "warning_bg": "#FEF3C7",
    "danger": "#B91C1C",
    "danger_bg": "#FEE2E2",
}


# ============================================================
# 2. TEMPORARY MOCK DATA
# ============================================================
# Replace this data source with an agreed backend adapter later.
# Do not treat these demonstration values as actual hospital data.

def get_dashboard_data():
    """Load dashboard statistics and appointments from MySQL."""

    patients = patient_backend.get_all_patients()
    doctors = doctor_backend.get_all_doctors()
    appointments = appointment_backend.get_all_appointments()
    bills = billing_backend.get_all_bills()

    today = date.today()
    today_appointments = []

    for appointment in appointments:
        appointment_date = appointment["appointment_date"]

        if isinstance(appointment_date, datetime):
            appointment_date = appointment_date.date()
        elif isinstance(appointment_date, str):
            appointment_date = date.fromisoformat(appointment_date)

        if appointment_date == today:
            appointment_time = appointment["appointment_time"]

            if isinstance(appointment_time, timedelta):
                total_minutes = int(appointment_time.total_seconds() // 60)
                hours, minutes = divmod(total_minutes, 60)
                appointment_time = time(hours % 24, minutes)

            elif isinstance(appointment_time, str):
                appointment_time = time.fromisoformat(appointment_time)

            if isinstance(appointment_time, time):
                formatted_time = appointment_time.strftime("%I:%M %p")
            else:
                formatted_time = str(appointment_time)

            today_appointments.append({
                "patient": appointment["patient_name"],
                "doctor": appointment["doctor_name"],
                "date": appointment_date.strftime("%d-%b-%Y"),
                "time": formatted_time,
                "status": appointment["status"],
            })

    today_appointments.sort(
        key=lambda record: datetime.strptime(
            f'{record["date"]} {record["time"]}',
            "%d-%b-%Y %I:%M %p",
        )
    )

    return {
        "total_patients": len(patients),
        "total_doctors": len(doctors),
        "today_appointments": len(today_appointments),
        "pending_bills": sum(
            1 for bill in bills
            if bill["payment_status"] == "Pending"
        ),
        "appointments": today_appointments,
    }




# ============================================================
# 3. MAIN APPLICATION WINDOW
# ============================================================


class MainWindow(tk.Tk):
    """Main Tkinter application window."""

    def __init__(self):
        super().__init__()

        self.title(APP_TITLE)
        self.geometry(WINDOW_SIZE)
        self.minsize(MIN_WINDOW_WIDTH, MIN_WINDOW_HEIGHT)
        self.configure(bg=COLORS["background"])

        self.current_page = "Dashboard"
        self.dashboard_data = get_dashboard_data()
        self.sort_directions = {}

        self._configure_styles()
        self._build_layout()
        self.show_dashboard()

    # --------------------------------------------------------
    # Styling
    # --------------------------------------------------------

    def _configure_styles(self):
        """Configure reusable ttk widget styles."""

        style = ttk.Style(self)

        # clam supports more consistent custom styling.
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure(
            "Treeview",
            background=COLORS["white"],
            foreground=COLORS["text"],
            fieldbackground=COLORS["white"],
            rowheight=34,
            font=("Segoe UI", 10),
            borderwidth=0,
        )

        style.configure(
            "Treeview.Heading",
            background="#EAF0F8",
            foreground=COLORS["text"],
            font=("Segoe UI", 10, "bold"),
            padding=(8, 10),
            relief="flat",
        )

        style.map(
            "Treeview",
            background=[("selected", "#DCE8FF")],
            foreground=[("selected", COLORS["text"])],
        )

        style.configure(
            "Primary.TButton",
            font=("Segoe UI", 10, "bold"),
            padding=(12, 8),
            background=COLORS["primary"],
            foreground=COLORS["white"],
        )

        style.map(
            "Primary.TButton",
            background=[
                ("active", COLORS["primary_hover"]),
                ("pressed", COLORS["primary_hover"]),
            ],
            foreground=[("active", COLORS["white"])],
        )

        style.configure(
            "Secondary.TButton",
            font=("Segoe UI", 10),
            padding=(10, 7),
        )

    # --------------------------------------------------------
    # Main layout
    # --------------------------------------------------------

    def _build_layout(self):
        """Build the permanent sidebar, top bar and content area."""

        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)

        # Navigation sidebar
        self.sidebar = tk.Frame(
            self,
            bg=COLORS["sidebar"],
            width=220,
        )
        self.sidebar.grid(row=0, column=0, sticky="ns")
        self.sidebar.grid_propagate(False)

        self._build_sidebar()

        # Main application area
        self.main_area = tk.Frame(
            self,
            bg=COLORS["background"],
        )
        self.main_area.grid(row=0, column=1, sticky="nsew")
        self.main_area.grid_rowconfigure(1, weight=1)
        self.main_area.grid_columnconfigure(0, weight=1)

        # Permanent top bar
        self.topbar = tk.Frame(
            self.main_area,
            bg=COLORS["white"],
            height=76,
            highlightbackground=COLORS["border"],
            highlightthickness=1,
        )
        self.topbar.grid(row=0, column=0, sticky="ew")
        self.topbar.grid_propagate(False)
        self.topbar.grid_columnconfigure(0, weight=1)

        self.page_title = tk.Label(
            self.topbar,
            text="Dashboard",
            bg=COLORS["white"],
            fg=COLORS["text"],
            font=("Segoe UI", 19, "bold"),
        )
        self.page_title.grid(
            row=0, column=0, sticky="w", padx=26, pady=20
        )

        tk.Label(
            self.topbar,
            text="HMS  |  Administration",
            bg=COLORS["white"],
            fg=COLORS["muted"],
            font=("Segoe UI", 10),
        ).grid(row=0, column=1, padx=24)

        # Only this area changes during navigation.
        self.content = tk.Frame(
            self.main_area,
            bg=COLORS["background"],
        )
        self.content.grid(
            row=1, column=0, sticky="nsew", padx=24, pady=22
        )
        self.content.grid_columnconfigure(0, weight=1)
        self.content.grid_rowconfigure(0, weight=1)

    def _build_sidebar(self):
        """Build the application's navigation menu."""

        tk.Label(
            self.sidebar,
            text="HMS",
            bg=COLORS["sidebar"],
            fg=COLORS["white"],
            font=("Segoe UI", 25, "bold"),
        ).pack(anchor="w", padx=24, pady=(25, 0))

        tk.Label(
            self.sidebar,
            text="HOSPITAL MANAGEMENT",
            bg=COLORS["sidebar"],
            fg="#B8C7E8",
            font=("Segoe UI", 8, "bold"),
        ).pack(anchor="w", padx=25, pady=(0, 30))

        tk.Label(
            self.sidebar,
            text="MAIN MENU",
            bg=COLORS["sidebar"],
            fg="#9FB0D5",
            font=("Segoe UI", 9, "bold"),
        ).pack(anchor="w", padx=20, pady=(0, 10))

        self.nav_buttons = {}

        navigation_items = [
            ("Dashboard", "Dashboard"),
            ("Patients", "Patients"),
            ("Doctors", "Doctors"),
            ("Appointments", "Appointments"),
            ("Billing", "Billing"),
            ("Reports", "Reports"),
        ]

        for label, page_name in navigation_items:
            button = tk.Button(
                self.sidebar,
                text=f"   {label}",
                anchor="w",
                relief="flat",
                bd=0,
                cursor="hand2",
                font=("Segoe UI", 11),
                padx=10,
                pady=12,
                bg=COLORS["sidebar"],
                fg=COLORS["white"],
                activebackground=COLORS["sidebar_hover"],
                activeforeground=COLORS["white"],
                command=lambda page=page_name: self.navigate(page),
            )
            button.pack(fill="x", padx=12, pady=3)
            self.nav_buttons[page_name] = button

        tk.Label(
            self.sidebar,
            text="GUI DEMONSTRATION\nMock data only",
            bg=COLORS["sidebar"],
            fg="#B8C7E8",
            justify="left",
            font=("Segoe UI", 9),
        ).pack(side="bottom", anchor="w", padx=22, pady=22)

    # --------------------------------------------------------
    # Navigation
    # --------------------------------------------------------
    def navigate(self, page_name):
        """Navigate between the dashboard and management screens."""

        self.current_page = page_name

        for name, button in self.nav_buttons.items():
            if name == page_name:
                button.configure(
                    bg=COLORS["sidebar_active"],
                    font=("Segoe UI", 11, "bold"),
                )
            else:
                button.configure(
                    bg=COLORS["sidebar"],
                    font=("Segoe UI", 11),
                )

        self.page_title.configure(text=page_name)

        if page_name == "Dashboard":
            self.show_dashboard()
            return

        self._clear_content()

        self.content.grid_rowconfigure(0, weight=1)

        if page_name == "Patients":
            view_class = PatientView
        elif page_name == "Doctors":
            view_class = DoctorView
        elif page_name == "Appointments":
            view_class = AppointmentView
        elif page_name == "Billing":
            view_class = BillingView
        elif page_name == "Reports":
            view_class = ReportsView
        else:
            self.show_placeholder(page_name)
            return

        view_class(self.content).grid(
            row=0, column=0, sticky="nsew"
        )

    def _clear_content(self):
        """Remove all widgets from the main content area."""
        for widget in self.content.winfo_children():
            widget.destroy()


    # --------------------------------------------------------
    # Dashboard
    # --------------------------------------------------------

    def show_dashboard(self):
        """Display summary cards, quick actions and recent appointments."""

        self.current_page = "Dashboard"
        self.page_title.configure(text="Dashboard")
        self._clear_content()

        self.dashboard_data = get_dashboard_data()
        data = self.dashboard_data

        self.content.grid_rowconfigure(0, weight=0)
        self.content.grid_rowconfigure(1, weight=0)
        self.content.grid_rowconfigure(2, weight=1)

        # Welcome section
        welcome = tk.Frame(
            self.content,
            bg=COLORS["background"],
        )
        welcome.grid(row=0, column=0, sticky="ew", pady=(0, 22))
        welcome.grid_columnconfigure(0, weight=1)

        tk.Label(
            welcome,
            text="Welcome to your dashboard",
            bg=COLORS["background"],
            fg=COLORS["text"],
            font=("Segoe UI", 19, "bold"),
        ).grid(row=0, column=0, sticky="w")

        tk.Label(
            welcome,
            text=(
                "A live overview of hospital activities, appointments, "
                "and billing."
            ),
            bg=COLORS["background"],
            fg=COLORS["muted"],
            font=("Segoe UI", 10),
        ).grid(row=1, column=0, sticky="w", pady=(5, 0))

        ttk.Button(
            welcome,
            text="Refresh Dashboard",
            style="Secondary.TButton",
            command=self.refresh_dashboard,
        ).grid(row=0, column=1, rowspan=2, padx=(10, 0))

        # Summary cards
        cards_frame = tk.Frame(
            self.content,
            bg=COLORS["background"],
        )
        cards_frame.grid(row=1, column=0, sticky="ew", pady=(0, 22))

        for column in range(4):
            cards_frame.grid_columnconfigure(column, weight=1, uniform="cards")

        card_details = [
            ("Total Patients", data["total_patients"], "#3156A6"),
            ("Total Doctors", data["total_doctors"], "#0F766E"),
            ("Today's Appointments", data["today_appointments"], "#B45309"),
            ("Pending Bills", data["pending_bills"], "#7C3AED"),
        ]

        for index, (title, value, accent) in enumerate(card_details):
            self._create_summary_card(
                cards_frame, index, title, value, accent
            )

        # Recent appointments section
        appointments_frame = tk.Frame(
            self.content,
            bg=COLORS["white"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
        )
        appointments_frame.grid(
            row=2, column=0, sticky="nsew"
        )
        appointments_frame.grid_columnconfigure(0, weight=1)
        appointments_frame.grid_rowconfigure(1, weight=1)

        section_header = tk.Frame(
            appointments_frame,
            bg=COLORS["white"],
        )
        section_header.grid(
            row=0, column=0, sticky="ew", padx=18, pady=16
        )
        section_header.grid_columnconfigure(0, weight=1)

        tk.Label(
            section_header,
            text="Recent Appointments",
            bg=COLORS["white"],
            fg=COLORS["text"],
            font=("Segoe UI", 13, "bold"),
        ).grid(row=0, column=0, sticky="w")

        # Search field for the displayed mock appointment records.
        search_frame = tk.Frame(
            section_header,
            bg=COLORS["white"],
        )
        search_frame.grid(row=0, column=1, sticky="e")

        self.appointment_search = tk.StringVar()

        search_entry = ttk.Entry(
            search_frame,
            textvariable=self.appointment_search,
            width=23,
        )
        search_entry.pack(side="left", padx=(0, 6))
        search_entry.bind(
            "<Return>",
            lambda event: self.filter_appointments(),
        )

        ttk.Button(
            search_frame,
            text="Search",
            style="Secondary.TButton",
            command=self.filter_appointments,
        ).pack(side="left")

        ttk.Button(
            search_frame,
            text="Clear",
            style="Secondary.TButton",
            command=self.clear_appointment_search,
        ).pack(side="left", padx=(6, 0))

        table_frame = tk.Frame(
            appointments_frame,
            bg=COLORS["white"],
        )
        table_frame.grid(
            row=1, column=0, sticky="nsew", padx=18, pady=(0, 18)
        )
        table_frame.grid_columnconfigure(0, weight=1)
        table_frame.grid_rowconfigure(0, weight=1)

        columns = ("patient", "doctor", "date", "time", "status")

        self.appointment_table = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            selectmode="browse",
        )

        headings = {
            "patient": "Patient",
            "doctor": "Doctor",
            "date": "Date",
            "time": "Time",
            "status": "Status",
        }

        widths = {
            "patient": 160,
            "doctor": 160,
            "date": 115,
            "time": 95,
            "status": 105,
        }

        for column in columns:
            self.appointment_table.heading(
                column,
                text=headings[column],
                command=lambda col=column: self.sort_appointments(col),
            )
            self.appointment_table.column(
                column,
                width=widths[column],
                minwidth=75,
                anchor="w",
                stretch=True,
            )

        scrollbar = ttk.Scrollbar(
            table_frame,
            orient="vertical",
            command=self.appointment_table.yview,
        )
        self.appointment_table.configure(
            yscrollcommand=scrollbar.set
        )

        self.appointment_table.grid(
            row=0, column=0, sticky="nsew"
        )
        scrollbar.grid(row=0, column=1, sticky="ns")

        self.appointment_table.tag_configure(
            "Completed", foreground=COLORS["success"]
        )
        self.appointment_table.tag_configure(
            "Scheduled", foreground=COLORS["primary"]
        )
        self.appointment_table.tag_configure(
            "Cancelled", foreground=COLORS["danger"]
        )

        self._populate_appointment_table(
            data["appointments"]
        )

    def _create_summary_card(
        self, parent, column, title, value, accent
    ):
        """Create one reusable dashboard summary card."""

        card = tk.Frame(
            parent,
            bg=COLORS["white"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
        )
        card.grid(
            row=0,
            column=column,
            sticky="nsew",
            padx=(0 if column == 0 else 7, 7),
        )

        tk.Frame(
            card,
            bg=accent,
            height=4,
        ).pack(fill="x")

        tk.Label(
            card,
            text=title,
            bg=COLORS["white"],
            fg=COLORS["muted"],
            font=("Segoe UI", 10),
            wraplength=180,
            justify="left",
        ).pack(anchor="w", padx=15, pady=(15, 5))

        tk.Label(
            card,
            text=str(value),
            bg=COLORS["white"],
            fg=COLORS["text"],
            font=("Segoe UI", 24, "bold"),
        ).pack(anchor="w", padx=15, pady=(0, 16))

    def _populate_appointment_table(self, records):
        """Replace the appointment table contents with given records."""

        self.appointment_table.delete(
            *self.appointment_table.get_children()
        )

        for record in records:
            self.appointment_table.insert(
                "",
                "end",
                values=(
                    record["patient"],
                    record["doctor"],
                    record["date"],
                    record["time"],
                    record["status"],
                ),
                tags=(record["status"],),
            )

    # --------------------------------------------------------
    # Search, sorting and refresh
    # --------------------------------------------------------

    def filter_appointments(self):
        """Filter displayed sample appointments by any column."""

        query = self.appointment_search.get().strip().casefold()

        records = self.dashboard_data["appointments"]

        if query:
            records = [
                record
                for record in records
                if any(
                    query in str(value).casefold()
                    for value in record.values()
                )
            ]

        self._populate_appointment_table(records)

    def clear_appointment_search(self):
        """Clear the search box and show every sample appointment."""

        self.appointment_search.set("")
        self.filter_appointments()

    def sort_appointments(self, column):
        """Sort the displayed appointment rows by a selected column."""

        rows = [
            (
                self.appointment_table.set(item, column),
                item,
            )
            for item in self.appointment_table.get_children("")
        ]

        reverse = self.sort_directions.get(column, False)

        rows.sort(
            key=lambda row: row[0].casefold(),
            reverse=reverse,
        )

        for position, (_, item) in enumerate(rows):
            self.appointment_table.move(item, "", position)

        self.sort_directions[column] = not reverse

    def refresh_dashboard(self):
        """Reload live dashboard data from the database."""

        self.appointment_search.set("")
        self.show_dashboard()

    # --------------------------------------------------------
    # Placeholder pages
    # --------------------------------------------------------

    def show_placeholder(self, page_name):
        """
        Display an explicit placeholder until the relevant view exists.

        Real record management is not implemented by this method.
        """

        self._clear_content()

        self.content.grid_rowconfigure(0, weight=1)
        self.content.grid_rowconfigure(1, weight=0)
        self.content.grid_rowconfigure(2, weight=0)

        placeholder = tk.Frame(
            self.content,
            bg=COLORS["white"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
        )
        placeholder.grid(
            row=0, column=0, sticky="nsew"
        )

        placeholder.grid_columnconfigure(0, weight=1)

        tk.Label(
            placeholder,
            text=page_name,
            bg=COLORS["white"],
            fg=COLORS["text"],
            font=("Segoe UI", 23, "bold"),
        ).grid(row=0, column=0, pady=(100, 12))

        tk.Label(
            placeholder,
            text="This screen is not implemented yet.",
            bg=COLORS["white"],
            fg=COLORS["muted"],
            font=("Segoe UI", 12),
        ).grid(row=1, column=0, pady=5)

        tk.Label(
            placeholder,
            text=(
                "This is a temporary GUI placeholder. "
                "No records are added, changed or deleted here."
            ),
            bg=COLORS["white"],
            fg=COLORS["muted"],
            font=("Segoe UI", 10),
            wraplength=480,
            justify="center",
        ).grid(row=2, column=0, pady=(5, 20), padx=20)

        ttk.Button(
            placeholder,
            text="Return to Dashboard",
            style="Primary.TButton",
            command=lambda: self.navigate("Dashboard"),
        ).grid(row=3, column=0, pady=(0, 100))

    # --------------------------------------------------------
    # Application startup
    # --------------------------------------------------------


def main():
    """Create the single Tk root and start the application."""

    app = MainWindow()
    app.mainloop()


if __name__ == "__main__":
    main()
