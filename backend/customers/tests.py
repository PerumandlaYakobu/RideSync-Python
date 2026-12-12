"Checks customer registration, retrieval, and deletion API behavior."

from django.test import TestCase
from rest_framework.test import APIClient


class CustomerApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_customer_register_get_delete_and_duplicates(self):
        payload = {
            "name": "Alice Kumar",
            "phone": 9876543210,
            "email": "alice@example.com",
        }
        res = self.client.post("/customer/customerregister", payload, format="json")
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(body["statuscode"], 201)
        self.assertEqual(body["message"], "Customer register successfull")
        customer_id = body["data"]["id"]
        self.assertEqual(body["data"]["wallet"], 0.0)

        # Duplicate email/phone returns 208
        dup_res = self.client.post("/customer/customerregister", payload, format="json")
        self.assertEqual(dup_res.json()["statuscode"], 208)
        self.assertEqual(dup_res.json()["message"], "customer already exist")

        # Get customer
        get_res = self.client.get(f"/customer/getcustomer?id={customer_id}")
        self.assertEqual(get_res.json()["statuscode"], 201)
        self.assertEqual(get_res.json()["data"]["email"], "alice@example.com")

        # Delete customer
        del_res = self.client.delete(f"/customer/deletecustomer?id={customer_id}")
        self.assertEqual(del_res.json()["statuscode"], 201)

        # Missing customer returns 404
        missing_res = self.client.get(f"/customer/getcustomer?id={customer_id}")
        self.assertEqual(missing_res.json()["statuscode"], 404)

    def test_customer_validation_returns_406_invalid_data(self):
        res = self.client.post(
            "/customer/customerregister",
            {"name": "A", "phone": 12345, "email": "bad-email"},
            format="json",
        )
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(body["statuscode"], 406)
        self.assertEqual(body["message"], "INVALID DATA")
        self.assertIn("name", body["data"])
        self.assertIn("phone", body["data"])
        self.assertIn("email", body["data"])
