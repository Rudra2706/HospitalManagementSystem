
import unittest
from datetime import date, datetime, time, timedelta
from unittest.mock import MagicMock, patch
from modules.appointment import (
    _validate_appointment,
    _appointment_conflict_exists,
    _patient_exists,
    _doctor_is_available,
    add_appointment,
    get_all_appointments,
    get_appointment_by_id,
    update_appointment_status,
)

class AppointmentValidationTests(unittest.TestCase):

    def test_valid_appointment_with_string_date_and_time(self):
        future_date = (date.today() + timedelta(days=2)).isoformat()

        result = _validate_appointment(
            1, 2, future_date, "14:30", "General consultation"
        )

        self.assertEqual(result[0], 1)
        self.assertEqual(result[1], 2)
        self.assertEqual(result[2], date.fromisoformat(future_date))
        self.assertEqual(result[3], time(14, 30))
        self.assertEqual(result[4], "General consultation")

    def test_valid_appointment_with_date_and_time_objects(self):
        future_date = date.today() + timedelta(days=2)

        result = _validate_appointment(1, 2, future_date, time(14, 30))

        self.assertEqual(result[2], future_date)
        self.assertEqual(result[3], time(14, 30))
        self.assertIsNone(result[4])

    def test_rejects_invalid_patient_id(self):
        for patient_id in (0, -1, "1", True):
            with self.subTest(patient_id=patient_id):
                with self.assertRaises(ValueError):
                    _validate_appointment(
                        patient_id, 2, date.today() + timedelta(days=2), "14:30"
                    )

    def test_rejects_invalid_doctor_id(self):
        for doctor_id in (0, -1, "2", True):
            with self.subTest(doctor_id=doctor_id):
                with self.assertRaises(ValueError):
                    _validate_appointment(
                        1, doctor_id, date.today() + timedelta(days=2), "14:30"
                    )

    def test_rejects_invalid_date_string(self):
        with self.assertRaises(ValueError):
            _validate_appointment(1, 2, "not-a-date", "14:30")

    def test_rejects_datetime_instead_of_date(self):
        with self.assertRaises(ValueError):
            _validate_appointment(1, 2, datetime.now(), "14:30")

    def test_rejects_invalid_time_string(self):
        with self.assertRaises(ValueError):
            _validate_appointment(1, 2, date.today() + timedelta(days=2), "25:90")

    def test_rejects_seconds_in_time(self):
        with self.assertRaises(ValueError):
            _validate_appointment(
                1, 2, date.today() + timedelta(days=2), "14:30:15"
            )

    def test_rejects_past_date(self):
        with self.assertRaises(ValueError):
            _validate_appointment(1, 2, date.today() - timedelta(days=1), "14:30")

    def test_rejects_past_time_today(self):
        past_time = (datetime.now() - timedelta(hours=1)).time().replace(
            second=0, microsecond=0
        )

        with self.assertRaises(ValueError):
            _validate_appointment(1, 2, date.today(), past_time)

    def test_normalizes_blank_reason(self):
        result = _validate_appointment(
            1, 2, date.today() + timedelta(days=2), "14:30", "   "
        )
        self.assertIsNone(result[4])

    def test_strips_reason_whitespace(self):
        result = _validate_appointment(
            1, 2, date.today() + timedelta(days=2), "14:30",
            "  Checkup  "
        )
        self.assertEqual(result[4], "Checkup")

    def test_rejects_non_string_reason(self):
        with self.assertRaises(ValueError):
            _validate_appointment(
                1, 2, date.today() + timedelta(days=2), "14:30", 123
            )

    def test_rejects_reason_over_500_characters(self):
        with self.assertRaises(ValueError):
            _validate_appointment(
                1, 2, date.today() + timedelta(days=2), "14:30", "x" * 501
            )

class AppointmentDatabaseHelperTests(unittest.TestCase):

    def setUp(self):
        self.cursor = MagicMock()

    def test_conflict_exists_when_query_finds_record(self):
        self.cursor.fetchone.return_value = (10,)

        result = _appointment_conflict_exists(
            self.cursor, 1, 2, date(2099, 5, 10), time(14, 30)
        )

        self.assertTrue(result)
        self.cursor.execute.assert_called_once()
        query, params = self.cursor.execute.call_args.args
        self.assertIn("status = 'Scheduled'", query)
        self.assertIn("(patient_id = %s OR doctor_id = %s)", query)
        self.assertEqual(params, (date(2099, 5, 10), time(14, 30), 1, 2))

    def test_no_conflict_when_query_finds_nothing(self):
        self.cursor.fetchone.return_value = None

        result = _appointment_conflict_exists(
            self.cursor, 1, 2, date(2099, 5, 10), time(14, 30)
        )

        self.assertFalse(result)

    def test_conflict_check_can_exclude_current_appointment(self):
        self.cursor.fetchone.return_value = None

        _appointment_conflict_exists(
            self.cursor, 1, 2, date(2099, 5, 10), time(14, 30),
            exclude_appointment_id=7,
        )

        query, params = self.cursor.execute.call_args.args
        self.assertIn("appointment_id != %s", query)
        self.assertEqual(params[-1], 7)

    def test_patient_exists(self):
        self.cursor.fetchone.return_value = (1,)

        self.assertTrue(_patient_exists(self.cursor, 1))
        self.cursor.execute.assert_called_once_with(
            "SELECT patient_id FROM patients WHERE patient_id = %s",
            (1,),
        )

    def test_patient_does_not_exist(self):
        self.cursor.fetchone.return_value = None

        self.assertFalse(_patient_exists(self.cursor, 999))

    def test_available_doctor(self):
        self.cursor.fetchone.return_value = (2,)

        self.assertTrue(_doctor_is_available(self.cursor, 2))
        self.cursor.execute.assert_called_once_with(
            "SELECT doctor_id FROM doctors WHERE doctor_id = %s AND available = TRUE",
            (2,),
        )

    def test_unavailable_or_missing_doctor(self):
        self.cursor.fetchone.return_value = None

        self.assertFalse(_doctor_is_available(self.cursor, 2))

class AddAppointmentTests(unittest.TestCase):

    def setUp(self):
        self.connection = MagicMock()
        self.cursor = MagicMock()
        self.connection.cursor.return_value = self.cursor
        self.cursor.lastrowid = 42

    @patch("modules.appointment.get_connection")
    @patch("modules.appointment._patient_exists", return_value=True)
    @patch("modules.appointment._doctor_is_available", return_value=True)
    @patch("modules.appointment._appointment_conflict_exists", return_value=False)
    def test_add_appointment_success(
        self, mock_conflict, mock_doctor, mock_patient, mock_connection
    ):
        mock_connection.return_value = self.connection

        appointment_id = add_appointment(
            1, 2, date.today() + timedelta(days=2), "14:30", "Checkup"
        )

        self.assertEqual(appointment_id, 42)
        self.connection.commit.assert_called_once()
        self.connection.rollback.assert_not_called()
        self.cursor.execute.assert_called_once()
        self.cursor.close.assert_called_once()
        self.connection.close.assert_called_once()

        query, params = self.cursor.execute.call_args.args
        self.assertIn("INSERT INTO appointments", query)
        self.assertEqual(params[0], 1)
        self.assertEqual(params[1], 2)
        self.assertEqual(params[4], "Checkup")

    @patch("modules.appointment.get_connection")
    @patch("modules.appointment._patient_exists", return_value=False)
    def test_rejects_nonexistent_patient(self, mock_patient, mock_connection):
        mock_connection.return_value = self.connection

        with self.assertRaisesRegex(ValueError, "does not exist"):
            add_appointment(
                1, 2, date.today() + timedelta(days=2), "14:30"
            )

        self.connection.rollback.assert_called_once()
        self.cursor.close.assert_called_once()
        self.connection.close.assert_called_once()

    @patch("modules.appointment.get_connection")
    @patch("modules.appointment._patient_exists", return_value=True)
    @patch("modules.appointment._doctor_is_available", return_value=False)
    def test_rejects_unavailable_doctor(
        self, mock_doctor, mock_patient, mock_connection
    ):
        mock_connection.return_value = self.connection

        with self.assertRaisesRegex(ValueError, "unavailable"):
            add_appointment(
                1, 2, date.today() + timedelta(days=2), "14:30"
            )

        self.connection.rollback.assert_called_once()

    @patch("modules.appointment.get_connection")
    @patch("modules.appointment._patient_exists", return_value=True)
    @patch("modules.appointment._doctor_is_available", return_value=True)
    @patch("modules.appointment._appointment_conflict_exists", return_value=True)
    def test_rejects_conflicting_appointment(
        self, mock_conflict, mock_doctor, mock_patient, mock_connection
    ):
        mock_connection.return_value = self.connection

        with self.assertRaisesRegex(ValueError, "already has a scheduled appointment"):
            add_appointment(
                1, 2, date.today() + timedelta(days=2), "14:30"
            )

        self.connection.rollback.assert_called_once()
        self.cursor.execute.assert_not_called()

    @patch("modules.appointment.get_connection")
    def test_invalid_input_does_not_open_connection(self, mock_connection):
        with self.assertRaises(ValueError):
            add_appointment(0, 2, date.today() + timedelta(days=2), "14:30")

        mock_connection.assert_not_called()

    @patch("modules.appointment.get_connection")
    @patch("modules.appointment._patient_exists", return_value=True)
    @patch("modules.appointment._doctor_is_available", return_value=True)
    @patch("modules.appointment._appointment_conflict_exists", return_value=False)
    def test_database_error_rolls_back_and_reraises(
        self, mock_conflict, mock_doctor, mock_patient, mock_connection
    ):
        mock_connection.return_value = self.connection
        self.cursor.execute.side_effect = RuntimeError("simulated database error")

        with self.assertRaisesRegex(RuntimeError, "simulated database error"):
            add_appointment(
                1, 2, date.today() + timedelta(days=2), "14:30"
            )

        self.connection.rollback.assert_called_once()
        self.cursor.close.assert_called_once()
        self.connection.close.assert_called_once()

class AppointmentRetrievalTests(unittest.TestCase):

    @patch("modules.appointment.get_connection")
    def test_get_all_appointments_returns_records(self, mock_connection):
        connection = MagicMock()
        cursor = MagicMock()
        mock_connection.return_value = connection
        connection.cursor.return_value = cursor

        records = [
            {"appointment_id": 1, "patient_name": "Test Patient",
             "doctor_name": "Test Doctor", "status": "Scheduled"}
        ]
        cursor.fetchall.return_value = records

        result = get_all_appointments()

        self.assertEqual(result, records)
        cursor.execute.assert_called_once()
        query = cursor.execute.call_args.args[0]
        self.assertIn("JOIN patients", query)
        self.assertIn("JOIN doctors", query)
        connection.commit.assert_not_called()
        cursor.close.assert_called_once()
        connection.close.assert_called_once()

    @patch("modules.appointment.get_connection")
    def test_get_appointment_by_id_returns_record(self, mock_connection):
        connection = MagicMock()
        cursor = MagicMock()
        mock_connection.return_value = connection
        connection.cursor.return_value = cursor

        record = {
            "appointment_id": 5,
            "patient_id": 1,
            "doctor_id": 2,
            "status": "Scheduled",
        }
        cursor.fetchone.return_value = record

        result = get_appointment_by_id(5)

        self.assertEqual(result, record)
        cursor.execute.assert_called_once()
        self.assertEqual(cursor.execute.call_args.args[1], (5,))
        cursor.close.assert_called_once()
        connection.close.assert_called_once()

    @patch("modules.appointment.get_connection")
    def test_get_appointment_by_id_returns_none_when_missing(
        self, mock_connection
    ):
        connection = MagicMock()
        cursor = MagicMock()
        mock_connection.return_value = connection
        connection.cursor.return_value = cursor
        cursor.fetchone.return_value = None

        result = get_appointment_by_id(999)

        self.assertIsNone(result)
        cursor.close.assert_called_once()
        connection.close.assert_called_once()

    @patch("modules.appointment.get_connection")
    def test_invalid_appointment_id_does_not_open_connection(
        self, mock_connection
    ):
        for invalid_id in (0, -1, "1", True):
            with self.subTest(appointment_id=invalid_id):
                with self.assertRaises(ValueError):
                    get_appointment_by_id(invalid_id)

        mock_connection.assert_not_called()

    @patch("modules.appointment.get_connection")
    def test_get_all_appointments_closes_resources_on_error(
        self, mock_connection
    ):
        connection = MagicMock()
        cursor = MagicMock()
        mock_connection.return_value = connection
        connection.cursor.return_value = cursor
        cursor.execute.side_effect = RuntimeError("simulated query failure")

        with self.assertRaisesRegex(RuntimeError, "simulated query failure"):
            get_all_appointments()

        cursor.close.assert_called_once()
        connection.close.assert_called_once()

class AppointmentStatusTests(unittest.TestCase):

    @patch("modules.appointment.get_connection")
    def test_marks_appointment_completed(self, mock_connection):
        connection = MagicMock()
        cursor = MagicMock()
        mock_connection.return_value = connection
        connection.cursor.return_value = cursor
        cursor.rowcount = 1

        result = update_appointment_status(5, "Completed")

        self.assertTrue(result)
        cursor.execute.assert_called_once_with(
            unittest.mock.ANY,
            ("Completed", 5),
        )
        self.assertIn(
            "status = 'Scheduled'",
            cursor.execute.call_args.args[0],
        )
        connection.commit.assert_called_once()
        connection.rollback.assert_not_called()
        cursor.close.assert_called_once()
        connection.close.assert_called_once()

    @patch("modules.appointment.get_connection")
    def test_cancels_appointment(self, mock_connection):
        connection = MagicMock()
        cursor = MagicMock()
        mock_connection.return_value = connection
        connection.cursor.return_value = cursor
        cursor.rowcount = 1

        result = update_appointment_status(5, "Cancelled")

        self.assertTrue(result)
        self.assertEqual(
            cursor.execute.call_args.args[1],
            ("Cancelled", 5),
        )
        connection.commit.assert_called_once()

    @patch("modules.appointment.get_connection")
    def test_returns_false_when_no_scheduled_appointment_matches(
        self, mock_connection
    ):
        connection = MagicMock()
        cursor = MagicMock()
        mock_connection.return_value = connection
        connection.cursor.return_value = cursor
        cursor.rowcount = 0

        result = update_appointment_status(999, "Completed")

        self.assertFalse(result)
        connection.commit.assert_called_once()

    @patch("modules.appointment.get_connection")
    def test_rejects_invalid_status(self, mock_connection):
        for status in ("Scheduled", "completed", "Cancelled ", "", None):
            with self.subTest(status=status):
                with self.assertRaises(ValueError):
                    update_appointment_status(5, status)

        mock_connection.assert_not_called()

    @patch("modules.appointment.get_connection")
    def test_rejects_invalid_appointment_id(self, mock_connection):
        for appointment_id in (0, -1, "5", True):
            with self.subTest(appointment_id=appointment_id):
                with self.assertRaises(ValueError):
                    update_appointment_status(appointment_id, "Completed")

        mock_connection.assert_not_called()

    @patch("modules.appointment.get_connection")
    def test_database_error_rolls_back(self, mock_connection):
        connection = MagicMock()
        cursor = MagicMock()
        mock_connection.return_value = connection
        connection.cursor.return_value = cursor
        cursor.execute.side_effect = RuntimeError("simulated update failure")

        with self.assertRaisesRegex(RuntimeError, "simulated update failure"):
            update_appointment_status(5, "Completed")

        connection.rollback.assert_called_once()
        cursor.close.assert_called_once()
        connection.close.assert_called_once()








if __name__ == "__main__":
    unittest.main()
