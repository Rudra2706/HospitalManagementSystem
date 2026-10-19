
import unittest

from modules.database import get_connection


class DatabaseTests(unittest.TestCase):

    def test_database_connection(self):
        """Check that Python can connect to the hospital database."""
        connection = get_connection()

        try:
            self.assertTrue(connection.is_connected())
        finally:
            connection.close()

    def test_required_tables_exist(self):
        """Check that all four required tables exist."""
        connection = get_connection()

        try:
            cursor = connection.cursor()
            cursor.execute("SHOW TABLES")
            tables = {row[0] for row in cursor.fetchall()}

            expected_tables = {
                "patients",
                "doctors",
                "appointments",
                "bills",
            }

            self.assertTrue(expected_tables.issubset(tables))
            cursor.close()
        finally:
            connection.close()

    def test_foreign_key_relationships(self):
        """Check that the required foreign keys exist."""
        connection = get_connection()

        try:
            cursor = connection.cursor()
            cursor.execute("""
                SELECT
                    TABLE_NAME,
                    COLUMN_NAME,
                    REFERENCED_TABLE_NAME,
                    REFERENCED_COLUMN_NAME
                FROM INFORMATION_SCHEMA.KEY_COLUMN_USAGE
                WHERE TABLE_SCHEMA = %s
                  AND REFERENCED_TABLE_NAME IS NOT NULL
            """, ("hospital_management",))

            relationships = {
                (row[0], row[1], row[2], row[3])
                for row in cursor.fetchall()
            }

            expected_relationships = {
                ("appointments", "patient_id", "patients", "patient_id"),
                ("appointments", "doctor_id", "doctors", "doctor_id"),
                ("bills", "appointment_id", "appointments", "appointment_id"),
            }

            self.assertTrue(
                expected_relationships.issubset(relationships)
            )
            cursor.close()
        finally:
            connection.close()


if __name__ == "__main__":
    unittest.main()
