
import unittest
from unittest.mock import MagicMock, patch
from decimal import Decimal
from modules.billing import (
    _validate_charge,
    _validate_payment_method,
    _calculate_total,
    create_bill,
    get_all_bills,
    get_bill_by_id,
    update_payment_status
)


class BillingValidationTests(unittest.TestCase):

    def test_accepts_integer_charge(self):
        self.assertEqual(_validate_charge(100, "fee"), Decimal("100.00"))

    def test_accepts_decimal_charge(self):
        self.assertEqual(
            _validate_charge(Decimal("125.50"), "fee"),
            Decimal("125.50"),
        )

    def test_accepts_zero_charge(self):
        self.assertEqual(_validate_charge(0, "fee"), Decimal("0.00"))

    def test_accepts_numeric_string(self):
        self.assertEqual(_validate_charge("250.75", "fee"), Decimal("250.75"))

    def test_rejects_negative_charge(self):
        with self.assertRaises(ValueError):
            _validate_charge(-1, "fee")

    def test_rejects_invalid_numeric_charge(self):
        for value in ("abc", None, object()):
            with self.subTest(value=repr(value)):
                with self.assertRaises(ValueError):
                    _validate_charge(value, "fee")

    def test_rejects_boolean_charge(self):
        with self.assertRaises(ValueError):
            _validate_charge(True, "fee")

    def test_rejects_nan_and_infinity(self):
        for value in ("NaN", "Infinity", "-Infinity"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    _validate_charge(value, "fee")

    def test_rejects_more_than_two_decimal_places(self):
        with self.assertRaises(ValueError):
            _validate_charge("10.123", "fee")

    def test_rejects_charge_above_decimal_column_limit(self):
        with self.assertRaises(ValueError):
            _validate_charge("100000000.00", "fee")

    def test_accepts_all_payment_methods(self):
        for method in ("Cash", "Card", "UPI", "Other"):
            with self.subTest(method=method):
                self.assertEqual(_validate_payment_method(method), method)

    def test_accepts_none_payment_method(self):
        self.assertIsNone(_validate_payment_method(None))

    def test_rejects_invalid_payment_methods(self):
        for method in ("cash", "Cheque", "", 123):
            with self.subTest(method=method):
                with self.assertRaises(ValueError):
                    _validate_payment_method(method)

    def test_calculates_total_correctly(self):
        result = _calculate_total("500", "150.50", "25")

        self.assertEqual(
            result,
            (
                Decimal("500.00"),
                Decimal("150.50"),
                Decimal("25.00"),
                Decimal("675.50"),
            ),
        )

    def test_rejects_total_above_decimal_column_limit(self):
        with self.assertRaises(ValueError):
            _calculate_total("99999999.99", "0.01", "0")

class CreateBillTests(unittest.TestCase):

    def setUp(self):
        self.connection = MagicMock()
        self.cursor = MagicMock()
        self.connection.cursor.return_value = self.cursor
        self.cursor.lastrowid = 17
        self.cursor.fetchone.return_value = (5,)

    @patch("modules.billing.get_connection")
    def test_create_bill_success(self, mock_connection):
        mock_connection.return_value = self.connection

        bill_id = create_bill(5, "500.00", "150.50", "25.00", "UPI")

        self.assertEqual(bill_id, 17)
        self.connection.commit.assert_called_once()
        self.connection.rollback.assert_not_called()
        self.cursor.close.assert_called_once()
        self.connection.close.assert_called_once()

        self.assertEqual(self.cursor.execute.call_count, 2)
        query, params = self.cursor.execute.call_args_list[1].args
        self.assertIn("INSERT INTO bills", query)
        self.assertEqual(
            params,
            (
                5,
                Decimal("500.00"),
                Decimal("150.50"),
                Decimal("25.00"),
                Decimal("675.50"),
                "UPI",
            ),
        )

    @patch("modules.billing.get_connection")
    def test_bill_defaults_to_zero_extra_charges(self, mock_connection):
        mock_connection.return_value = self.connection

        create_bill(5, 500)

        _, params = self.cursor.execute.call_args_list[1].args

        self.assertEqual(params[0], 5)                  # appointment_id
        self.assertEqual(params[1], Decimal("500.00"))  # consultation_fee
        self.assertEqual(params[2], Decimal("0.00"))    # medication_charges
        self.assertEqual(params[3], Decimal("0.00"))    # other_charges
        self.assertEqual(params[4], Decimal("500.00"))  # total_amount
        self.assertIsNone(params[5])                    # payment_method

    @patch("modules.billing.get_connection")
    def test_rejects_nonexistent_appointment(self, mock_connection):
        mock_connection.return_value = self.connection
        self.cursor.fetchone.return_value = None

        with self.assertRaisesRegex(ValueError, "does not exist"):
            create_bill(999, 500)

        self.connection.rollback.assert_called_once()
        self.assertEqual(self.cursor.execute.call_count, 1)
        self.cursor.close.assert_called_once()
        self.connection.close.assert_called_once()

    @patch("modules.billing.get_connection")
    def test_invalid_appointment_id_does_not_connect(self, mock_connection):
        for appointment_id in (0, -1, "5", True):
            with self.subTest(appointment_id=appointment_id):
                with self.assertRaises(ValueError):
                    create_bill(appointment_id, 500)

        mock_connection.assert_not_called()

    @patch("modules.billing.get_connection")
    def test_invalid_charge_does_not_connect(self, mock_connection):
        with self.assertRaises(ValueError):
            create_bill(5, -100)

        mock_connection.assert_not_called()

    @patch("modules.billing.get_connection")
    def test_invalid_payment_method_does_not_connect(self, mock_connection):
        with self.assertRaises(ValueError):
            create_bill(5, 500, payment_method="Cheque")

        mock_connection.assert_not_called()

    @patch("modules.billing.get_connection")
    def test_database_error_rolls_back_and_reraises(self, mock_connection):
        mock_connection.return_value = self.connection
        self.cursor.execute.side_effect = RuntimeError("simulated DB failure")

        with self.assertRaisesRegex(RuntimeError, "simulated DB failure"):
            create_bill(5, 500)

        self.connection.rollback.assert_called_once()
        self.cursor.close.assert_called_once()
        self.connection.close.assert_called_once()
class BillRetrievalTests(unittest.TestCase):

    def setUp(self):
        self.connection_patcher = patch(
            "modules.billing.get_connection"
        )
        self.mock_get_connection = self.connection_patcher.start()

        self.connection = MagicMock()
        self.cursor = MagicMock()

        self.mock_get_connection.return_value = self.connection
        self.connection.cursor.return_value = self.cursor

    def tearDown(self):
        self.connection_patcher.stop()

    def test_get_all_bills_returns_records(self):
        expected = [
            {
                "bill_id": 1,
                "patient_name": "Test Patient",
                "doctor_name": "Test Doctor",
                "total_amount": Decimal("750.00"),
            }
        ]
        self.cursor.fetchall.return_value = expected

        result = get_all_bills()

        self.assertEqual(result, expected)
        self.connection.cursor.assert_called_once_with(
            dictionary=True
        )
        self.cursor.execute.assert_called_once()
        self.cursor.fetchall.assert_called_once()
        self.cursor.close.assert_called_once()
        self.connection.close.assert_called_once()

    def test_get_all_bills_returns_empty_list(self):
        self.cursor.fetchall.return_value = []

        result = get_all_bills()

        self.assertEqual(result, [])

    def test_get_bill_by_id_returns_record(self):
        expected = {
            "bill_id": 5,
            "appointment_id": 10,
            "patient_name": "Test Patient",
            "doctor_name": "Test Doctor",
            "total_amount": Decimal("750.00"),
        }
        self.cursor.fetchone.return_value = expected

        result = get_bill_by_id(5)

        self.assertEqual(result, expected)
        params = self.cursor.execute.call_args.args[1]
        self.assertEqual(params, (5,))
        self.cursor.close.assert_called_once()
        self.connection.close.assert_called_once()

    def test_get_bill_by_id_returns_none_when_missing(self):
        self.cursor.fetchone.return_value = None

        result = get_bill_by_id(999)

        self.assertIsNone(result)

    def test_get_bill_by_id_rejects_invalid_ids(self):
        invalid_ids = [0, -1, "5", 1.5, True, None]

        for bill_id in invalid_ids:
            with self.subTest(bill_id=bill_id):
                with self.assertRaises(ValueError):
                    get_bill_by_id(bill_id)

        self.mock_get_connection.assert_not_called()
class UpdatePaymentStatusTests(unittest.TestCase):

    def setUp(self):
        self.connection_patcher = patch(
            "modules.billing.get_connection"
        )
        self.mock_get_connection = self.connection_patcher.start()

        self.connection = MagicMock()
        self.cursor = MagicMock()

        self.mock_get_connection.return_value = self.connection
        self.connection.cursor.return_value = self.cursor

    def tearDown(self):
        self.connection_patcher.stop()

    def test_marks_pending_bill_as_paid(self):
        self.cursor.rowcount = 1

        result = update_payment_status(5, "Paid", "UPI")

        self.assertTrue(result)
        self.cursor.execute.assert_called_once()
        params = self.cursor.execute.call_args.args[1]
        self.assertEqual(params, ("Paid", "UPI", 5))
        self.connection.commit.assert_called_once()

    def test_marks_pending_bill_as_cancelled(self):
        self.cursor.rowcount = 1

        result = update_payment_status(5, "Cancelled")

        self.assertTrue(result)
        params = self.cursor.execute.call_args.args[1]
        self.assertEqual(params, ("Cancelled", None, 5))
        self.connection.commit.assert_called_once()

    def test_returns_false_when_bill_is_not_pending_or_missing(self):
        self.cursor.rowcount = 0

        result = update_payment_status(999, "Paid", "Cash")

        self.assertFalse(result)
        self.connection.commit.assert_called_once()

    def test_rejects_invalid_bill_ids(self):
        for bill_id in [0, -1, "5", 1.5, True, None]:
            with self.subTest(bill_id=bill_id):
                with self.assertRaises(ValueError):
                    update_payment_status(bill_id, "Paid", "Cash")

        self.mock_get_connection.assert_not_called()

    def test_rejects_invalid_status(self):
        with self.assertRaises(ValueError):
            update_payment_status(5, "Pending")

        self.mock_get_connection.assert_not_called()

    def test_paid_status_requires_payment_method(self):
        with self.assertRaises(ValueError):
            update_payment_status(5, "Paid")

        self.mock_get_connection.assert_not_called()

    def test_rejects_invalid_payment_method(self):
        with self.assertRaises(ValueError):
            update_payment_status(5, "Paid", "Bitcoin")

        self.mock_get_connection.assert_not_called()

    def test_database_error_rolls_back_and_reraises(self):
        self.cursor.execute.side_effect = RuntimeError("Database error")

        with self.assertRaisesRegex(RuntimeError, "Database error"):
            update_payment_status(5, "Paid", "Card")

        self.connection.rollback.assert_called_once()
        self.connection.commit.assert_not_called()
        self.cursor.close.assert_called_once()
        self.connection.close.assert_called_once()


if __name__ == "__main__":
    unittest.main()
