import csv
import tempfile
import unittest
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from unittest.mock import MagicMock, patch
from reports.report_generator import (export_to_csv,get_appointment_report,get_billing_report,get_payment_summary,get_patient_report,get_doctor_report)


class CSVExportTests(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.output_dir = Path(self.temp_dir.name)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_exports_rows_to_csv(self):
        rows = [
            {
                "patient_id": 1,
                "name": "Test Patient",
                "amount": Decimal("750.00"),
            }
        ]

        path = export_to_csv(
            rows,
            ["patient_id", "name", "amount"],
            "patients.csv",
            self.output_dir,
        )

        self.assertTrue(path.exists())

        with path.open("r", encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file)
            result = list(reader)

        self.assertEqual(result[0]["patient_id"], "1")
        self.assertEqual(result[0]["name"], "Test Patient")
        self.assertEqual(result[0]["amount"], "750.00")

    def test_converts_dates_to_iso_format(self):
        rows = [{"appointment_date": date(2026, 10, 19)}]

        path = export_to_csv(
            rows,
            ["appointment_date"],
            "appointments",
            self.output_dir,
        )

        with path.open("r", encoding="utf-8-sig", newline="") as file:
            result = list(csv.DictReader(file))

        self.assertEqual(result[0]["appointment_date"], "2026-10-19")
        self.assertEqual(path.name, "appointments.csv")

    def test_exports_empty_rows_with_headers(self):
        path = export_to_csv(
            [],
            ["patient_id", "name"],
            "empty.csv",
            self.output_dir,
        )

        with path.open("r", encoding="utf-8-sig", newline="") as file:
            self.assertEqual(file.read().strip(), "patient_id,name")

    def test_missing_fields_become_empty_values(self):
        path = export_to_csv(
            [{"patient_id": 1}],
            ["patient_id", "name"],
            "patients.csv",
            self.output_dir,
        )

        with path.open("r", encoding="utf-8-sig", newline="") as file:
            result = list(csv.DictReader(file))

        self.assertEqual(result[0]["name"], "")

    def test_rejects_empty_filename(self):
        with self.assertRaises(ValueError):
            export_to_csv([], ["id"], "", self.output_dir)

    def test_rejects_filename_with_directory_path(self):
        with self.assertRaises(ValueError):
            export_to_csv(
                [],
                ["id"],
                "../unsafe.csv",
                self.output_dir,
            )

    def test_rejects_empty_fieldnames(self):
        with self.assertRaises(ValueError):
            export_to_csv([], [], "empty.csv", self.output_dir)

    def test_rejects_duplicate_fieldnames(self):
        with self.assertRaises(ValueError):
            export_to_csv(
                [],
                ["id", "id"],
                "duplicate.csv",
                self.output_dir,
            )

    def test_rejects_non_dictionary_rows(self):
        with self.assertRaises(ValueError):
            export_to_csv(
                ["not a dictionary"],
                ["id"],
                "invalid.csv",
                self.output_dir,
            )
class AppointmentReportTests(unittest.TestCase):

    def setUp(self):
        self.patcher = patch("reports.report_generator.get_connection")
        self.mock_get_connection = self.patcher.start()

        self.connection = MagicMock()
        self.cursor = MagicMock()

        self.mock_get_connection.return_value = self.connection
        self.connection.cursor.return_value = self.cursor

    def tearDown(self):
        self.patcher.stop()

    def test_returns_appointment_records(self):
        expected = [
            {
                "appointment_id": 1,
                "patient_name": "Test Patient",
                "doctor_name": "Test Doctor",
                "status": "Scheduled",
            }
        ]
        self.cursor.fetchall.return_value = expected

        result = get_appointment_report()

        self.assertEqual(result, expected)
        self.connection.cursor.assert_called_once_with(dictionary=True)
        self.cursor.execute.assert_called_once()
        self.assertEqual(self.cursor.execute.call_args.args[1], ())
        self.cursor.close.assert_called_once()
        self.connection.close.assert_called_once()

    def test_filters_by_start_date(self):
        get_appointment_report(start_date=date(2026, 10, 1))

        query, params = self.cursor.execute.call_args.args
        self.assertIn("a.appointment_date >= %s", query)
        self.assertEqual(params, (date(2026, 10, 1),))

    def test_filters_by_end_date(self):
        get_appointment_report(end_date=date(2026, 10, 31))

        query, params = self.cursor.execute.call_args.args
        self.assertIn("a.appointment_date <= %s", query)
        self.assertEqual(params, (date(2026, 10, 31),))

    def test_filters_by_both_dates(self):
        start = date(2026, 10, 1)
        end = date(2026, 10, 31)

        get_appointment_report(start_date=start, end_date=end)

        query, params = self.cursor.execute.call_args.args
        self.assertIn("a.appointment_date >= %s", query)
        self.assertIn("a.appointment_date <= %s", query)
        self.assertEqual(params, (start, end))

    def test_rejects_start_date_after_end_date(self):
        with self.assertRaises(ValueError):
            get_appointment_report(
                start_date=date(2026, 10, 31),
                end_date=date(2026, 10, 1),
            )

        self.mock_get_connection.assert_not_called()

    def test_rejects_invalid_date_types(self):
        for kwargs in (
            {"start_date": "2026-10-01"},
            {"end_date": "2026-10-31"},
        ):
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(ValueError):
                    get_appointment_report(**kwargs)

        self.mock_get_connection.assert_not_called()
class BillingReportTests(unittest.TestCase):

    def setUp(self):
        self.patcher = patch("reports.report_generator.get_connection")
        self.mock_get_connection = self.patcher.start()

        self.connection = MagicMock()
        self.cursor = MagicMock()

        self.mock_get_connection.return_value = self.connection
        self.connection.cursor.return_value = self.cursor

    def tearDown(self):
        self.patcher.stop()

    def test_returns_billing_records(self):
        expected = [
            {
                "bill_id": 1,
                "patient_name": "Test Patient",
                "doctor_name": "Test Doctor",
                "total_amount": Decimal("750.00"),
                "payment_status": "Pending",
            }
        ]
        self.cursor.fetchall.return_value = expected

        result = get_billing_report()

        self.assertEqual(result, expected)
        self.connection.cursor.assert_called_once_with(dictionary=True)
        self.cursor.execute.assert_called_once()
        self.assertEqual(self.cursor.execute.call_args.args[1], ())
        self.cursor.close.assert_called_once()
        self.connection.close.assert_called_once()

    def test_filters_by_start_date(self):
        start = date(2026, 10, 1)

        get_billing_report(start_date=start)

        query, params = self.cursor.execute.call_args.args
        self.assertIn("b.bill_date >= %s", query)
        self.assertEqual(
            params,
            (datetime.combine(start, datetime.min.time()),),
        )

    def test_filters_by_end_date_including_full_day(self):
        end = date(2026, 10, 31)

        get_billing_report(end_date=end)

        query, params = self.cursor.execute.call_args.args
        self.assertIn("b.bill_date < %s", query)
        self.assertEqual(
            params,
            (
                datetime.combine(
                    date(2026, 11, 1),
                    datetime.min.time(),
                ),
            ),
        )

    def test_filters_by_both_dates(self):
        start = date(2026, 10, 1)
        end = date(2026, 10, 31)

        get_billing_report(start_date=start, end_date=end)

        query, params = self.cursor.execute.call_args.args
        self.assertIn("b.bill_date >= %s", query)
        self.assertIn("b.bill_date < %s", query)
        self.assertEqual(
            params,
            (
                datetime.combine(start, datetime.min.time()),
                datetime.combine(
                    date(2026, 11, 1),
                    datetime.min.time(),
                ),
            ),
        )

    def test_rejects_start_date_after_end_date(self):
        with self.assertRaises(ValueError):
            get_billing_report(
                start_date=date(2026, 10, 31),
                end_date=date(2026, 10, 1),
            )

        self.mock_get_connection.assert_not_called()

    def test_rejects_invalid_date_types(self):
        for kwargs in (
            {"start_date": "2026-10-01"},
            {"end_date": "2026-10-31"},
        ):
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(ValueError):
                    get_billing_report(**kwargs)

        self.mock_get_connection.assert_not_called()
class PaymentSummaryTests(unittest.TestCase):

    def setUp(self):
        self.patcher = patch("reports.report_generator.get_connection")
        self.mock_get_connection = self.patcher.start()

        self.connection = MagicMock()
        self.cursor = MagicMock()

        self.mock_get_connection.return_value = self.connection
        self.connection.cursor.return_value = self.cursor

    def tearDown(self):
        self.patcher.stop()

    def test_returns_payment_summary(self):
        expected = [
            {
                "payment_status": "Paid",
                "bill_count": 3,
                "total_amount": Decimal("2250.00"),
            },
            {
                "payment_status": "Pending",
                "bill_count": 2,
                "total_amount": Decimal("1500.00"),
            },
        ]
        self.cursor.fetchall.return_value = expected

        result = get_payment_summary()

        self.assertEqual(result, expected)
        self.connection.cursor.assert_called_once_with(dictionary=True)
        self.cursor.execute.assert_called_once()
        self.cursor.close.assert_called_once()
        self.connection.close.assert_called_once()

    def test_returns_empty_list_when_no_bills_exist(self):
        self.cursor.fetchall.return_value = []

        result = get_payment_summary()

        self.assertEqual(result, [])

    def test_closes_resources_when_database_query_fails(self):
        self.cursor.execute.side_effect = RuntimeError("Database error")

        with self.assertRaisesRegex(RuntimeError, "Database error"):
            get_payment_summary()

        self.cursor.close.assert_called_once()
        self.connection.close.assert_called_once()
class CSVFormulaSafetyTests(unittest.TestCase):

    def test_prefixes_potential_formula_values(self):
        from reports.report_generator import _format_csv_value

        for value in [
            "=1+1",
            "+SUM(A1:A2)",
            "-1+2",
            "@SUM(A1:A2)",
            "   =1+1",
        ]:
            with self.subTest(value=value):
                self.assertEqual(
                    _format_csv_value(value),
                    "'" + value,
                )

    def test_preserves_normal_text_and_numeric_values(self):
        from reports.report_generator import _format_csv_value

        self.assertEqual(_format_csv_value("Test Patient"), "Test Patient")
        self.assertEqual(_format_csv_value(123), 123)
        self.assertEqual(
            _format_csv_value(Decimal("750.00")),
            "750.00",
        )
class PatientReportTests(unittest.TestCase):

    def setUp(self):
        self.patcher = patch("reports.report_generator.get_connection")
        self.mock_get_connection = self.patcher.start()

        self.connection = MagicMock()
        self.cursor = MagicMock()

        self.mock_get_connection.return_value = self.connection
        self.connection.cursor.return_value = self.cursor

    def tearDown(self):
        self.patcher.stop()

    def test_returns_patient_records(self):
        expected = [
            {
                "patient_id": 1,
                "full_name": "Test Patient",
                "age": 30,
                "appointment_count": 2,
            }
        ]
        self.cursor.fetchall.return_value = expected

        result = get_patient_report()

        self.assertEqual(result, expected)
        self.connection.cursor.assert_called_once_with(dictionary=True)
        self.cursor.execute.assert_called_once()

        query = self.cursor.execute.call_args.args[0]
        self.assertIn("LEFT JOIN appointments", query)
        self.assertIn("COUNT(a.appointment_id)", query)

        self.cursor.close.assert_called_once()
        self.connection.close.assert_called_once()

    def test_returns_empty_list_when_no_patients_exist(self):
        self.cursor.fetchall.return_value = []

        result = get_patient_report()

        self.assertEqual(result, [])

    def test_closes_resources_when_database_query_fails(self):
        self.cursor.execute.side_effect = RuntimeError("Database error")

        with self.assertRaisesRegex(RuntimeError, "Database error"):
            get_patient_report()

        self.cursor.close.assert_called_once()
        self.connection.close.assert_called_once()
class DoctorReportTests(unittest.TestCase):

    def setUp(self):
        self.patcher = patch("reports.report_generator.get_connection")
        self.mock_get_connection = self.patcher.start()

        self.connection = MagicMock()
        self.cursor = MagicMock()

        self.mock_get_connection.return_value = self.connection
        self.connection.cursor.return_value = self.cursor

    def tearDown(self):
        self.patcher.stop()

    def test_returns_doctor_records(self):
        expected = [
            {
                "doctor_id": 1,
                "full_name": "Test Doctor",
                "specialization": "General Medicine",
                "appointment_count": 3,
            }
        ]
        self.cursor.fetchall.return_value = expected

        result = get_doctor_report()

        self.assertEqual(result, expected)
        self.connection.cursor.assert_called_once_with(dictionary=True)
        self.cursor.execute.assert_called_once()

        query = self.cursor.execute.call_args.args[0]
        self.assertIn("LEFT JOIN appointments", query)
        self.assertIn("COUNT(a.appointment_id)", query)

        self.cursor.close.assert_called_once()
        self.connection.close.assert_called_once()

    def test_returns_empty_list_when_no_doctors_exist(self):
        self.cursor.fetchall.return_value = []

        result = get_doctor_report()

        self.assertEqual(result, [])

    def test_closes_resources_when_database_query_fails(self):
        self.cursor.execute.side_effect = RuntimeError("Database error")

        with self.assertRaisesRegex(RuntimeError, "Database error"):
            get_doctor_report()

        self.cursor.close.assert_called_once()
        self.connection.close.assert_called_once()
if __name__ == "__main__":
    unittest.main()