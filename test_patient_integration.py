
from modules.patient import (
    add_patient,
    get_patient_by_id,
    update_patient,
    delete_patient,
)


def main():
    patient_id = None

    try:
        # 1. Create a temporary patient.
        patient_id = add_patient(
            "TEMP Integration Test",
            35,
            "Other",
            "9000000000",
            "Temporary test record",
            "O+",
        )
        print(f"PASS: Created temporary patient ID {patient_id}")

        # 2. Retrieve and verify the patient.
        patient = get_patient_by_id(patient_id)
        assert patient is not None
        assert patient["full_name"] == "TEMP Integration Test"
        print("PASS: Retrieved patient from MySQL")

        # 3. Update and verify the patient.
        updated = update_patient(
            patient_id,
            "TEMP Integration Test Updated",
            36,
            "Other",
            "9000000001",
            "Temporary updated address",
            "A+",
        )
        assert updated is True

        patient = get_patient_by_id(patient_id)
        assert patient["full_name"] == "TEMP Integration Test Updated"
        assert patient["age"] == 36
        print("PASS: Updated patient in MySQL")

    finally:
        # Delete only the record created by this test.
        if patient_id is not None:
            deleted = delete_patient(patient_id)
            assert deleted is True
            assert get_patient_by_id(patient_id) is None
            print("PASS: Deleted temporary patient and verified cleanup")


if __name__ == "__main__":
    main()
