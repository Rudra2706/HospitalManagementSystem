import csv
import os
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

from modules.database import get_connection


DEFAULT_EXPORT_DIR = Path("reports") / "exports"


def _format_csv_value(value):
    """Convert database values into CSV-friendly values."""

    if isinstance(value, (date, datetime)):
        return value.isoformat()

    if isinstance(value, Decimal):
        return str(value)

    return value
def export_to_csv(rows, fieldnames, filename, output_dir=DEFAULT_EXPORT_DIR):
    """Export dictionaries to a CSV file and return the file path."""

    if not isinstance(filename, str) or not filename.strip():
        raise ValueError("filename must be a non-empty string.")

    if Path(filename).name != filename or filename in {".", ".."}:
        raise ValueError("filename must not contain a directory path.")

    if not filename.lower().endswith(".csv"):
        filename += ".csv"

    if not fieldnames or not all(
        isinstance(field, str) and field.strip()
        for field in fieldnames
    ):
        raise ValueError("fieldnames must contain non-empty strings.")

    if len(set(fieldnames)) != len(fieldnames):
        raise ValueError("fieldnames must not contain duplicates.")

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    file_path = output_dir / filename

    with file_path.open("w", newline="", encoding="utf-8-sig") as csv_file:
        writer = csv.DictWriter(
            csv_file,
            fieldnames=fieldnames,
            extrasaction="ignore",
        )
        writer.writeheader()

        for row in rows:
            if not isinstance(row, dict):
                raise ValueError("Each row must be a dictionary.")

            formatted_row = {
                field: _format_csv_value(row.get(field, ""))
                for field in fieldnames
            }
            writer.writerow(formatted_row)

    return file_path
def get_appointment_report(start_date=None, end_date=None):
    """Return appointment records, optionally filtered by date range."""

    if start_date is not None and not isinstance(start_date, date):
        raise ValueError("start_date must be a date.")

    if end_date is not None and not isinstance(end_date, date):
        raise ValueError("end_date must be a date.")

    if start_date is not None and end_date is not None:
        if start_date > end_date:
            raise ValueError("start_date cannot be after end_date.")

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        query = """
            SELECT
                a.appointment_id,
                a.appointment_date,
                a.appointment_time,
                a.status,
                a.reason,
                p.patient_id,
                p.full_name AS patient_name,
                d.doctor_id,
                d.full_name AS doctor_name,
                d.specialization
            FROM appointments a
            JOIN patients p ON a.patient_id = p.patient_id
            JOIN doctors d ON a.doctor_id = d.doctor_id
            WHERE 1 = 1
        """
        params = []

        if start_date is not None:
            query += " AND a.appointment_date >= %s"
            params.append(start_date)

        if end_date is not None:
            query += " AND a.appointment_date <= %s"
            params.append(end_date)

        query += " ORDER BY a.appointment_date, a.appointment_time"

        cursor.execute(query, tuple(params))
        return cursor.fetchall()

    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None:
            connection.close()
def get_billing_report(start_date=None, end_date=None):
    """Return bill records with patient, doctor, and appointment details."""

    if start_date is not None and not isinstance(start_date, date):
        raise ValueError("start_date must be a date.")

    if end_date is not None and not isinstance(end_date, date):
        raise ValueError("end_date must be a date.")

    if start_date is not None and end_date is not None:
        if start_date > end_date:
            raise ValueError("start_date cannot be after end_date.")

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        query = """
            SELECT
                b.bill_id,
                b.appointment_id,
                p.patient_id,
                p.full_name AS patient_name,
                d.doctor_id,
                d.full_name AS doctor_name,
                a.appointment_date,
                b.consultation_fee,
                b.medication_charges,
                b.other_charges,
                b.total_amount,
                b.payment_status,
                b.payment_method,
                b.bill_date
            FROM bills b
            JOIN appointments a ON b.appointment_id = a.appointment_id
            JOIN patients p ON a.patient_id = p.patient_id
            JOIN doctors d ON a.doctor_id = d.doctor_id
            WHERE 1 = 1
        """
        params = []

        if start_date is not None:
            query += " AND b.bill_date >= %s"
            params.append(datetime.combine(start_date, datetime.min.time()))

        if end_date is not None:
            query += " AND b.bill_date < %s"
            params.append(
                datetime.combine(
                    date.fromordinal(end_date.toordinal() + 1),
                    datetime.min.time(),
                )
            )

        query += " ORDER BY b.bill_date, b.bill_id"

        cursor.execute(query, tuple(params))
        return cursor.fetchall()

    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None:
            connection.close()
def get_payment_summary():
    """Summarize bill counts and amounts by payment status."""

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT
                payment_status,
                COUNT(*) AS bill_count,
                COALESCE(SUM(total_amount), 0.00) AS total_amount
            FROM bills
            GROUP BY payment_status
            ORDER BY payment_status
            """
        )

        return cursor.fetchall()

    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None:
            connection.close()
def _format_csv_value(value):
    """Convert database values into CSV-friendly, safer text values."""

    if isinstance(value, (date, datetime)):
        return value.isoformat()

    if isinstance(value, Decimal):
        return str(value)

    if isinstance(value, str):
        # Prevent spreadsheet formula execution for untrusted text.
        stripped = value.lstrip(" \t\r\n")
        if stripped.startswith(("=", "+", "-", "@")):
            return "'" + value

    return value
def get_patient_report():
    """Return patient records for reporting and CSV export."""

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT
                p.patient_id,
                p.full_name,
                p.age,
                p.gender,
                p.phone,
                p.address,
                p.blood_group,
                p.created_at,
                COUNT(a.appointment_id) AS appointment_count
            FROM patients p
            LEFT JOIN appointments a
                ON p.patient_id = a.patient_id
            GROUP BY
                p.patient_id,
                p.full_name,
                p.age,
                p.gender,
                p.phone,
                p.address,
                p.blood_group,
                p.created_at
            ORDER BY p.patient_id
            """
        )

        return cursor.fetchall()

    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None:
            connection.close()
def get_doctor_report():
    """Return doctor records with appointment counts."""

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT
                d.doctor_id,
                d.full_name,
                d.specialization,
                d.phone,
                d.email,
                d.consultation_fee,
                d.available,
                COUNT(a.appointment_id) AS appointment_count
            FROM doctors d
            LEFT JOIN appointments a
                ON d.doctor_id = a.doctor_id
            GROUP BY
                d.doctor_id,
                d.full_name,
                d.specialization,
                d.phone,
                d.email,
                d.consultation_fee,
                d.available
            ORDER BY d.doctor_id
            """
        )

        return cursor.fetchall()

    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None:
            connection.close()