from django.test import Client, TestCase


class SmokeTests(TestCase):
    def test_root_redirects_to_project_list(self):
        response = Client().get("/")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/projects/list/", response.url)

    def test_project_list_ok(self):
        response = Client().get("/projects/list/")
        self.assertEqual(response.status_code, 200)
