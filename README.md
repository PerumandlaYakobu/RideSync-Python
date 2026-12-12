# RideSync (Python / Django Edition)

RideSync is a full-stack ride-booking platform powered by a **React + Vite** frontend and a **Python Django (DRF + Django Channels)** backend. It preserves all original RideSync capabilities including customer ride booking, nearby rider matching via Redis GEO, live rider tracking over WebSocket/STOMP, OTP verification, and complete ride lifecycle management.

SQLite (`db.sqlite3`) is used as the primary database so **no PostgreSQL installation is required**, while **Redis** handles GEO-based rider search, booking request queues, active trip locations, and the Django Channels layer.

---

## Tech Stack

- **Frontend**: React 19, Vite, Leaflet, React Leaflet, `@stomp/stompjs`
- **Backend**: Python 3.10+, Django 5, Django REST Framework, Django Channels, Daphne (ASGI), `httpx`
- **Database**: SQLite (`db.sqlite3` — built into Python/Django)
- **Cache / GEO / PubSub**: Redis (`redis-py`, `channels-redis`)
- **External APIs**: LocationIQ (Autocomplete, Directions, Reverse Geocoding)

---

## Project Structure

```text
RideSync-Python/
├── backend/                  # Modular Django ASGI project (runs on port 8000)
│   ├── ridesync/             # Project settings, URLs, ASGI/WSGI entrypoints
│   ├── core/                 # Response envelopes, exception handling, Redis client
│   ├── customers/            # Customer registration, lookup, deletion (/customer/*)
│   ├── riders/               # Rider & vehicle profiles, availability, request queue (/rider/*)
│   ├── bookings/             # Booking lifecycle, 2km GEO matching, OTP, cancel (/booking/*)
│   ├── locations/            # LocationIQ integrations, GEO/Hash updates, STOMP /ws-location
│   ├── manage.py
│   ├── requirements.txt
│   └── .env.example
├── frontend/                 # Existing React + Vite frontend (connected to localhost:8000)
│   ├── src/
│   └── package.json
├── .gitignore
└── README.md
```

---

## How a ride moves through the project

1. The customer chooses a destination and vehicle in the React app. `App.jsx` coordinates the screen state, while `config.js` supplies the API URLs and paths.
2. The frontend sends the booking request to Django. The booking view validates it, then the booking service creates the database record and searches Redis for nearby available riders of the selected vehicle type.
3. Matching rider requests are put in Redis queues. The rider dashboard checks its queue; when a rider accepts, the booking service assigns that rider and updates the booking status.
4. The rider marks arrival and enters the customer’s OTP. Django checks the OTP before allowing the trip to start, then the rider dashboard shares GPS updates with the location API.
5. The location service stores the latest trip position in Redis and broadcasts it through Django Channels/STOMP. The customer map subscribes to that booking’s topic and displays the moving rider.
6. On completion or cancellation, the booking service updates the database and clears temporary Redis request/location data. The frontend saves a completed ride snapshot in browser storage for the history screen.

### Where to follow each step

- Frontend screens and request coordination: `frontend/src/App.jsx` and `frontend/src/components/`.
- Shared browser persistence and API paths: `frontend/src/lib/rideStorage.js` and `frontend/src/config.js`.
- Request validation and endpoint routing: each backend app’s `views.py`, `serializers.py`, and `urls.py`.
- Business rules and Redis operations: the backend app’s `services.py` files, with booking lifecycle logic in `backend/bookings/services.py`.
- HTTP and real-time server entry points: `backend/ridesync/urls.py` and `backend/ridesync/asgi.py`.

---

## Windows Installation & Setup Guide

### Prerequisites

Install on Windows:
- **Python 3.10+** (with `pip` and `venv`)
- **Node.js 18+** (includes `npm`)
- **Redis** via one of:
  - **Docker Desktop** (easiest): `docker run -d --name ridesync-redis -p 6379:6379 redis:7-alpine`
  - **Memurai** (native Windows Redis-compatible service) or **Redis inside WSL2** (`sudo service redis-server start`)

> No PostgreSQL installation is required. Django automatically creates and manages `backend/db.sqlite3`.

---

### 1. Start Redis

Using Docker in PowerShell:

```powershell
docker run -d --name ridesync-redis -p 6379:6379 redis:7-alpine
```

If the container already exists:

```powershell
docker start ridesync-redis
```

---

### 2. Backend Setup (Django + SQLite)

Open PowerShell in `RideSync-Python\backend`:

```powershell
cd RideSync-Python\backend

# Create and activate virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# Install Python dependencies
pip install -r requirements.txt

# Configure environment variables
Copy-Item .env.example .env
```

Edit `backend\.env` and add your LocationIQ API keys:

```env
LOCATIONIQ_AUTOCOMPLETE_KEY=your_key_here
LOCATIONIQ_FARE_KEY=your_key_here
LOCATIONIQ_ROUTE_KEY=your_key_here
LOCATIONIQ_REVERSE_KEY=your_key_here
```

Generate/apply database migrations (creates `backend\db.sqlite3`):

```powershell
python manage.py migrate
```

Start the ASGI backend server on **port 8000** (supports both REST and STOMP WebSockets):

```powershell
daphne -b 127.0.0.1 -p 8000 ridesync.asgi:application
```

*(Alternatively, `python manage.py runserver 8000` also starts Daphne because `daphne` is configured in `INSTALLED_APPS`.)*

---

### 3. Frontend Setup (React + Vite)

Open a second PowerShell window in `RideSync-Python\frontend`:

```powershell
cd RideSync-Python\frontend
npm install
npm run dev
```

Open your browser at:

```text
http://localhost:5173
```

`frontend/src/config.js` is pre-configured to communicate with `http://localhost:8000` (and `ws://localhost:8000/ws-location`). You can override these via `VITE_BOOKING_SERVICE_URL`, `VITE_RIDER_SERVICE_URL`, and `VITE_LOCATION_SERVICE_URL` if needed.

---

## Quick Verification: Seed a Customer & Rider (PowerShell)

Before testing a full ride in the browser, register a sample customer and rider:

```powershell
# 1. Register Customer (ID = 1)
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/customer/customerregister" `
  -ContentType "application/json" `
  -Body '{"name":"Test Customer","phone":9876543210,"email":"customer@example.com"}'

# 2. Register Rider with BIKE (riderId = 1)
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/rider/register" `
  -ContentType "application/json" `
  -Body '{"name":"Test Rider","phone":9123456789,"email":"rider@example.com","drivingLicenseNumber":"DL0120251234","vehicle":{"vehicleNumber":"TS09AB1234","vehicleType":"BIKE","vehicleCapacity":1,"brand":"Honda","model":"Activa 6G","color":"Black"}}'
```

Then in the React app:
1. Open the **Rider** tab, enter Rider ID `1`, and click **Go online**.
2. Open the **New Ride** tab, set pickup via **Use current location**, search a destination in India, select **BIKE**, and tap **Book BIKE**.
3. Switch to **Rider**, accept the incoming request, tap **Arrived at pickup**, verify the 4-digit OTP shown on the customer screen, start the ride, and complete it.

---

## Running Tests & Production Build

### Backend Tests

```powershell
cd RideSync-Python\backend
.\.venv\Scripts\python.exe manage.py test customers riders locations bookings -v 2
```

### Frontend Production Build

```powershell
cd RideSync-Python\frontend
npm run build
```

---

## API & WebSocket Reference

- **Customers**: `POST /customer/customerregister`, `GET /customer/getcustomer?id=`, `DELETE /customer/deletecustomer?id=`
- **Riders**: `POST /rider/register`, `POST /rider/getrider?id=`, `DELETE /rider/deleterider?id=`, `GET /rider/requests?riderId=`, `PATCH /rider/status?riderId=&status=`
- **Bookings**: `POST /booking/continue-Booking?customerId=`, `PATCH /booking/accept`, `PATCH /booking/rider-arrived`, `PATCH /booking/verify-otp`, `PATCH /booking/start`, `PATCH /booking/complete`, `PATCH /booking/cancel`, `GET /booking/details?bookingId=`
- **Locations**: `GET /location/findDestinationLocation?skey=`, `GET /location/fare-estimate`, `POST /location/rider/updatecuuloc`, `POST /location/trip/rider-location`, `GET /location/trip/route`, `GET /location/reverse-geocode`
- **WebSocket (STOMP)**: `ws://localhost:8000/ws-location` -> subscribe to `/topic/booking/<bookingId>/rider-location`

### Redis Keyspace

- `RIDERCURRENTLOCATION` (GEO) — available rider coordinates keyed as `<riderId>_<VEHICLE_TYPE>`
- `RIDER_REQUEST:<riderId>` (List) — pending booking request JSON payloads for each rider
- `BOOKING_CANDIDATES:<bookingId>` (Set) — rider IDs notified for a booking
- `BOOKING_REQUEST_JSON:<bookingId>` (String) — canonical JSON payload for atomic `LREM` cleanup
- `TRIP_RIDER_LOCATION:<bookingId>` (Hash) — latest active trip rider coordinates
