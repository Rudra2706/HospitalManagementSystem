from modules.database import get_connection
from datetime import date, datetime, time


def _validate_appointment(patient_id, doctor_id, appointment_date, appointment_time, reason=None):
    """Validate appointment details before database operations."""

    # IDs must be positive integers; bool is deliberately rejected.
    for field_name, value in (
        ("patient_id", patient_id),
        ("doctor_id", doctor_id),
    ):
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
            raise ValueError(f"{field_name} must be a positive integer.")

    # Accept date objects or ISO-format date strings (YYYY-MM-DD).
    if isinstance(appointment_date, datetime):
        raise ValueError("appointment_date must be a date, not a datetime.")

    if isinstance(appointment_date, str):
        try:
            appointment_date = date.fromisoformat(appointment_date)
        except ValueError:
            raise ValueError("appointment_date must use YYYY-MM-DD format.") from None

    if not isinstance(appointment_date, date):
        raise ValueError("appointment_date must be a date or YYYY-MM-DD string.")

    # Accept time objects or ISO-format time strings (HH:MM or HH:MM:SS).
    if isinstance(appointment_time, str):
        try:
            appointment_time = time.fromisoformat(appointment_time)
        except ValueError:
            raise ValueError("appointment_time must use HH:MM or HH:MM:SS format.") from None

    if not isinstance(appointment_time, time):
        raise ValueError("appointment_time must be a time or valid time string.")

    if appointment_time.tzinfo is not None:
        raise ValueError("appointment_time must not include a timezone.")

    if appointment_time.second != 0 or appointment_time.microsecond != 0:
        raise ValueError("appointment_time must be specified to the minute.")

    if appointment_date < date.today():
        raise ValueError("Appointments cannot be scheduled in the past.")

    if appointment_date == date.today() and appointment_time <= datetime.now().time().replace(
        second=0, microsecond=0
    ):
        raise ValueError("Appointments must be scheduled for a future time.")

    if reason is not None:
        if not isinstance(reason, str):
            raise ValueError("reason must be a string or None.")
        reason = reason.strip()
        if not reason:
            reason = None
        elif len(reason) > 500:
            raise ValueError("reason cannot exceed 500 characters.")

    return patient_id, doctor_id, appointment_date, appointment_time, reason
def _appointment_conflict_exists(cursor, patient_id, doctor_id,
                                 appointment_date, appointment_time,
                                 exclude_appointment_id=None):
    """Check whether a scheduled appointment conflicts with this slot."""

    query = """
        SELECT appointment_id
        FROM appointments
        WHERE status = 'Scheduled'
          AND appointment_date = %s
          AND appointment_time = %s
          AND (patient_id = %s OR doctor_id = %s)
    """
    params = [
        appointment_date,
        appointment_time,
        patient_id,
        doctor_id,
    ]

    if exclude_appointment_id is not None:
        query += " AND appointment_id != %s"
        params.append(exclude_appointment_id)

    query += " LIMIT 1"

    cursor.execute(query, tuple(params))
    return cursor.fetchone() is not None


def _patient_exists(cursor, patient_id):
    cursor.execute(
        "SELECT patient_id FROM patients WHERE patient_id = %s",
        (patient_id,),
    )
    return cursor.fetchone() is not None


def _doctor_is_available(cursor, doctor_id):
    cursor.execute(
        "SELECT doctor_id FROM doctors WHERE doctor_id = %s AND available = TRUE",
        (doctor_id,),
    )
    return cursor.fetchone() is not None

def add_appointment(patient_id, doctor_id, appointment_date,
                   appointment_time, reason=None):
    """Create an appointment if the patient and doctor are valid and the slot is free."""

    patient_id, doctor_id, appointment_date, appointment_time, reason = (
        _validate_appointment(
            patient_id, doctor_id, appointment_date,
            appointment_time, reason
        )
    )

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        if not _patient_exists(cursor, patient_id):
            raise ValueError(f"Patient with ID {patient_id} does not exist.")

        if not _doctor_is_available(cursor, doctor_id):
            raise ValueError(
                f"Doctor with ID {doctor_id} does not exist or is unavailable."
            )

        if _appointment_conflict_exists(
            cursor, patient_id, doctor_id,
            appointment_date, appointment_time
        ):
            raise ValueError(
                "The patient or doctor already has a scheduled appointment "
                "at this date and time."
            )

        cursor.execute(
            """
            INSERT INTO appointments
                (patient_id, doctor_id, appointment_date,
                 appointment_time, reason, status)
            VALUES (%s, %s, %s, %s, %s, 'Scheduled')
            """,
            (
                patient_id,
                doctor_id,
                appointment_date,
                appointment_time,
                reason,
            ),
        )

        connection.commit()
        return cursor.lastrowid

    except Exception:
        if connection is not None:
            connection.rollback()
        raise

    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None:
            connection.close()

def get_all_appointments():
    """Return all appointments with their patient and doctor names."""

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT
                a.appointment_id,
                a.patient_id,
                p.full_name AS patient_name,
                a.doctor_id,
                d.full_name AS doctor_name,
                a.appointment_date,
                a.appointment_time,
                a.reason,
                a.status,
                a.created_at
            FROM appointments AS a
            JOIN patients AS p ON a.patient_id = p.patient_id
            JOIN doctors AS d ON a.doctor_id = d.doctor_id
            ORDER BY a.appointment_date, a.appointment_time
            """
        )

        return cursor.fetchall()

    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None:
            connection.close()


def get_appointment_by_id(appointment_id):
    """Return one appointment by ID, or None if it doesn't exist."""

    if (
        isinstance(appointment_id, bool)
        or not isinstance(appointment_id, int)
        or appointment_id <= 0
    ):
        raise ValueError("appointment_id must be a positive integer.")

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT
                a.appointment_id,
                a.patient_id,
                p.full_name AS patient_name,
                a.doctor_id,
                d.full_name AS doctor_name,
                a.appointment_date,
                a.appointment_time,
                a.reason,
                a.status,
                a.created_at
            FROM appointments AS a
            JOIN patients AS p ON a.patient_id = p.patient_id
            JOIN doctors AS d ON a.doctor_id = d.doctor_id
            WHERE a.appointment_id = %s
            """,
            (appointment_id,),
        )

        return cursor.fetchone()

    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None:
            connection.close()

def get_all_appointments():
    """Return all appointments with their patient and doctor names."""

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT
                a.appointment_id,
                a.patient_id,
                p.full_name AS patient_name,
                a.doctor_id,
                d.full_name AS doctor_name,
                a.appointment_date,
                a.appointment_time,
                a.reason,
                a.status,
                a.created_at
            FROM appointments AS a
            JOIN patients AS p ON a.patient_id = p.patient_id
            JOIN doctors AS d ON a.doctor_id = d.doctor_id
            ORDER BY a.appointment_date, a.appointment_time
            """
        )

        return cursor.fetchall()

    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None:
            connection.close()


def get_appointment_by_id(appointment_id):
    """Return one appointment by ID, or None if it doesn't exist."""

    if (
        isinstance(appointment_id, bool)
        or not isinstance(appointment_id, int)
        or appointment_id <= 0
    ):
        raise ValueError("appointment_id must be a positive integer.")

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT
                a.appointment_id,
                a.patient_id,
                p.full_name AS patient_name,
                a.doctor_id,
                d.full_name AS doctor_name,
                a.appointment_date,
                a.appointment_time,
                a.reason,
                a.status,
                a.created_at
            FROM appointments AS a
            JOIN patients AS p ON a.patient_id = p.patient_id
            JOIN doctors AS d ON a.doctor_id = d.doctor_id
            WHERE a.appointment_id = %s
            """,
            (appointment_id,),
        )

        return cursor.fetchone()

    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None:
            connection.close()

def update_appointment_status(appointment_id, new_status):
    """Update a scheduled appointment to Completed or Cancelled."""

    if (
        isinstance(appointment_id, bool)
        or not isinstance(appointment_id, int)
        or appointment_id <= 0
    ):
        raise ValueError("appointment_id must be a positive integer.")

    allowed_statuses = {"Completed", "Cancelled"}

    if not isinstance(new_status, str) or new_status not in allowed_statuses:
        raise ValueError(
            "new_status must be 'Completed' or 'Cancelled'."
        )

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute(
            """
            UPDATE appointments
            SET status = %s
            WHERE appointment_id = %s
              AND status = 'Scheduled'
            """,
            (new_status, appointment_id),
        )

        updated = cursor.rowcount == 1
        connection.commit()
        return updated

    except Exception:
        if connection is not None:
            connection.rollback()
        raise

    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None:
            connection.close()
