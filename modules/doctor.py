
from decimal import Decimal, InvalidOperation

from modules.database import get_connection


def _validate_doctor(
    full_name,
    specialization,
    phone,
    consultation_fee,
    email=None,
    available=True,
):
    """Validate doctor details before database operations."""

    if not isinstance(full_name, str) or not full_name.strip():
        raise ValueError("Doctor name cannot be empty.")

    if not isinstance(specialization, str) or not specialization.strip():
        raise ValueError("Specialization cannot be empty.")

    if not isinstance(phone, str) or not phone.strip():
        raise ValueError("Phone number cannot be empty.")

    if email is not None and not isinstance(email, str):
        raise ValueError("Email must be text.")

    if not isinstance(available, bool):
        raise ValueError("Availability must be True or False.")

    try:
        fee = Decimal(str(consultation_fee))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError("Consultation fee must be a valid number.")

    if not fee.is_finite() or fee < 0:
        raise ValueError("Consultation fee must be non-negative.")

    if fee.as_tuple().exponent < -2:
        raise ValueError("Consultation fee cannot have more than 2 decimal places.")

    if fee > Decimal("99999999.99"):
        raise ValueError("Consultation fee is too large.")

    return fee


def add_doctor(
    full_name,
    specialization,
    phone,
    consultation_fee,
    email=None,
    available=True,
):
    """Add a doctor to the database and return the new doctor ID."""

    fee = _validate_doctor(
        full_name,
        specialization,
        phone,
        consultation_fee,
        email,
        available,
    )

    connection = get_connection()

    try:
        cursor = connection.cursor()

        query = """
            INSERT INTO doctors
                (full_name, specialization, phone, email,
                 consultation_fee, available)
            VALUES (%s, %s, %s, %s, %s, %s)
        """

        values = (
            full_name.strip(),
            specialization.strip(),
            phone.strip(),
            email.strip() if email and email.strip() else None,
            fee,
            available,
        )

        cursor.execute(query, values)
        connection.commit()

        return cursor.lastrowid

    except Exception:
        connection.rollback()
        raise

    finally:
        if connection.is_connected():
            connection.close()

def get_all_doctors():
    """Return all doctors ordered by doctor ID."""

    connection = get_connection()

    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute("""
            SELECT doctor_id, full_name, specialization, phone, email,
                   consultation_fee, available, created_at
            FROM doctors
            ORDER BY doctor_id
        """)

        return cursor.fetchall()

    finally:
        if connection.is_connected():
            connection.close()


def get_doctor_by_id(doctor_id):
    """Return one doctor's details, or None if not found."""

    if (
        not isinstance(doctor_id, int)
        or isinstance(doctor_id, bool)
        or doctor_id <= 0
    ):
        raise ValueError("Doctor ID must be a positive integer.")

    connection = get_connection()

    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute("""
            SELECT doctor_id, full_name, specialization, phone, email,
                   consultation_fee, available, created_at
            FROM doctors
            WHERE doctor_id = %s
        """, (doctor_id,))

        return cursor.fetchone()

    finally:
        if connection.is_connected():
            connection.close()

def update_doctor(
    doctor_id,
    full_name,
    specialization,
    phone,
    consultation_fee,
    email=None,
    available=True,
):
    """Update an existing doctor's details."""

    if (
        not isinstance(doctor_id, int)
        or isinstance(doctor_id, bool)
        or doctor_id <= 0
    ):
        raise ValueError("Doctor ID must be a positive integer.")

    fee = _validate_doctor(
        full_name,
        specialization,
        phone,
        consultation_fee,
        email,
        available,
    )

    connection = get_connection()

    try:
        cursor = connection.cursor()

        query = """
            UPDATE doctors
            SET full_name = %s,
                specialization = %s,
                phone = %s,
                email = %s,
                consultation_fee = %s,
                available = %s
            WHERE doctor_id = %s
        """

        values = (
            full_name.strip(),
            specialization.strip(),
            phone.strip(),
            email.strip() if email and email.strip() else None,
            fee,
            available,
            doctor_id,
        )

        cursor.execute(query, values)
        updated = cursor.rowcount > 0

        if updated:
            connection.commit()

        return updated

    except Exception:
        connection.rollback()
        raise

    finally:
        if connection.is_connected():
            connection.close()

def delete_doctor(doctor_id):
    """Delete a doctor if no related records prevent deletion."""

    if (
        not isinstance(doctor_id, int)
        or isinstance(doctor_id, bool)
        or doctor_id <= 0
    ):
        raise ValueError("Doctor ID must be a positive integer.")

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            "DELETE FROM doctors WHERE doctor_id = %s",
            (doctor_id,),
        )

        deleted = cursor.rowcount > 0

        if deleted:
            connection.commit()

        return deleted

    except Exception:
        connection.rollback()
        raise

    finally:
        if connection.is_connected():
            connection.close()
