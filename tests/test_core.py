import os
import unittest
from unittest.mock import patch

# Importing the core modules initializes their shared database singleton.
with patch.dict(os.environ, {"DATABASE_URL": "", "HOSPITAL_DB_PATH": ":memory:"}):
    from core.patient_registry import PatientRegistry
    from core.queue_manager import QueueManager
    from db.database import Database


class TestHospitalCore(unittest.TestCase):
    def setUp(self):
        database = Database(database_url="", db_path=":memory:")
        self.addCleanup(database.close)
        for module in ("patient_registry", "queue_manager", "notifications"):
            database_patch = patch(f"core.{module}.db", database)
            database_patch.start()
            self.addCleanup(database_patch.stop)

    def test_patient_registration(self):
        registry = PatientRegistry()
        p = registry.register_patient("Test User", "1990-01-01", "Male", "1234567890", "Test Address", "O+")
        self.assertIsNotNone(p.patient_id)
        self.assertEqual(p.name, "Test User")

        # Test duplicate phone: should return the existing patient
        p_dup = registry.register_patient("Other User", "1990-01-01", "Male", "1234567890", "Other Address", "O+")
        self.assertEqual(p_dup.patient_id, p.patient_id)

    def test_queue_priority(self):
        registry = PatientRegistry()
        qm = QueueManager(registry)

        p1 = registry.register_patient("P1", "1990-01-01", "Male", "111", "Add 1", "O+")
        p2 = registry.register_patient("P2", "1990-01-01", "Male", "222", "Add 2", "O+")

        # P1: Routine (Priority 3), P2: Emergency (Priority 1)
        qm.add_patient(p1, 3)
        qm.add_patient(p2, 1)

        priority, next_patient = qm.pop_next_patient()
        self.assertEqual(priority, 1)
        self.assertEqual(next_patient.name, "P2")

if __name__ == "__main__":
    unittest.main()
