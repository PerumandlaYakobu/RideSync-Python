"Checks booking creation and the ride lifecycle, including matching and state transitions."

from django.test import TestCase
from rest_framework.test import APIClient

from core.redis_client import (
    RIDER_CURRENT_LOCATION_KEY,
    booking_candidates_key,
    booking_request_json_key,
    rider_request_key,
    set_redis_client,
    trip_rider_location_key,
)
from core.test_utils import InMemoryRedis


class BookingLifecycleTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.redis = InMemoryRedis()
        set_redis_client(self.redis)

        self.rider1 = self._create_rider("Rider One", 9000000001, "r1@example.com", "BIKE", "TS01AA1111")
        self.rider2 = self._create_rider("Rider Two", 9000000002, "r2@example.com", "BIKE", "TS01AA2222")
        self.car_rider = self._create_rider("Car Rider", 9000000003, "r3@example.com", "CAR", "TS01AA3333")
        self.far_rider = self._create_rider("Far Rider", 9000000004, "r4@example.com", "BIKE", "TS01AA4444")

        # Set statuses AVAILABLE & publish locations
        for rid in (self.rider1, self.rider2, self.car_rider, self.far_rider):
            self.client.patch(f"/rider/status?riderId={rid}&status=AVAILABLE")

        # Nearby (within 2 km of 17.3850, 78.4867)
        self.client.post(
            "/location/rider/updatecuuloc",
            {"riderId": self.rider1, "vehicleType": "BIKE", "latitude": 17.3860, "longitude": 78.4870},
            format="json",
        )
        self.client.post(
            "/location/rider/updatecuuloc",
            {"riderId": self.rider2, "vehicleType": "BIKE", "latitude": 17.3840, "longitude": 78.4860},
            format="json",
        )
        # Wrong vehicle type nearby
        self.client.post(
            "/location/rider/updatecuuloc",
            {"riderId": self.car_rider, "vehicleType": "CAR", "latitude": 17.3855, "longitude": 78.4865},
            format="json",
        )
        # Far away (> 2 km)
        self.client.post(
            "/location/rider/updatecuuloc",
            {"riderId": self.far_rider, "vehicleType": "BIKE", "latitude": 17.5000, "longitude": 78.6000},
            format="json",
        )

    def tearDown(self):
        set_redis_client(None)

    def _create_rider(self, name, phone, email, vehicle_type, vehicle_number) -> int:
        res = self.client.post(
            "/rider/register",
            {
                "name": name,
                "phone": phone,
                "email": email,
                "drivingLicenseNumber": f"DL-{vehicle_number}",
                "vehicle": {
                    "vehicleNumber": vehicle_number,
                    "vehicleType": vehicle_type,
                    "vehicleCapacity": 1,
                    "brand": "Honda",
                    "model": "Model X",
                    "color": "Blue",
                },
            },
            format="json",
        )
        return res.json()["riderId"]

    def _create_booking(self, vehicle_type="BIKE"):
        return self.client.post(
            "/booking/continue-Booking?customerId=1",
            {
                "pickupLatitude": 17.3850,
                "pickupLongitude": 78.4867,
                "pickupAddress": "Abids, Hyderabad",
                "dropLatitude": 17.4239,
                "dropLongitude": 78.4738,
                "dropAddress": "Tank Bund, Hyderabad",
                "distance": 4.5,
                "estimatedTime": 14,
                "vehicleType": vehicle_type,
            },
            format="json",
        )

    def test_full_ride_lifecycle_matching_otp_and_cleanup(self):
        # 1. Create booking -> fare = 4.5 * 15 = 67.5, status = SEARCHING
        create_res = self._create_booking("BIKE")
        self.assertEqual(create_res.status_code, 200)
        body = create_res.json()
        self.assertEqual(body["statuscode"], 200)
        booking_id = body["data"]["bookingId"]
        otp = body["data"]["otp"]
        self.assertEqual(body["data"]["fare"], 67.5)
        self.assertEqual(body["data"]["bookingStatus"], "SEARCHING")
        self.assertTrue(1000 <= otp <= 9999)

        # 2. Only nearby BIKE riders received the request
        r1_reqs = self.client.get(f"/rider/requests?riderId={self.rider1}").json()
        r2_reqs = self.client.get(f"/rider/requests?riderId={self.rider2}").json()
        car_reqs = self.client.get(f"/rider/requests?riderId={self.car_rider}").json()
        far_reqs = self.client.get(f"/rider/requests?riderId={self.far_rider}").json()
        self.assertEqual(len(r1_reqs), 1)
        self.assertEqual(r1_reqs[0]["tripdistance"], 4.5)
        self.assertEqual(r1_reqs[0]["estimateTime"], 14)
        self.assertEqual(len(r2_reqs), 1)
        self.assertEqual(len(car_reqs), 0)
        self.assertEqual(len(far_reqs), 0)

        # 3. Rider 1 accepts -> Rider 2 race loses with 409, Redis cleaned up, Rider 1 is BUSY
        acc1 = self.client.patch(f"/booking/accept?bookingId={booking_id}&riderId={self.rider1}")
        self.assertEqual(acc1.json()["statuscode"], 200)

        acc2 = self.client.patch(f"/booking/accept?bookingId={booking_id}&riderId={self.rider2}")
        self.assertEqual(acc2.json()["statuscode"], 409)

        self.assertEqual(self.client.get(f"/rider/requests?riderId={self.rider1}").json(), [])
        self.assertEqual(self.client.get(f"/rider/requests?riderId={self.rider2}").json(), [])
        self.assertEqual(self.redis.smembers(booking_candidates_key(booking_id)), set())
        self.assertIsNone(self.redis.get(booking_request_json_key(booking_id)))
        self.assertNotIn(f"{self.rider1}_BIKE", self.redis.geo[RIDER_CURRENT_LOCATION_KEY])
        self.assertEqual(self.client.post(f"/rider/getrider?id={self.rider1}").json()["status"], "BUSY")

        # 4. Rider arrived
        arrived = self.client.patch(f"/booking/rider-arrived?bookingId={booking_id}&riderId={self.rider1}")
        self.assertEqual(arrived.json()["statuscode"], 200)

        # 5. Wrong OTP -> 400; correct OTP -> 200
        bad_otp = self.client.patch(f"/booking/verify-otp?bookingId={booking_id}&riderId={self.rider1}&otp=0000")
        self.assertEqual(bad_otp.json()["statuscode"], 400)
        good_otp = self.client.patch(f"/booking/verify-otp?bookingId={booking_id}&riderId={self.rider1}&otp={otp}")
        self.assertEqual(good_otp.json()["statuscode"], 200)

        # 6. Start ride & store active trip location hash
        started = self.client.patch(f"/booking/start?bookingId={booking_id}&riderId={self.rider1}")
        self.assertEqual(started.json()["statuscode"], 200)
        self.redis.hset(trip_rider_location_key(booking_id), {"bookingId": str(booking_id), "latitude": "17.40"})

        # 7. Complete ride -> status COMPLETED, rider AVAILABLE, trip hash deleted
        completed = self.client.patch(f"/booking/complete?bookingId={booking_id}&riderId={self.rider1}")
        self.assertEqual(completed.json()["statuscode"], 200)
        self.assertEqual(self.redis.hgetall(trip_rider_location_key(booking_id)), {})
        self.assertEqual(self.client.post(f"/rider/getrider?id={self.rider1}").json()["status"], "AVAILABLE")

        details = self.client.get(f"/booking/details?bookingId={booking_id}").json()
        self.assertEqual(details["statuscode"], 200)
        self.assertEqual(details["data"]["bookingStatus"], "COMPLETED")
        self.assertIsNotNone(details["data"]["startedAt"])
        self.assertIsNotNone(details["data"]["completedAt"])

        # Cannot cancel after completion -> 409
        cancel_after = self.client.patch(f"/booking/cancel?bookingId={booking_id}")
        self.assertEqual(cancel_after.json()["statuscode"], 409)

    def test_cancel_assigned_booking_releases_rider_and_cleans_redis(self):
        booking_id = self._create_booking("BIKE").json()["data"]["bookingId"]
        self.client.patch(f"/booking/accept?bookingId={booking_id}&riderId={self.rider1}")
        self.redis.hset(trip_rider_location_key(booking_id), {"bookingId": str(booking_id)})

        cancel_res = self.client.patch(f"/booking/cancel?bookingId={booking_id}")
        self.assertEqual(cancel_res.json()["statuscode"], 200)
        self.assertEqual(self.client.post(f"/rider/getrider?id={self.rider1}").json()["status"], "AVAILABLE")
        self.assertEqual(self.redis.hgetall(trip_rider_location_key(booking_id)), {})
        self.assertEqual(self.redis.lrange(rider_request_key(self.rider2), 0, -1), [])
