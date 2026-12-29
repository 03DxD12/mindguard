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

        # Unauthenticated user-specific alias must return 401
        self.assertEqual(self.client.get("/api/affirmations/daily/1").status_code, 401)

        # Authenticated user receives their mood-aware daily affirmation
        signup_res = self.client.post(
            "/api/signup",
            json={
                "fullname": "Affirmation User",
                "email": "affirm@lspu.edu.ph",
                "student_id": "2024-7777",
                "program": "BSCS",
                "password": "StrongPassword123",
            },
        )
        self.assertEqual(signup_res.status_code, 200)
        token = signup_res.json()["access_token"]
        uid = signup_res.json()["user"]["id"]
        res2 = self.client.get(
            f"/api/affirmations/daily/{uid}",
            headers={"Authorization": f"Bearer {token}"},
        )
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
        self.assertEqual(bad_journal.status_code, 401)

    def test_auth_and_ownership_boundaries(self):
        # Unauthenticated private & admin endpoints must return 401
        self.assertEqual(self.client.get("/api/journal/1").status_code, 401)
        self.assertEqual(self.client.get("/api/admin/summary").status_code, 401)

        # Sign up a student and obtain bearer token
        signup_res = self.client.post(
            "/api/signup",
            json={
                "fullname": "Auth Tester",
                "email": "authtester@lspu.edu.ph",
                "student_id": "2024-9999",
                "program": "BSCS",
                "password": "StrongPassword123",
            },
        )
        self.assertEqual(signup_res.status_code, 200)
        body = signup_res.json()
        self.assertIn("access_token", body)
        uid = body["user"]["id"]
        headers = {"Authorization": f"Bearer {body['access_token']}"}

        # Own journal access succeeds; empty text still rejected with 422
        self.assertEqual(self.client.get(f"/api/journal/{uid}", headers=headers).status_code, 200)
        self.assertEqual(self.client.post(f"/api/journal/{uid}", json={"text": ""}, headers=headers).status_code, 422)

        # Cross-user and admin access must be forbidden (403)
        self.assertEqual(self.client.get(f"/api/journal/{uid + 1}", headers=headers).status_code, 403)
        self.assertEqual(self.client.get("/api/admin/summary", headers=headers).status_code, 403)
        self.assertEqual(self.client.get(f"/api/affirmations/daily/{uid + 1}", headers=headers).status_code, 403)
        self.assertEqual(self.client.get("/api/ai/decisions/test-low-1", headers=headers).status_code, 403)

    def test_anti_cloning_origin_headers_and_revocation(self):
        # Test D: Unauthorized Origin rejected with 403
        bad_origin = self.client.get(
            "/api/affirmation/daily",
            headers={"Origin": "https://evil-clone.example"},
        )
        self.assertEqual(bad_origin.status_code, 403)

        # Authorized Origin succeeds and returns security headers (Test G)
        ok_origin = self.client.get(
            "/api/affirmation/daily",
            headers={"Origin": "http://localhost:5173"},
        )
        self.assertEqual(ok_origin.status_code, 200)
        self.assertEqual(ok_origin.headers.get("x-content-type-options"), "nosniff")
        self.assertEqual(ok_origin.headers.get("x-frame-options"), "DENY")
        self.assertEqual(ok_origin.headers.get("cache-control"), "no-store")

        # Test G: Production file & docs exposure disabled by default
        self.assertEqual(self.client.get("/.env").status_code, 404)
        self.assertEqual(self.client.get("/docs").status_code, 404)

        # Test E/F: Server-side logout revokes token immediately
        res = self.client.post(
            "/api/signup",
            json={
                "fullname": "Revoke Tester",
                "email": "revoke@lspu.edu.ph",
                "student_id": "2024-8888",
                "program": "BSIT",
                "password": "StrongPassword123",
            },
        )
        self.assertEqual(res.status_code, 200)
        token = res.json()["access_token"]
        uid = res.json()["user"]["id"]
        headers = {"Authorization": f"Bearer {token}"}

        self.assertEqual(self.client.get(f"/api/mood/{uid}", headers=headers).status_code, 200)
        self.assertEqual(self.client.post("/api/logout", headers=headers).status_code, 200)
        self.assertEqual(self.client.get(f"/api/mood/{uid}", headers=headers).status_code, 401)

        # Test B/F: Forged JWT rejected
        forged = self.client.get(f"/api/mood/{uid}", headers={"Authorization": "Bearer a.b.c"})
        self.assertEqual(forged.status_code, 401)


if __name__ == "__main__":
    unittest.main()

