"Checks location APIs, coordinate handling, and live WebSocket updates."

import json
from unittest.mock import MagicMock, patch

from asgiref.sync import sync_to_async
from channels.testing import WebsocketCommunicator
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from core.redis_client import RIDER_CURRENT_LOCATION_KEY, set_redis_client, trip_rider_location_key
from core.test_utils import InMemoryRedis
from ridesync.asgi import application

IN_MEMORY_CHANNELS = {
    "default": {"BACKEND": "channels.layers.InMemoryChannelLayer"}
}


class LocationApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.redis = InMemoryRedis()
        set_redis_client(self.redis)

    def tearDown(self):
        set_redis_client(None)

    def test_find_destination_short_key_returns_404(self):
        res = self.client.get("/location/findDestinationLocation?skey=ab")
        self.assertEqual(res.json()["statuscode"], 404)

    @patch("locations.services.httpx.get")
    def test_find_destination_india_and_non_india(self, mock_get):
        mock_resp = MagicMock()
        mock_resp.json.return_value = [
            {
                "display_name": "Charminar, Hyderabad, India",
                "lat": "17.3616",
                "lon": "78.4747",
                "address": {
                    "country": "India",
                    "city": "Hyderabad",
                    "suburb": "Old City",
                    "state": "Telangana",
                    "postcode": "500002",
                },
            }
        ]
        mock_get.return_value = mock_resp

        res = self.client.get("/location/findDestinationLocation?skey=Charminar")
        body = res.json()
        self.assertEqual(body["statuscode"], 202)
        self.assertEqual(body["data"][0]["longtitude"], 78.4747)
        self.assertEqual(body["data"][0]["subrub"], "Old City")

        mock_resp.json.return_value = [
            {
                "display_name": "Eiffel Tower, Paris, France",
                "lat": "48.8584",
                "lon": "2.2945",
                "address": {"country": "France"},
            }
        ]
        outside_res = self.client.get("/location/findDestinationLocation?skey=Eiffel")
        self.assertEqual(outside_res.json()["statuscode"], 417)

    @patch("locations.services.httpx.get")
    def test_trip_route_and_reverse_geocode(self, mock_get):
        route_resp = MagicMock()
        route_resp.json.return_value = {
            "routes": [
                {
                    "distance": 4321.0,
                    "duration": 750.0,
                    "geometry": {"coordinates": [[78.48, 17.38], [78.49, 17.39]]},
                }
            ]
        }
        mock_get.return_value = route_resp

        res = self.client.get(
            "/location/trip/route?riderLatitude=17.38&riderLongitude=78.48&pickupLatitude=17.39&pickupLongitude=78.49"
        )
        body = res.json()
        self.assertEqual(body["statuscode"], 200)
        self.assertEqual(body["data"]["distance"], 4.32)
        self.assertEqual(body["data"]["estimatedTime"], 12.5)
        self.assertEqual(body["data"]["routePoints"], [[17.38, 78.48], [17.39, 78.49]])

        rev_resp = MagicMock()
        rev_resp.json.return_value = {"display_name": "Banjara Hills, Hyderabad, India"}
        mock_get.return_value = rev_resp

        rev = self.client.get("/location/reverse-geocode?latitude=17.41&longitude=78.44")
        self.assertEqual(rev.json()["statuscode"], 200)
        self.assertEqual(rev.json()["data"], "Banjara Hills, Hyderabad, India")

    def test_update_rider_location_geo(self):
        res = self.client.post(
            "/location/rider/updatecuuloc",
            {"riderId": 5, "vehicleType": "auto", "latitude": 17.385, "longitude": 78.4867},
            format="json",
        )
        self.assertEqual(res.status_code, 200)
        self.assertIn("5_AUTO", self.redis.geo[RIDER_CURRENT_LOCATION_KEY])

    @override_settings(CHANNEL_LAYERS=IN_MEMORY_CHANNELS)
    async def test_stomp_websocket_live_location_broadcast(self):
        communicator = WebsocketCommunicator(
            application,
            "/ws-location",
            headers=[(b"origin", b"http://localhost:5173")],
            subprotocols=["v12.stomp"],
        )
        connected, subprotocol = await communicator.connect()
        self.assertTrue(connected)
        self.assertEqual(subprotocol, "v12.stomp")

        # 1. STOMP CONNECT
        await communicator.send_to(
            text_data="CONNECT\naccept-version:1.2,1.1,1.0\nheart-beat:10000,10000\n\n\x00"
        )
        connect_reply = await communicator.receive_from()
        self.assertTrue(connect_reply.startswith("CONNECTED\n"))
        self.assertIn("version:1.2", connect_reply)

        # 2. STOMP SUBSCRIBE (request receipt so subscription is registered before HTTP POST)
        await communicator.send_to(
            text_data="SUBSCRIBE\nid:sub-0\ndestination:/topic/booking/302/rider-location\nreceipt:sub-rcpt\n\n\x00"
        )
        sub_receipt = await communicator.receive_from()
        self.assertIn("RECEIPT", sub_receipt)
        self.assertIn("receipt-id:sub-rcpt", sub_receipt)

        # 3. Publish live location via HTTP POST /location/trip/rider-location
        client = APIClient()
        res = await sync_to_async(client.post)(
            "/location/trip/rider-location",
            {"bookingId": 302, "riderId": 7, "latitude": 17.391, "longitude": 78.482},
            format="json",
        )
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["statuscode"], 200)
        self.assertEqual(
            self.redis.hgetall(trip_rider_location_key(302)),
            {
                "bookingId": "302",
                "riderId": "7",
                "latitude": "17.391",
                "longitude": "78.482",
            },
        )

        # 4. Verify STOMP MESSAGE frame delivered to subscriber
        stomp_msg = await communicator.receive_from()
        self.assertTrue(stomp_msg.startswith("MESSAGE\n"))
        self.assertIn("destination:/topic/booking/302/rider-location", stomp_msg)
        self.assertIn("subscription:sub-0", stomp_msg)
        payload_str = stomp_msg.split("\n\n", 1)[1].rstrip("\x00")
        payload = json.loads(payload_str)
        self.assertEqual(payload["bookingId"], 302)
        self.assertEqual(payload["riderId"], 7)
        self.assertEqual(payload["latitude"], 17.391)
        self.assertEqual(payload["longitude"], 78.482)

        # 5. Clean DISCONNECT with receipt
        await communicator.send_to(text_data="DISCONNECT\nreceipt:rcpt-1\n\n\x00")
        receipt = await communicator.receive_from()
        self.assertIn("RECEIPT", receipt)
        self.assertIn("receipt-id:rcpt-1", receipt)
        await communicator.disconnect()
