
from modules.doctor import (
    add_doctor,
    get_doctor_by_id,
    update_doctor,
    delete_doctor,
)


def main():
    doctor_id = None

    try:
        # 1. Create a temporary doctor.
        doctor_id = add_doctor(
            "TEMP Integration Doctor",
            "General Medicine",
            "9000000000",
            "500.00",
            "temp-doctor@example.com",
            True,
        )
        print(f"PASS: Created temporary doctor ID {doctor_id}")

        # 2. Retrieve and verify the doctor.
        doctor = get_doctor_by_id(doctor_id)
        assert doctor is not None
        assert doctor["full_name"] == "TEMP Integration Doctor"
        print("PASS: Retrieved doctor from MySQL")

        # 3. Update and verify the doctor.
        updated = update_doctor(
            doctor_id,
            "TEMP Integration Doctor Updated",
            "Internal Medicine",
            "9000000001",
            "750.00",
            "temp-doctor-updated@example.com",
            False,
        )
        assert updated is True

        doctor = get_doctor_by_id(doctor_id)
        assert doctor["full_name"] == "TEMP Integration Doctor Updated"
        assert doctor["available"] in (False, 0)
        print("PASS: Updated doctor in MySQL")

    finally:
        # Delete only the record created by this test.
        if doctor_id is not None:
            deleted = delete_doctor(doctor_id)
            assert deleted is True
            assert get_doctor_by_id(doctor_id) is None
            print("PASS: Deleted temporary doctor and verified cleanup")


if __name__ == "__main__":
    main()
