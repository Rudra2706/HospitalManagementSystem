# Hospital Management System

A Class 12 CBSE Computer Science project built using Python, MySQL, and Tkinter. The application provides a graphical interface for managing patients, doctors, appointments, billing, and reports.

## Features

- **Patient management:** Add, view, search, sort, update, and delete patient records.
- **Doctor management:** Maintain doctor details, specializations, consultation fees, and availability.
- **Appointment scheduling:** Select patients and doctors, validate appointment dates and times, and prevent scheduling conflicts.
- **Appointment status management:** Mark scheduled appointments as completed or cancelled.
- **Billing:** Create bills, calculate totals, track payment status, and record payment methods.
- **Search and sorting:** Search patient and doctor records and sort results.
- **Reports:** Generate patient, doctor, appointment, billing, and payment-summary reports.
- **CSV export:** Export report data, including column headers when a report has no records.
- **Tkinter GUI:** Navigate the system through dedicated screens and view dashboard statistics.
- **Validation and database integrity:** Validate inputs, use parameterized SQL queries, manage transactions, and enforce foreign-key relationships.

## Technologies Used

- Python 3.12
- MySQL Server 8.0
- Tkinter
- `mysql-connector-python`
- `python-dotenv`
- Git and GitHub
- Python `unittest`

## Project Structure

```text
HospitalManagementSystem/
├── gui/                         # Tkinter interface
├── modules/                     # Database and application logic
├── reports/                     # Report generation and CSV export
├── sql/
│   └── schema.sql               # Database and table definitions
├── tests/                       # Automated tests
├── .env                         # Local database settings; create locally
├── .gitignore
├── requirements.txt
└── README.md
```

## Prerequisites

Install the following:

- Python 3.12 or a compatible version
- MySQL Server 8.0 or a compatible version
- Git
- Visual Studio Code or another Python editor

## Installation

### 1. Get the project

Clone the repository and enter the project directory:

```powershell
git clone https://github.com/Rudra2706/HospitalManagementSystem.git
cd HospitalManagementSystem
```

### 2. Create and activate a virtual environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, you can use `.venv\Scripts\python.exe` directly.

### 3. Install dependencies

```powershell
python -m pip install -r requirements.txt
```

### 4. Create the database and tables

1. Start the MySQL server.
2. Open MySQL Workbench and connect to your MySQL instance.
3. Open `sql/schema.sql` from the project directory.
4. Execute the script. It creates the `hospital_management` database and the four required tables: `patients`, `doctors`, `appointments`, and `bills`.

The schema uses foreign keys to connect appointments to patients and doctors, and bills to appointments.

### 5. Configure the database connection

Create a local `.env` file in the project root. Add the following settings, replacing the example username and password with your own MySQL credentials:

```dotenv
DB_HOST=localhost
DB_PORT=3306
DB_USER=your_mysql_username
DB_PASSWORD=your_mysql_password
DB_NAME=hospital_management
```

Keep your actual credentials private. **Never commit `.env` to Git or publish its contents.**

## Running the Application

Make sure MySQL is running, the database has been created, and `.env` is configured. From the project root, run:

```powershell
python -m gui.main_window
```

## Running Tests

Run the automated test suite from the project root:

```powershell
python -m unittest discover -s tests -v
```

The test suite passed **158 tests** in the development environment.

## Reports and CSV Export

Open the **Reports** section in the application to generate patient, doctor, appointment, billing, and payment-summary reports. Appointment and billing reports support date-range filters. Report data can be exported as CSV files.

## Version Control

The project is maintained using Git and GitHub.

**Repository:** https://github.com/Rudra2706/HospitalManagementSystem

## Project Status

The database-backed Tkinter interface, core management workflows, billing, reports, and CSV export have been implemented and tested. Remaining work includes final requirement verification, documentation review, and any approved optional usability improvements.