"""Run with unittest, httpx and PAIR_TEST_DATABASE_URL pointing at an empty test DB with schema.sql loaded."""
import os
import unittest
from uuid import uuid4


@unittest.skipUnless(os.getenv("PAIR_TEST_DATABASE_URL"), "requires disposable PostgreSQL")
class Pairing(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.update(DATABASE_URL=os.environ["PAIR_TEST_DATABASE_URL"], SECRET_KEY="test-only")
        from fastapi.testclient import TestClient
        from main import app, pool
        cls.pool = pool
        cls.client = TestClient(app, base_url="https://testserver")

    def setUp(self):
        self.client.cookies.clear()
        self.start = self.client.post("/v1/pair/start", json={"hostname": "Office"}).json()
        self.code = self.start["user_code"].lower().replace("-", " ")
        self.poll = {"device_code": self.start["device_code"]}
        self.assertEqual(self.details().status_code, 401)
        self.signup()

    def signup(self):
        data = {"business": "Test", "email": f"{uuid4()}@example.com", "password": "test-password"}
        self.csrf = self.client.post("/api/auth/signup", json=data).json()["csrf"]

    def details(self):
        return self.client.get("/api/pair", params={"code": self.code})

    def decide(self, action="allow"):
        return self.client.post("/api/pair/decision", json={
            "code": self.code.replace(" ", ""), "action": action, "csrf": self.csrf})

    def poll_agent(self):
        return self.client.post("/v1/pair/poll", json=self.poll).json()

    def test_connect(self):
        self.assertEqual(self.details().json()["code"], self.start["user_code"])
        self.assertEqual(self.poll_agent()["status"], "pending")
        self.assertEqual(self.decide().status_code, 200)
        self.assertEqual(self.decide().status_code, 400)
        token = self.poll_agent()["token"]
        self.assertEqual(self.poll_agent(), {"status": "consumed"})
        self.assertEqual(self.details().json()["status"], "approved")
        result = self.client.get("/v1/agent/settings", headers={"Authorization": "Bearer " + token})
        self.assertEqual(result.json(), {"enabled_companies": []})
        self.assertEqual(self.details().json()["status"], "connected")
        self.signup()
        self.assertEqual(self.details().status_code, 404)

    def test_deny(self):
        self.assertEqual(self.decide("deny").status_code, 200)
        self.assertEqual(self.poll_agent(), {"status": "denied"})

    def test_expired_approval(self):
        self.assertEqual(self.decide().status_code, 200)
        with self.pool.connection() as conn:
            conn.execute("update pairing_requests set expires_at=now() where user_code=%s",
                         (self.start["user_code"],))
        self.assertEqual(self.poll_agent(), {"status": "expired"})
        self.assertEqual(self.details().json()["status"], "expired")
