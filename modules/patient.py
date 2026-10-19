
from modules.database import get_connection


def add_patient(full_name, age, gender, phone, address=None, blood_group=None):
    """Add a new patient to the database."""

    if not full_name or not full_name.strip():
        raise ValueError("Patient name cannot be empty.")

    if not isinstance(age, int) or isinstance(age, bool) or age < 0 or age > 130:
        raise ValueError("Age must be a whole number between 0 and 130.")

    if not gender or not gender.strip():
        raise ValueError("Gender cannot be empty.")

    if not phone or not phone.strip():
        raise ValueError("Phone number cannot be empty.")

    connection = get_connection()

    try:
        cursor = connection.cursor()

        query = """
            INSERT INTO patients
                (full_name, age, gender, phone, address, blood_group)
            VALUES (%s, %s, %s, %s, %s, %s)
        """

        values = (
            full_name.strip(),
            age,
            gender.strip(),
            phone.strip(),
            address.strip() if address and address.strip() else None,
            blood_group.strip() if blood_group and blood_group.strip() else None,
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

def get_all_patients():
    """Return all patients ordered by patient ID."""
    connection = get_connection()

    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute("""
            SELECT patient_id, full_name, age, gender, phone,
                   address, blood_group, created_at
            FROM patients
            ORDER BY patient_id
        """)

        return cursor.fetchall()

    finally:
        if connection.is_connected():
            connection.close()


def get_patient_by_id(patient_id):
    """Return one patient's details, or None if not found."""

    if (
        not isinstance(patient_id, int)
        or isinstance(patient_id, bool)
        or patient_id <= 0
    ):
        raise ValueError("Patient ID must be a positive integer.")

    connection = get_connection()

    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute("""
            SELECT patient_id, full_name, age, gender, phone,
                   address, blood_group, created_at
            FROM patients
            WHERE patient_id = %s
        """, (patient_id,))

        return cursor.fetchone()

    finally:
        if connection.is_connected():
            connection.close()


def update_patient(
    patient_id,
    full_name,
    age,
    gender,
    phone,
    address=None,
    blood_group=None
):
    """Update an existing patient's details."""

    if (
        not isinstance(patient_id, int)
        or isinstance(patient_id, bool)
        or patient_id <= 0
    ):
        raise ValueError("Patient ID must be a positive integer.")

    if not full_name or not full_name.strip():
        raise ValueError("Patient name cannot be empty.")

    if not isinstance(age, int) or isinstance(age, bool) or age < 0 or age > 130:
        raise ValueError("Age must be a whole number between 0 and 130.")

    if not gender or not gender.strip():
        raise ValueError("Gender cannot be empty.")

    if not phone or not phone.strip():
        raise ValueError("Phone number cannot be empty.")

    connection = get_connection()

    try:
        cursor = connection.cursor()

        query = """
            UPDATE patients
            SET full_name = %s,
                age = %s,
                gender = %s,
                phone = %s,
                address = %s,
                blood_group = %s
            WHERE patient_id = %s
        """

        values = (
            full_name.strip(),
            age,
            gender.strip(),
            phone.strip(),
            address.strip() if address and address.strip() else None,
            blood_group.strip() if blood_group and blood_group.strip() else None,
            patient_id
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

def delete_patient(patient_id):
    """Delete a patient if no related records prevent deletion."""

    if (
        not isinstance(patient_id, int)
        or isinstance(patient_id, bool)
        or patient_id <= 0
    ):
        raise ValueError("Patient ID must be a positive integer.")

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            "DELETE FROM patients WHERE patient_id = %s",
            (patient_id,)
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
