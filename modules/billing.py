
from decimal import Decimal, InvalidOperation

from modules.database import get_connection


MAX_CHARGE = Decimal("99999999.99")
VALID_PAYMENT_METHODS = {"Cash", "Card", "UPI", "Other"}


def _validate_charge(value, field_name):
    """Convert a valid nonnegative charge to Decimal with two decimal places."""

    if isinstance(value, bool):
        raise ValueError(f"{field_name} must be a nonnegative amount.")

    try:
        amount = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError(
            f"{field_name} must be a valid numeric amount."
        ) from None

    if not amount.is_finite() or amount < 0:
        raise ValueError(f"{field_name} must be a nonnegative amount.")

    if amount > MAX_CHARGE:
        raise ValueError(f"{field_name} exceeds the maximum allowed amount.")

    if amount != amount.quantize(Decimal("0.01")):
        raise ValueError(f"{field_name} cannot have more than two decimal places.")

    return amount.quantize(Decimal("0.01"))


def _validate_payment_method(payment_method):
    if payment_method is not None:
        if (
            not isinstance(payment_method, str)
            or payment_method not in VALID_PAYMENT_METHODS
        ):
            raise ValueError(
                "payment_method must be Cash, Card, UPI, Other, or None."
            )

    return payment_method


def _calculate_total(consultation_fee, medication_charges, other_charges):
    """Validate charges and calculate their total accurately."""

    consultation_fee = _validate_charge(
        consultation_fee, "consultation_fee"
    )
    medication_charges = _validate_charge(
        medication_charges, "medication_charges"
    )
    other_charges = _validate_charge(other_charges, "other_charges")

    total = consultation_fee + medication_charges + other_charges

    if total > MAX_CHARGE:
        raise ValueError("The total amount exceeds the maximum allowed amount.")

    return consultation_fee, medication_charges, other_charges, total


def create_bill(
    appointment_id,
    consultation_fee,
    medication_charges=0,
    other_charges=0,
    payment_method=None,
):
    """Create a pending bill for an existing appointment."""

    if (
        isinstance(appointment_id, bool)
        or not isinstance(appointment_id, int)
        or appointment_id <= 0
    ):
        raise ValueError("appointment_id must be a positive integer.")

    (
        consultation_fee,
        medication_charges,
        other_charges,
        total_amount,
    ) = _calculate_total(
        consultation_fee, medication_charges, other_charges
    )

    payment_method = _validate_payment_method(payment_method)

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute(
            "SELECT appointment_id FROM appointments WHERE appointment_id = %s",
            (appointment_id,),
        )

        if cursor.fetchone() is None:
            raise ValueError(
                f"Appointment with ID {appointment_id} does not exist."
            )

        cursor.execute(
            """
            INSERT INTO bills (
                appointment_id,
                consultation_fee,
                medication_charges,
                other_charges,
                total_amount,
                payment_status,
                payment_method
            )
            VALUES (%s, %s, %s, %s, %s, 'Pending', %s)
            """,
            (
                appointment_id,
                consultation_fee,
                medication_charges,
                other_charges,
                total_amount,
                payment_method,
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
def get_all_bills():
    """Return all bills with their associated appointment and patient details."""

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT
                b.bill_id,
                b.appointment_id,
                p.full_name AS patient_name,
                d.full_name AS doctor_name,
                a.appointment_date,
                a.appointment_time,
                b.consultation_fee,
                b.medication_charges,
                b.other_charges,
                b.total_amount,
                b.payment_status,
                b.payment_method,
                b.bill_date
            FROM bills b
            JOIN appointments a
                ON b.appointment_id = a.appointment_id
            JOIN patients p
                ON a.patient_id = p.patient_id
            JOIN doctors d
                ON a.doctor_id = d.doctor_id
            ORDER BY b.bill_id
            """
        )

        return cursor.fetchall()

    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None:
            connection.close()


def get_bill_by_id(bill_id):
    """Return one bill by ID, or None if it does not exist."""

    if (
        isinstance(bill_id, bool)
        or not isinstance(bill_id, int)
        or bill_id <= 0
    ):
        raise ValueError("bill_id must be a positive integer.")

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT
                b.bill_id,
                b.appointment_id,
                p.full_name AS patient_name,
                d.full_name AS doctor_name,
                a.appointment_date,
                a.appointment_time,
                b.consultation_fee,
                b.medication_charges,
                b.other_charges,
                b.total_amount,
                b.payment_status,
                b.payment_method,
                b.bill_date
            FROM bills b
            JOIN appointments a
                ON b.appointment_id = a.appointment_id
            JOIN patients p
                ON a.patient_id = p.patient_id
            JOIN doctors d
                ON a.doctor_id = d.doctor_id
            WHERE b.bill_id = %s
            """,
            (bill_id,),
        )

        return cursor.fetchone()

    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None:
            connection.close()
def update_payment_status(bill_id, new_status, payment_method=None):
    """Update a pending bill to Paid or Cancelled."""

    if (
        isinstance(bill_id, bool)
        or not isinstance(bill_id, int)
        or bill_id <= 0
    ):
        raise ValueError("bill_id must be a positive integer.")

    if new_status not in {"Paid", "Cancelled"}:
        raise ValueError("new_status must be Paid or Cancelled.")

    if new_status == "Paid" and payment_method is None:
        raise ValueError("A payment method is required when marking a bill as Paid.")

    payment_method = _validate_payment_method(payment_method)

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute(
            """
            UPDATE bills
            SET payment_status = %s,
                payment_method = %s
            WHERE bill_id = %s
              AND payment_status = 'Pending'
            """,
            (new_status, payment_method, bill_id),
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