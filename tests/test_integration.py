
import unittest
import tempfile
from datetime import date, timedelta
from decimal import Decimal
from uuid import uuid4

from modules.database import get_connection
from modules.patient import add_patient, get_patient_by_id
from modules.doctor import add_doctor, get_doctor_by_id
from modules.appointment import (
    add_appointment,
    get_appointment_by_id,
)
from modules.billing import (
    create_bill,
    get_bill_by_id,
    update_payment_status,
)
from modules.search_sort import search_records, sort_records
from reports.report_generator import (
    export_to_csv,
    get_appointment_report,
    get_billing_report,
    get_payment_summary,
    get_patient_report,
    get_doctor_report,
)


class HospitalWorkflowIntegrationTests(unittest.TestCase):
    """Test the patient-to-billing workflow against real MySQL."""

    def test_patient_appointment_and_billing_workflow(self):
        token = uuid4().hex[:10]

        patient_id = None
        doctor_id = None
        appointment_id = None
        bill_id = None

        try:
            # 1. Create and retrieve a patient.
            patient_id = add_patient(
                full_name=f"Integration Patient {token}",
                age=30,
                gender="Other",
                phone=f"9{token[:9]}",
            )

            patient = get_patient_by_id(patient_id)
            self.assertIsNotNone(patient)
            self.assertEqual(patient["patient_id"], patient_id)

            # 2. Create and retrieve a doctor.
            doctor_id = add_doctor(
                full_name=f"Integration Doctor {token}",
                specialization=f"Integration-{token}",
                phone=f"8{token[:9]}",
                consultation_fee=Decimal("75.00"),
            )

            doctor = get_doctor_by_id(doctor_id)
            self.assertIsNotNone(doctor)
            self.assertEqual(doctor["doctor_id"], doctor_id)

            # 3. Verify patient and doctor search.
            patient_results = search_records(
                "patients", "full_name", f"Integration Patient {token}"
            )
            self.assertTrue(
                any(row["patient_id"] == patient_id for row in patient_results)
            )

            doctor_results = search_records(
                "doctors", "full_name", f"Integration Doctor {token}"
            )
            self.assertTrue(
                any(row["doctor_id"] == doctor_id for row in doctor_results)
            )

            # 4. Verify ascending sorting.
            patients_sorted = sort_records("patients", "patient_id")
            patient_ids = [row["patient_id"] for row in patients_sorted]
            self.assertEqual(patient_ids, sorted(patient_ids))

            doctors_sorted = sort_records("doctors", "doctor_id")
            doctor_ids = [row["doctor_id"] for row in doctors_sorted]
            self.assertEqual(doctor_ids, sorted(doctor_ids))

            # 5. Book an appointment for tomorrow.
            appointment_date = date.today() + timedelta(days=1)

            appointment_id = add_appointment(
                patient_id,
                doctor_id,
                appointment_date,
                "10:30",
                "Integration test appointment",
            )

            appointment = get_appointment_by_id(appointment_id)
            self.assertIsNotNone(appointment)
            self.assertEqual(appointment["patient_id"], patient_id)
            self.assertEqual(appointment["doctor_id"], doctor_id)
            self.assertEqual(appointment["status"], "Scheduled")

            # 6. Verify conflicting booking is rejected.
            with self.assertRaises(ValueError):
                add_appointment(
                    patient_id,
                    doctor_id,
                    appointment_date,
                    "10:30",
                    "Conflicting test appointment",
                )

            # 7. Create a bill and verify its total.
            bill_id = create_bill(
                appointment_id,
                Decimal("75.00"),
                Decimal("20.00"),
                Decimal("5.00"),
            )

            bill = get_bill_by_id(bill_id)
            self.assertIsNotNone(bill)
            self.assertEqual(bill["payment_status"], "Pending")
            self.assertEqual(
                Decimal(str(bill["total_amount"])),
                Decimal("100.00"),
            )

            # 8. Mark the bill as paid through UPI.
            self.assertTrue(
                update_payment_status(bill_id, "Paid", "UPI")
            )

            paid_bill = get_bill_by_id(bill_id)
            self.assertEqual(paid_bill["payment_status"], "Paid")
            self.assertEqual(paid_bill["payment_method"], "UPI")

            # 9. Verify reports.
            appointment_report = get_appointment_report(
                start_date=appointment_date,
                end_date=appointment_date,
            )
            self.assertTrue(
                any(
                    row["appointment_id"] == appointment_id
                    for row in appointment_report
                )
            )

            billing_report = get_billing_report()
            self.assertTrue(
                any(row["bill_id"] == bill_id for row in billing_report)
            )

            patient_report = get_patient_report()
            self.assertTrue(
                any(
                    row["patient_id"] == patient_id
                    for row in patient_report
                )
            )

            doctor_report = get_doctor_report()
            self.assertTrue(
                any(
                    row["doctor_id"] == doctor_id
                    for row in doctor_report
                )
            )

            self.assertIsInstance(get_payment_summary(), list)

            # 10. Verify CSV export.
            with tempfile.TemporaryDirectory() as temp_dir:
                csv_path = export_to_csv(
                    patient_report,
                    ["patient_id", "full_name", "phone"],
                    "integration_patients",
                    output_dir=temp_dir,
                )

                self.assertTrue(csv_path.exists())
                self.assertEqual(csv_path.suffix, ".csv")

                csv_content = csv_path.read_text(encoding="utf-8-sig")
                self.assertIn(f"Integration Patient {token}", csv_content)

        finally:
            # Clean up only records created by this test.
            connection = None
            cursor = None

            try:
                connection = get_connection()
                cursor = connection.cursor()

                if bill_id is not None:
                    cursor.execute(
                        "DELETE FROM bills WHERE bill_id = %s",
                        (bill_id,),
                    )

                if appointment_id is not None:
                    cursor.execute(
                        "DELETE FROM appointments WHERE appointment_id = %s",
                        (appointment_id,),
                    )

                if patient_id is not None:
                    cursor.execute(
                        "DELETE FROM patients WHERE patient_id = %s",
                        (patient_id,),
                    )

                if doctor_id is not None:
                    cursor.execute(
                        "DELETE FROM doctors WHERE doctor_id = %s",
                        (doctor_id,),
                    )

                connection.commit()

            finally:
                if cursor is not None:
                    cursor.close()
                if connection is not None:
                    connection.close()


if __name__ == "__main__":
    unittest.main()
