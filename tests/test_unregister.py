from unittest import TestCase

from fastapi.testclient import TestClient

from src.app import app


class UnregisterTests(TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.addCleanup(self.client.close)

    def test_unregister_removes_only_the_selected_registration(self):
        email = "test+unregister@example.com"
        params = {"email": email}
        chess = "/activities/Chess%20Club"
        gym = "/activities/Gym%20Class"
        for activity in (chess, gym):
            self.addCleanup(self.client.delete, f"{activity}/participants", params=params)
            self.assertEqual(self.client.post(f"{activity}/signup", params=params).status_code, 200)

        before = self.client.get("/activities").json()
        response = self.client.delete(f"{chess}/participants", params=params)

        self.assertEqual(response.status_code, 200)
        after = self.client.get("/activities").json()
        before["Chess Club"]["participants"].remove(email)
        self.assertEqual(after, before)

    def test_unregister_missing_participant_or_activity_returns_not_found(self):
        for activity, detail in (
            ("Chess%20Club", "Student is not signed up for this activity"),
            ("Missing%20Club", "Activity not found"),
        ):
            with self.subTest(activity=activity):
                response = self.client.delete(
                    f"/activities/{activity}/participants",
                    params={"email": "not-registered@example.com"},
                )
                self.assertEqual(response.status_code, 404)
                self.assertEqual(response.json(), {"detail": detail})

    def test_responses_are_not_served_stale_from_cache(self):
        self.assertEqual(self.client.get("/activities").headers["cache-control"], "no-store")
        self.assertEqual(self.client.get("/static/app.js").headers["cache-control"], "no-cache")
