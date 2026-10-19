
import unittest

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


if __name__ == "__main__":
    unittest.main()
