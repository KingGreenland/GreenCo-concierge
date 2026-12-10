import os
import unittest
from unittest.mock import patch

import database


class DedicatedDatabaseConnectionTests(unittest.TestCase):
    def test_matrix_reader_never_falls_back_to_general_database_url(self):
        with patch.dict(os.environ, {"DATABASE_URL": "postgresql://shared"}, clear=True):
            self.assertEqual(database.matrix_reader_database_url(), "")

    def test_matrix_writer_never_falls_back_to_general_database_url(self):
        with patch.dict(os.environ, {"DATABASE_URL": "postgresql://shared"}, clear=True):
            self.assertEqual(database.matrix_writer_database_url(), "")

    def test_clone_log_reader_and_writer_are_separate_credentials(self):
        with patch.dict(os.environ, {
            "DATABASE_URL": "postgresql://shared",
            "GREENCO_CLONE_LOG_READER_DATABASE_URL": "postgresql://reader",
            "GREENCO_CLONE_LOG_WRITER_DATABASE_URL": "postgresql://writer",
        }, clear=True):
            self.assertEqual(database.clone_log_reader_database_url(), "postgresql://reader")
            self.assertEqual(database.clone_log_writer_database_url(), "postgresql://writer")
            self.assertNotEqual(
                database.clone_log_reader_database_url(),
                database.clone_log_writer_database_url(),
            )


if __name__ == "__main__":
    unittest.main()
