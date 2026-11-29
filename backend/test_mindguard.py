import os
import tempfile
import unittest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import database
import main
import models


class MindGuardBackendTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmpdir = tempfile.TemporaryDirectory()
        test_db_path = os.path.join(cls._tmpdir.name, "test_mindguard.db")
        cls.engine = create_engine(
            f"sqlite:///{test_db_path}", connect_args={"check_same_thread": False}
        )
        cls.TestingSessionLocal = sessionmaker(
            autocommit=False, autoflush=False, bind=cls.engine
        )
        models.Base.metadata.create_all(bind=cls.engine)

        def override_get_db():
            db = cls.TestingSessionLocal()
            try:
                yield db
            finally:
                db.close()

        main.app.dependency_overrides[database.get_db] = override_get_db
        main.app.dependency_overrides[main.get_db] = override_get_db
        cls.client = TestClient(main.app)

    @classmethod
    def tearDownClass(cls):
        main.app.dependency_overrides.clear()
        cls.engine.dispose()
        cls._tmpdir.cleanup()

    def test_chat_low_risk_and_taglish(self):
        res = self.client.post(
            "/api/chat",
            json={
                "message": "Pagod na ako sa schoolwork pero kaya pa naman",
                "history": [],
                "session_id": "test-low-1",
                "turn": 1,
                "mood": "Okay",
            },
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(len(data["response"]) > 0)
        self.assertFalse((data.get("action") or "").startswith("crisis_"))

    def test_chat_crisis_detection(self):
        res = self.client.post(
            "/api/chat",
            json={
                "message": "I want to end my life tonight, I cannot go on",
                "history": [],
                "session_id": "test-crisis-1",
                "turn": 1,
                "mood": "Crisis",
            },
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue((data.get("action") or "").startswith("crisis_"))
        self.assertTrue(len(data["response"]) > 0)

    def test_chat_empty_message_handled(self):
        res = self.client.post(
            "/api/chat",
            json={
                "message": "",
                "history": [],
                "session_id": "test-empty-1",
                "turn": 1,
                "mood": "Okay",
            },
        )
        self.assertEqual(res.status_code, 200)
        self.assertTrue(len(res.json()["response"]) > 0)

    def test_daily_affirmation_and_user_alias(self):
        res1 = self.client.get("/api/affirmation/daily?mood=down")
        self.assertEqual(res1.status_code, 200)
        self.assertIn("affirmation", res1.json())

        res2 = self.client.get("/api/affirmations/daily/1")
        self.assertEqual(res2.status_code, 200)
        self.assertEqual(res2.json()["affirmation"], res1.json()["affirmation"])

    def test_password_hashing_and_validation(self):
        hashed = main.hash_password("SecurePass123")
        self.assertTrue(main.verify_password("SecurePass123", hashed))
        self.assertFalse(main.verify_password("WrongPass", hashed))

        bad_student = self.client.post(
            "/api/signup",
            json={
                "fullname": "Test Student",
                "email": "student@lspu.edu.ph",
                "student_id": "2024-0001",
                "program": "BSCS",
                "password": "123",
            },
        )
        self.assertEqual(bad_student.status_code, 422)

        bad_journal = self.client.post("/api/journal/1", json={"text": ""})
        self.assertEqual(bad_journal.status_code, 422)


if __name__ == "__main__":
    unittest.main()

