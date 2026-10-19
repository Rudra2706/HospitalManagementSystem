
from datetime import date, time, timedelta

from modules.database import get_connection
from modules.appointment import (
    add_appointment,
    get_all_appointments,
    get_appointment_by_id,
    update_appointment_status,
)


def run_integration_test():
    connection = get_connection()
    cursor = connection.cursor()

    patient_id = None
    doctor_id = None
    appointment_ids = []

    try:
        # Create temporary database records for this test.
        cursor.execute(
            """
            INSERT INTO patients
                (full_name, age, gender, phone, address, blood_group)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (
                "Integration Test Patient",
                30,
                "Other",
                "9000000001",
                "Temporary test address",
                "O+",
            ),
        )
        patient_id = cursor.lastrowid

        cursor.execute(
            """
            INSERT INTO doctors
                (full_name, specialization, phone, email,
                 consultation_fee, available)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (
                "Integration Test Doctor",
                "General Medicine",
                "9000000002",
                None,
                500.00,
                True,
            ),
        )
        doctor_id = cursor.lastrowid
        connection.commit()

        future_date = date.today() + timedelta(days=30)
        appointment_time = time(14, 30)

        # 1. Create an appointment.
        first_id = add_appointment(
            patient_id,
            doctor_id,
            future_date,
            appointment_time,
            "Integration test",
        )
        appointment_ids.append(first_id)
        assert isinstance(first_id, int), "Appointment ID was not returned."

        # 2. Retrieve and verify the appointment.
        appointment = get_appointment_by_id(first_id)
        assert appointment is not None, "Appointment was not found."
        assert appointment["patient_id"] == patient_id
        assert appointment["doctor_id"] == doctor_id
        assert appointment["status"] == "Scheduled"

        # 3. Verify the appointment appears in the full listing.
        all_appointments = get_all_appointments()
        assert any(
            row["appointment_id"] == first_id
            for row in all_appointments
        ), "Appointment missing from the full listing."

        # 4. A second appointment in the same slot must be rejected.
        try:
            add_appointment(
                patient_id,
                doctor_id,
                future_date,
                appointment_time,
                "Conflict test",
            )
        except ValueError:
            pass
        else:
            raise AssertionError("Conflicting appointment was accepted.")

        # 5. Cancel the first appointment.
        assert update_appointment_status(first_id, "Cancelled") is True
        assert get_appointment_by_id(first_id)["status"] == "Cancelled"

        # 6. A cancelled appointment must no longer block the slot.
        second_id = add_appointment(
            patient_id,
            doctor_id,
            future_date,
            appointment_time,
            "Replacement appointment",
        )
        appointment_ids.append(second_id)

        # 7. Complete the second appointment.
        assert update_appointment_status(second_id, "Completed") is True
        assert get_appointment_by_id(second_id)["status"] == "Completed"

        # 8. A completed appointment cannot be changed again.
        assert update_appointment_status(second_id, "Cancelled") is False

        print("PASS: appointment creation")
        print("PASS: retrieval by ID")
        print("PASS: retrieval of all appointments")
        print("PASS: conflict prevention")
        print("PASS: cancellation")
        print("PASS: cancelled slots can be reused")
        print("PASS: completion and final status protection")

    finally:
        # Remove test records even if an assertion fails.
        cleanup = connection.cursor()
        try:
            for appointment_id in appointment_ids:
                cleanup.execute(
                    "DELETE FROM bills WHERE appointment_id = %s",
                    (appointment_id,),
                )
                cleanup.execute(
                    "DELETE FROM appointments WHERE appointment_id = %s",
                    (appointment_id,),
                )

            if doctor_id is not None:
                cleanup.execute(
                    "DELETE FROM doctors WHERE doctor_id = %s",
                    (doctor_id,),
                )

            if patient_id is not None:
                cleanup.execute(
                    "DELETE FROM patients WHERE patient_id = %s",
                    (patient_id,),
                )

            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            cleanup.close()
            cursor.close()
            connection.close()


if __name__ == "__main__":
    run_integration_test()
