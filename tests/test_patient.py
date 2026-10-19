
import unittest
from unittest.mock import MagicMock, patch
from modules.patient import add_patient


class PatientValidationTests(unittest.TestCase):

    def test_empty_name_is_rejected(self):
        with self.assertRaises(ValueError):
            add_patient("", 25, "Male", "9876543210")

    def test_whitespace_name_is_rejected(self):
        with self.assertRaises(ValueError):
            add_patient("   ", 25, "Male", "9876543210")

    def test_negative_age_is_rejected(self):
        with self.assertRaises(ValueError):
            add_patient("Test Patient", -1, "Male", "9876543210")

    def test_age_over_130_is_rejected(self):
        with self.assertRaises(ValueError):
            add_patient("Test Patient", 131, "Male", "9876543210")

    def test_non_integer_age_is_rejected(self):
        with self.assertRaises(ValueError):
            add_patient("Test Patient", 25.5, "Male", "9876543210")

    def test_empty_gender_is_rejected(self):
        with self.assertRaises(ValueError):
            add_patient("Test Patient", 25, "   ", "9876543210")

    def test_empty_phone_is_rejected(self):
        with self.assertRaises(ValueError):
            add_patient("Test Patient", 25, "Male", "   ")
    


    @patch("modules.patient.get_connection")
    def test_get_all_patients_returns_records(self, mock_get_connection):
        connection = MagicMock()
        cursor = MagicMock()

        mock_get_connection.return_value = connection
        connection.cursor.return_value = cursor
        cursor.fetchall.return_value = [
            {"patient_id": 1, "full_name": "Test Patient"}
        ]

        from modules.patient import get_all_patients
        patients = get_all_patients()

        self.assertEqual(len(patients), 1)
        self.assertEqual(patients[0]["full_name"], "Test Patient")
        cursor.execute.assert_called_once()
        connection.close.assert_called_once()

    @patch("modules.patient.get_connection")
    def test_get_patient_by_id_returns_record(self, mock_get_connection):
        connection = MagicMock()
        cursor = MagicMock()

        mock_get_connection.return_value = connection
        connection.cursor.return_value = cursor
        cursor.fetchone.return_value = {
            "patient_id": 5,
            "full_name": "Test Patient"
        }

        from modules.patient import get_patient_by_id
        patient = get_patient_by_id(5)

        self.assertEqual(patient["patient_id"], 5)
        self.assertEqual(patient["full_name"], "Test Patient")
        cursor.execute.assert_called_once()
        connection.close.assert_called_once()

    @patch("modules.patient.get_connection")
    def test_get_patient_by_id_rejects_invalid_id(self, mock_get_connection):
        from modules.patient import get_patient_by_id

        with self.assertRaises(ValueError):
            get_patient_by_id(0)

        mock_get_connection.assert_not_called()

    @patch("modules.patient.get_connection")
    def test_update_patient_success(self, mock_get_connection):
        from modules.patient import update_patient

        connection = MagicMock()
        cursor = MagicMock()
        mock_get_connection.return_value = connection
        connection.cursor.return_value = cursor
        cursor.rowcount = 1

        result = update_patient(
            1, "Updated Patient", 30, "Female", "9876543210",
            "Hyderabad", "O+"
        )

        self.assertTrue(result)
        cursor.execute.assert_called_once()
        connection.commit.assert_called_once()
        connection.close.assert_called_once()

    @patch("modules.patient.get_connection")
    def test_update_patient_not_found(self, mock_get_connection):
        from modules.patient import update_patient

        connection = MagicMock()
        cursor = MagicMock()
        mock_get_connection.return_value = connection
        connection.cursor.return_value = cursor
        cursor.rowcount = 0

        result = update_patient(
            999, "Updated Patient", 30, "Female", "9876543210"
        )

        self.assertFalse(result)
        connection.commit.assert_not_called()
        connection.close.assert_called_once()

    @patch("modules.patient.get_connection")
    def test_update_patient_rejects_invalid_id(self, mock_get_connection):
        from modules.patient import update_patient

        with self.assertRaises(ValueError):
            update_patient(
                0, "Updated Patient", 30, "Female", "9876543210"
            )

        mock_get_connection.assert_not_called()

    @patch("modules.patient.get_connection")
    def test_delete_patient_success(self, mock_get_connection):
        from modules.patient import delete_patient

        connection = MagicMock()
        cursor = MagicMock()
        mock_get_connection.return_value = connection
        connection.cursor.return_value = cursor
        cursor.rowcount = 1

        result = delete_patient(1)

        self.assertTrue(result)
        cursor.execute.assert_called_once_with(
            "DELETE FROM patients WHERE patient_id = %s",
            (1,)
        )
        connection.commit.assert_called_once()
        connection.close.assert_called_once()

    @patch("modules.patient.get_connection")
    def test_delete_patient_not_found(self, mock_get_connection):
        from modules.patient import delete_patient

        connection = MagicMock()
        cursor = MagicMock()
        mock_get_connection.return_value = connection
        connection.cursor.return_value = cursor
        cursor.rowcount = 0

        result = delete_patient(999)

        self.assertFalse(result)
        connection.commit.assert_not_called()
        connection.close.assert_called_once()

    @patch("modules.patient.get_connection")
    def test_delete_patient_rejects_invalid_id(self, mock_get_connection):
        from modules.patient import delete_patient

        with self.assertRaises(ValueError):
            delete_patient(0)

        mock_get_connection.assert_not_called()





if __name__ == "__main__":
    unittest.main()
