from copy import deepcopy
from unittest import TestCase
from unittest.mock import patch

from fastapi.testclient import TestClient

from src import app as app_module


class ActivityTests(TestCase):
    def setUp(self):
        state = patch.object(app_module, "activities", deepcopy(app_module.activities))
        state.start()
        self.addCleanup(state.stop)
        self.client = TestClient(app_module.app)
        self.addCleanup(self.client.close)

    def test_lists_activities_with_details(self):
        response = self.client.get("/activities")

        self.assertEqual(response.status_code, 200)
        activities = response.json()
        self.assertIsInstance(activities, dict)
        chess = activities["Chess Club"]
        self.assertIsInstance(chess["description"], str)
        self.assertIsInstance(chess["schedule"], str)
        self.assertIsInstance(chess["max_participants"], int)
        self.assertIsInstance(chess["participants"], list)

    def test_signup_adds_participant_to_activity_listing(self):
        email = "test+signup@example.com"

        response = self.client.post("/activities/Chess%20Club/signup", params={"email": email})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"message": f"Signed up {email} for Chess Club"})
        activities = self.client.get("/activities").json()
        self.assertIn(email, activities["Chess Club"]["participants"])

    def test_duplicate_signup_does_not_add_participant_again(self):
        path = "/activities/Chess%20Club/signup"
        email = "test+duplicate@example.com"
        params = {"email": email}
        self.assertEqual(self.client.post(path, params=params).status_code, 200)

        response = self.client.post(path, params=params)

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json(), {"detail": "Student already signed up for this activity"})
        activities = self.client.get("/activities").json()
        self.assertEqual(activities["Chess Club"]["participants"].count(email), 1)

    def test_signup_for_unknown_activity_returns_not_found(self):
        response = self.client.post(
            "/activities/Missing%20Club/signup", params={"email": "test@example.com"}
        )

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json(), {"detail": "Activity not found"})

    def test_signup_requires_email_query_parameter(self):
        response = self.client.post("/activities/Chess%20Club/signup")

        self.assertEqual(response.status_code, 422)
        locations = [error["loc"] for error in response.json()["detail"]]
        self.assertIn(["query", "email"], locations)

    def test_root_redirects_to_static_index(self):
        response = self.client.get("/", follow_redirects=False)

        self.assertEqual(response.status_code, 307)
        self.assertEqual(response.headers["location"], "/static/index.html")
