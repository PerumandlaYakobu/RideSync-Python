"Checks rider registration, availability, request queues, and rider API behavior."

from django.test import TestCase
from rest_framework.test import APIClient

from core.redis_client import RIDER_CURRENT_LOCATION_KEY, set_redis_client
from core.test_utils import InMemoryRedis
from riders.models import Vehicle


class RiderApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.redis = InMemoryRedis()
        set_redis_client(self.redis)

    def tearDown(self):
        set_redis_client(None)

    def _sample_rider_payload(self):
        return {
            "name": "Rahul Verma",
            "phone": 9123456789,
            "email": "rahul@example.com",
            "drivingLicenseNumber": "DL-MH-12345",
            "vehicle": {
                "vehicleNumber": "TS09AB1234",
                "vehicleType": "bike",
                "vehicleCapacity": 1,
                "brand": "Honda",
                "model": "Activa 6G",
                "color": "Black",
            },
        }

    def test_rider_register_get_status_and_delete(self):
        res = self.client.post("/rider/register", self._sample_rider_payload(), format="json")
        self.assertEqual(res.status_code, 200)
        rider = res.json()
        rider_id = rider["riderId"]
        self.assertEqual(rider["status"], "OFFLINE")
        self.assertEqual(rider["vehicle"]["vehicleType"], "BIKE")

        # POST /rider/getrider returns raw Rider JSON
        get_res = self.client.post(f"/rider/getrider?id={rider_id}")
        self.assertEqual(get_res.status_code, 200)
        self.assertEqual(get_res.json()["name"], "Rahul Verma")

        # Duplicate returns statusCode 208
        dup_res = self.client.post("/rider/register", self._sample_rider_payload(), format="json")
        self.assertEqual(dup_res.json()["statusCode"], 208)

        # Put rider into Redis GEO and verify BUSY removes it
        self.redis.geoadd(RIDER_CURRENT_LOCATION_KEY, [78.4867, 17.385, f"{rider_id}_BIKE"])
        status_res = self.client.patch(f"/rider/status?riderId={rider_id}&status=BUSY")
        self.assertEqual(status_res.json()["statusCode"], 200)
        self.assertEqual(status_res.json()["data"]["status"], "BUSY")
        self.assertNotIn(f"{rider_id}_BIKE", self.redis.geo.get(RIDER_CURRENT_LOCATION_KEY, {}))

        # Delete rider also cascades to Vehicle
        del_res = self.client.delete(f"/rider/deleterider?id={rider_id}")
        self.assertEqual(del_res.json()["statusCode"], 200)
        self.assertEqual(Vehicle.objects.count(), 0)

    def test_rider_validation_uses_camel_case_status_code(self):
        res = self.client.post("/rider/register", {"name": "X"}, format="json")
        self.assertEqual(res.json()["statusCode"], 406)
        self.assertEqual(res.json()["message"], "INVALID DATA")
