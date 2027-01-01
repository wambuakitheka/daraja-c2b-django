from django.test import TestCase, override_settings
from unittest.mock import patch

from .models import Payment

TOKEN = "a" * 64

@override_settings(
    SHORTCODE="600000",
    CALLBACK_TOKEN=TOKEN,
    CALLBACK_BASE="https://example.com",
    CONSUMER_KEY="test",
    CONSUMER_SECRET="test",
)
class PaymentTests(TestCase):
    def payload(self):
        return {
            "TransID": "TEST123456",
            "BusinessShortCode": "600000",
            "TransAmount": "10.00",
            "BillRefNumber": "TEST",
        }

    def send(self, kind, payload=None, token=TOKEN):
        return self.client.post(
            f"/hooks/{token}/{kind}/",
            payload or self.payload(),
            content_type="application/json",
        )

    def test_dashboard(self):
        self.assertEqual(self.client.get("/").status_code, 200)

    def test_validation_does_not_create_payment(self):
        self.assertEqual(self.send("validation").json()["ResultCode"], "0")
        self.assertEqual(Payment.objects.count(), 0)

    def test_confirmation_and_duplicate(self):
        self.send("confirmation")
        self.send("confirmation")
        self.assertEqual(Payment.objects.count(), 1)

    def test_conflicting_duplicate(self):
        self.send("confirmation")
        data = self.payload()
        data["TransAmount"] = "20.00"
        self.assertEqual(self.send("confirmation", data).status_code, 409)

    def test_wrong_token(self):
        self.assertEqual(
            self.send("confirmation", token="b" * 64).status_code, 404
        )

    def test_wrong_shortcode(self):
        data = self.payload()
        data["BusinessShortCode"] = "123456"
        self.assertEqual(self.send("confirmation", data).json()["ResultCode"], "C2B00015")
        self.assertEqual(Payment.objects.count(), 0)

    @patch("c2b.views.provider_post", return_value="Accepted")
    def test_simulation(self, provider):
        self.client.post("/simulate/", {"amount": "1", "reference": "TEST"})
        provider.assert_called_once()
        self.assertEqual(Payment.objects.count(), 0)

    @patch("c2b.views.provider_post", return_value="Accepted")
    def test_registration(self, provider):
        self.client.post("/register/")
        provider.assert_called_once()


    @patch("c2b.views.requests.get")
    @patch("c2b.views.requests.post")
    def test_provider_accepts_zero_padded_response(self, post, get):
        from .views import provider_post

        get.return_value.json.return_value = {"access_token": "test"}
        post.return_value.status_code = 200

        for code in ("0", 0, "00000000"):
            post.return_value.json.return_value = {"ResponseCode": code}
            self.assertEqual(
                provider_post("/test", {}),
                "Daraja accepted the request.",
            )

        post.return_value.status_code = 500
        self.assertNotEqual(
            provider_post("/test", {}),
            "Daraja accepted the request.",
        )

    @patch("c2b.views.requests.get")
    @patch("c2b.views.requests.post")
    def test_non_json_provider_response(self, post, get):
        from .views import provider_post

        get.return_value.json.return_value = {"access_token": "test"}
        post.return_value.status_code = 502
        post.return_value.json.side_effect = ValueError()

        self.assertIn("HTTP 502", provider_post("/test", {}))
