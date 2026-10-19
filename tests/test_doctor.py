
import unittest
from unittest.mock import MagicMock, patch
from modules.doctor import (
    add_doctor,
    get_all_doctors,
    get_doctor_by_id,
)

class DoctorTests(unittest.TestCase):

    def test_empty_name_is_rejected(self):
        with self.assertRaises(ValueError):
            add_doctor("", "Cardiology", "9876543210", 500)

    def test_empty_specialization_is_rejected(self):
        with self.assertRaises(ValueError):
            add_doctor("Dr Test", "", "9876543210", 500)

    def test_empty_phone_is_rejected(self):
        with self.assertRaises(ValueError):
            add_doctor("Dr Test", "Cardiology", "", 500)

    def test_negative_fee_is_rejected(self):
        with self.assertRaises(ValueError):
            add_doctor("Dr Test", "Cardiology", "9876543210", -100)

    def test_invalid_fee_is_rejected(self):
        with self.assertRaises(ValueError):
            add_doctor("Dr Test", "Cardiology", "9876543210", "abc")

    def test_fee_with_more_than_two_decimal_places_is_rejected(self):
        with self.assertRaises(ValueError):
            add_doctor("Dr Test", "Cardiology", "9876543210", "500.123")

    def test_invalid_availability_is_rejected(self):
        with self.assertRaises(ValueError):
            add_doctor(
                "Dr Test", "Cardiology", "9876543210", 500,
                available="yes"
            )

    @patch("modules.doctor.get_connection")
    def test_add_doctor_success(self, mock_get_connection):
        connection = MagicMock()
        cursor = MagicMock()
        mock_get_connection.return_value = connection
        connection.cursor.return_value = cursor
        cursor.lastrowid = 7

        doctor_id = add_doctor(
            "Dr Test", "Cardiology", "9876543210", "500.00",
            "doctor@example.com", True
        )

        self.assertEqual(doctor_id, 7)
        cursor.execute.assert_called_once()
        connection.commit.assert_called_once()
        connection.close.assert_called_once()

    @patch("modules.doctor.get_connection")
    def test_add_doctor_rolls_back_on_database_error(
        self, mock_get_connection
    ):
        connection = MagicMock()
        cursor = MagicMock()
        mock_get_connection.return_value = connection
        connection.cursor.return_value = cursor
        cursor.execute.side_effect = RuntimeError("Database error")

        with self.assertRaises(RuntimeError):
            add_doctor(
                "Dr Test", "Cardiology", "9876543210", 500
            )

        connection.rollback.assert_called_once()
        connection.close.assert_called_once()
    
    @patch("modules.doctor.get_connection")
    def test_get_all_doctors_returns_records(self, mock_get_connection):
        connection = MagicMock()
        cursor = MagicMock()
        mock_get_connection.return_value = connection
        connection.cursor.return_value = cursor

        expected = [
            {"doctor_id": 1, "full_name": "Dr Test"}
        ]
        cursor.fetchall.return_value = expected

        result = get_all_doctors()

        self.assertEqual(result, expected)
        cursor.execute.assert_called_once()
        connection.close.assert_called_once()

    @patch("modules.doctor.get_connection")
    def test_get_doctor_by_id_returns_record(self, mock_get_connection):
        connection = MagicMock()
        cursor = MagicMock()
        mock_get_connection.return_value = connection
        connection.cursor.return_value = cursor

        expected = {"doctor_id": 1, "full_name": "Dr Test"}
        cursor.fetchone.return_value = expected

        result = get_doctor_by_id(1)

        self.assertEqual(result, expected)
        cursor.execute.assert_called_once()
        connection.close.assert_called_once()

    @patch("modules.doctor.get_connection")
    def test_get_doctor_by_id_rejects_invalid_id(
        self, mock_get_connection
    ):
        with self.assertRaises(ValueError):
            get_doctor_by_id(0)

        mock_get_connection.assert_not_called()
    
    @patch("modules.doctor.get_connection")
    def test_update_doctor_success(self, mock_get_connection):
        from modules.doctor import update_doctor

        connection = MagicMock()
        cursor = MagicMock()
        mock_get_connection.return_value = connection
        connection.cursor.return_value = cursor
        cursor.rowcount = 1

        result = update_doctor(
            1,
            "Dr Updated",
            "Neurology",
            "9876543210",
            "750.00",
            "updated@example.com",
            True,
        )

        self.assertTrue(result)
        cursor.execute.assert_called_once()
        connection.commit.assert_called_once()
        connection.close.assert_called_once()

    @patch("modules.doctor.get_connection")
    def test_update_doctor_not_found(self, mock_get_connection):
        from modules.doctor import update_doctor

        connection = MagicMock()
        cursor = MagicMock()
        mock_get_connection.return_value = connection
        connection.cursor.return_value = cursor
        cursor.rowcount = 0

        result = update_doctor(
            999,
            "Dr Updated",
            "Neurology",
            "9876543210",
            750,
        )

        self.assertFalse(result)
        connection.commit.assert_not_called()
        connection.close.assert_called_once()

    @patch("modules.doctor.get_connection")
    def test_update_doctor_rejects_invalid_id(self, mock_get_connection):
        from modules.doctor import update_doctor

        with self.assertRaises(ValueError):
            update_doctor(
                0,
                "Dr Updated",
                "Neurology",
                "9876543210",
                750,
            )

        mock_get_connection.assert_not_called()
    
    @patch("modules.doctor.get_connection")
    def test_delete_doctor_success(self, mock_get_connection):
        from modules.doctor import delete_doctor

        connection = MagicMock()
        cursor = MagicMock()
        mock_get_connection.return_value = connection
        connection.cursor.return_value = cursor
        cursor.rowcount = 1

        result = delete_doctor(1)

        self.assertTrue(result)
        cursor.execute.assert_called_once_with(
            "DELETE FROM doctors WHERE doctor_id = %s",
            (1,),
        )
        connection.commit.assert_called_once()
        connection.close.assert_called_once()

    @patch("modules.doctor.get_connection")
    def test_delete_doctor_not_found(self, mock_get_connection):
        from modules.doctor import delete_doctor

        connection = MagicMock()
        cursor = MagicMock()
        mock_get_connection.return_value = connection
        connection.cursor.return_value = cursor
        cursor.rowcount = 0

        result = delete_doctor(999)

        self.assertFalse(result)
        connection.commit.assert_not_called()
        connection.close.assert_called_once()

    @patch("modules.doctor.get_connection")
    def test_delete_doctor_rejects_invalid_id(self, mock_get_connection):
        from modules.doctor import delete_doctor

        with self.assertRaises(ValueError):
            delete_doctor(0)

        mock_get_connection.assert_not_called()




if __name__ == "__main__":
    unittest.main()
