from django.contrib.auth.models import User
from django.test import Client, TestCase, override_settings

from screens.models import Screen


@override_settings(IP_ACCESS_CONTROL_ENABLED=True, DEBUG=False)
class ClockAccessTests(TestCase):
    """`/clock` is gated by the IP middleware alone: staff or a known device."""

    def setUp(self):
        self.client = Client()

    def test_registered_screen_ip_is_served(self):
        Screen.objects.create(name="Foyer", ip="10.0.0.5")
        resp = self.client.get("/clock", REMOTE_ADDR="10.0.0.5")
        self.assertEqual(resp.status_code, 200)
        self.assertTemplateUsed(resp, "screens/clock.html")

    def test_staff_session_is_served_from_any_address(self):
        self.client.force_login(
            User.objects.create_user("ed", "e@x", "pw", is_staff=True))
        resp = self.client.get("/clock", REMOTE_ADDR="203.0.113.9")
        self.assertEqual(resp.status_code, 200)

    def test_unknown_address_is_sent_to_login(self):
        resp = self.client.get(
            "/clock", REMOTE_ADDR="203.0.113.9", HTTP_ACCEPT="text/html")
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/admin/login/", resp["Location"])

    def test_unknown_address_non_html_is_forbidden(self):
        resp = self.client.get("/clock", REMOTE_ADDR="203.0.113.9")
        self.assertEqual(resp.status_code, 403)

    def test_non_staff_login_is_not_enough(self):
        self.client.force_login(User.objects.create_user("bob", "b@x", "pw"))
        resp = self.client.get(
            "/clock", REMOTE_ADDR="203.0.113.9", HTTP_ACCEPT="text/html")
        self.assertEqual(resp.status_code, 302)


@override_settings(IP_ACCESS_CONTROL_ENABLED=False, TIME_ZONE="Europe/London")
class ClockContentTests(TestCase):

    def test_page_carries_server_time_and_zone(self):
        resp = Client().get("/clock")
        self.assertEqual(resp.context["time_zone"], "Europe/London")
        self.assertIsInstance(resp.context["server_now_ms"], int)
        self.assertContains(resp, 'var TIME_ZONE = "Europe/London"')
        self.assertContains(resp, "uoe-logo.png")
