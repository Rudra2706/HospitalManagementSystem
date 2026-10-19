import unittest
from unittest.mock import MagicMock, patch

from modules.search_sort import search_records, sort_records


class SearchRecordsTests(unittest.TestCase):

    def setUp(self):
        self.patcher = patch("modules.search_sort.get_connection")
        self.mock_get_connection = self.patcher.start()

        self.connection = MagicMock()
        self.connection.is_connected.return_value = True
        self.cursor = MagicMock()

        self.mock_get_connection.return_value = self.connection
        self.connection.cursor.return_value = self.cursor

    def tearDown(self):
        self.patcher.stop()

    def test_search_patients_by_name(self):
        expected = [{"patient_id": 1, "full_name": "Test Patient"}]
        self.cursor.fetchall.return_value = expected

        result = search_records("patients", "full_name", "Test")

        self.assertEqual(result, expected)
        query, params = self.cursor.execute.call_args.args
        self.assertIn("WHERE CAST(full_name AS CHAR) LIKE %s", query)
        self.assertEqual(params, ("%Test%",))
        self.assertIn("ORDER BY patient_id", query)

    def test_search_doctors_by_specialization(self):
        self.cursor.fetchall.return_value = []

        result = search_records("doctors", "specialization", "Cardiology")

        self.assertEqual(result, [])
        query, params = self.cursor.execute.call_args.args
        self.assertIn("ORDER BY doctor_id", query)
        self.assertEqual(params, ("%Cardiology%",))

    def test_search_trims_search_term(self):
        search_records("patients", "full_name", "  Test  ")

        _, params = self.cursor.execute.call_args.args
        self.assertEqual(params, ("%Test%",))

    def test_search_rejects_invalid_table(self):
        with self.assertRaises(ValueError):
            search_records("bills", "full_name", "Test")

        self.mock_get_connection.assert_not_called()

    def test_search_rejects_invalid_field(self):
        with self.assertRaises(ValueError):
            search_records("patients", "address; DROP TABLE patients", "Test")

        self.mock_get_connection.assert_not_called()

    def test_search_rejects_empty_term(self):
        for term in ("", "   ", None, 123):
            with self.subTest(term=term):
                with self.assertRaises(ValueError):
                    search_records("patients", "full_name", term)

        self.mock_get_connection.assert_not_called()

    def test_search_closes_resources(self):
        search_records("patients", "full_name", "Test")

        self.cursor.close.assert_called_once()
        self.connection.close.assert_called_once()

    def test_search_closes_resources_after_query_error(self):
        self.cursor.execute.side_effect = RuntimeError("Query failed")

        with self.assertRaisesRegex(RuntimeError, "Query failed"):
            search_records("patients", "full_name", "Test")

        self.cursor.close.assert_called_once()
        self.connection.close.assert_called_once()


class SortRecordsTests(unittest.TestCase):

    def setUp(self):
        self.patcher = patch("modules.search_sort.get_connection")
        self.mock_get_connection = self.patcher.start()

        self.connection = MagicMock()
        self.connection.is_connected.return_value = True
        self.cursor = MagicMock()

        self.mock_get_connection.return_value = self.connection
        self.connection.cursor.return_value = self.cursor

    def tearDown(self):
        self.patcher.stop()

    def test_sort_patients_ascending(self):
        expected = [{"patient_id": 1}, {"patient_id": 2}]
        self.cursor.fetchall.return_value = expected

        result = sort_records("patients", "patient_id")

        self.assertEqual(result, expected)
        query = self.cursor.execute.call_args.args[0]
        self.assertIn("ORDER BY patient_id ASC", query)

    def test_sort_doctors_descending(self):
        sort_records("doctors", "consultation_fee", descending=True)

        query = self.cursor.execute.call_args.args[0]
        self.assertIn("ORDER BY consultation_fee DESC", query)

    def test_sort_rejects_invalid_table(self):
        with self.assertRaises(ValueError):
            sort_records("bills", "bill_id")

        self.mock_get_connection.assert_not_called()

    def test_sort_rejects_invalid_field(self):
        with self.assertRaises(ValueError):
            sort_records("patients", "address; DROP TABLE patients")

        self.mock_get_connection.assert_not_called()

    def test_sort_rejects_non_boolean_direction(self):
        for value in (1, 0, "DESC", None):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    sort_records("patients", "patient_id", value)

        self.mock_get_connection.assert_not_called()

    def test_sort_closes_resources(self):
        sort_records("doctors", "full_name")

        self.cursor.close.assert_called_once()
        self.connection.close.assert_called_once()

    def test_sort_closes_resources_after_query_error(self):
        self.cursor.execute.side_effect = RuntimeError("Query failed")

        with self.assertRaisesRegex(RuntimeError, "Query failed"):
            sort_records("doctors", "full_name")

        self.cursor.close.assert_called_once()
        self.connection.close.assert_called_once()


if __name__ == "__main__":
    unittest.main()