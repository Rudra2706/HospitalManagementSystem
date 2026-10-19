import unittest
from datetime import date, datetime
from decimal import Decimal
from uuid import uuid4

from modules.database import get_connection
from modules.billing import (
    create_bill,
    get_all_bills,
    get_bill_by_id,
    update_payment_status,
)


class BillingIntegrationTests(unittest.TestCase):

    def setUp(self):
        self.connection = get_connection()
        self.cursor = self.connection.cursor()

        self.patient_id = None
        self.doctor_id = None
        self.appointment_id = None
        self.bill_id = None

        unique = uuid4().hex[:12]

        try:
            self.cursor.execute(
                """
                INSERT INTO patients
                    (full_name, age, gender, phone, address, blood_group)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (
                    f"Billing Test Patient {unique}",
                    30,
                    "Other",
                    unique,
                    "Integration Test Address",
                    "O+",
                ),
            )
            self.patient_id = self.cursor.lastrowid

            self.cursor.execute(
                """
                INSERT INTO doctors
                    (full_name, specialization, phone, email,
                     consultation_fee, available)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (
                    f"Billing Test Doctor {unique}",
                    "General Medicine",
                    unique,
                    f"{unique}@example.com",
                    Decimal("500.00"),
                    True,
                ),
            )
            self.doctor_id = self.cursor.lastrowid

            self.cursor.execute(
                """
                INSERT INTO appointments
                    (patient_id, doctor_id, appointment_date,
                     appointment_time, reason, status)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (
                    self.patient_id,
                    self.doctor_id,
                    date.today(),
                    datetime.now().time().replace(microsecond=0),
                    "Billing integration test",
                    "Scheduled",
                ),
            )
            self.appointment_id = self.cursor.lastrowid

            self.connection.commit()

        except Exception:
            self.connection.rollback()
            self.cursor.close()
            self.connection.close()
            raise

    def tearDown(self):
        try:
            # Delete only records created by this test.
            if self.bill_id is not None:
                self.cursor.execute(
                    "DELETE FROM bills WHERE bill_id = %s",
                    (self.bill_id,),
                )

            if self.appointment_id is not None:
                self.cursor.execute(
                    "DELETE FROM appointments WHERE appointment_id = %s",
                    (self.appointment_id,),
                )

            if self.doctor_id is not None:
                self.cursor.execute(
                    "DELETE FROM doctors WHERE doctor_id = %s",
                    (self.doctor_id,),
                )

            if self.patient_id is not None:
                self.cursor.execute(
                    "DELETE FROM patients WHERE patient_id = %s",
                    (self.patient_id,),
                )

            self.connection.commit()

        except Exception:
            self.connection.rollback()
            raise

        finally:
            self.cursor.close()
            self.connection.close()

    def test_billing_lifecycle(self):
        # 1. Create a bill using the real database.
        self.bill_id = create_bill(
            self.appointment_id,
            Decimal("500.00"),
            Decimal("200.00"),
            Decimal("50.00"),
        )

        self.assertIsInstance(self.bill_id, int)

        # 2. Verify the stored bill and calculated total.
        bill = get_bill_by_id(self.bill_id)

        self.assertIsNotNone(bill)
        self.assertEqual(bill["appointment_id"], self.appointment_id)
        self.assertEqual(bill["consultation_fee"], Decimal("500.00"))
        self.assertEqual(bill["medication_charges"], Decimal("200.00"))
        self.assertEqual(bill["other_charges"], Decimal("50.00"))
        self.assertEqual(bill["total_amount"], Decimal("750.00"))
        self.assertEqual(bill["payment_status"], "Pending")

        # 3. Verify the bill appears in the complete bill listing.
        all_bills = get_all_bills()
        self.assertTrue(
            any(bill_record["bill_id"] == self.bill_id
                for bill_record in all_bills)
        )

        # 4. Mark the bill as paid.
        self.assertTrue(
            update_payment_status(self.bill_id, "Paid", "UPI")
        )

        paid_bill = get_bill_by_id(self.bill_id)
        self.assertEqual(paid_bill["payment_status"], "Paid")
        self.assertEqual(paid_bill["payment_method"], "UPI")

        # 5. Verify a paid bill cannot be changed again.
        self.assertFalse(
            update_payment_status(self.bill_id, "Cancelled")
        )

        final_bill = get_bill_by_id(self.bill_id)
        self.assertEqual(final_bill["payment_status"], "Paid")


if __name__ == "__main__":
    unittest.main()