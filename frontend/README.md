# RideSync Frontend

RideSync is a responsive ride-booking application inspired by modern ride-hailing platforms.  
This frontend is built with React and Vite and communicates with the RideSync Django REST and Channels backend for booking management, rider matching, location services, and real-time ride tracking.

## Features

- Search pickup and destination locations
- Display locations using an interactive map
- Bike, Auto, and Car ride options
- Fare and estimated travel time display
- Create ride bookings
- Nearby rider matching
- Rider booking request dashboard
- Rider acceptance flow
- Rider arrival status
- OTP verification
- Start and complete ride lifecycle
- Live rider location tracking
- Real-time updates using WebSocket and STOMP
- Browser geolocation support
- Route visualization using Leaflet
- Responsive design for desktop and mobile devices

## Tech Stack

### Frontend

- React.js
- Vite
- JavaScript
- HTML5
- CSS3

### Maps and Location

- React Leaflet
- Leaflet
- OpenStreetMap
- LocationIQ API
- Browser Geolocation API

### Real-Time Communication

- WebSocket
- STOMP.js

### Backend Integration

The frontend communicates with the following RideSync Django API groups:

- Booking Service
- Rider Service
- Customer Service
- Location Service

## Project Structure

```text
frontend/
│
├── src/
│   ├── components/
│   │   ├── AppPages.jsx
│   │   ├── BottomNav.jsx
│   │   ├── CompletedCard.jsx
│   │   ├── CustomerOtpCard.jsx
│   │   ├── DestinationSearch.jsx
│   │   ├── RideBottomSheet.jsx
│   │   ├── RideMap.jsx
│   │   ├── RiderDashboard.jsx
│   │   ├── Sidebar.jsx
│   │   ├── TopRideStatus.jsx
│   │   └── VehicleSelector.jsx
│   │
│   ├── lib/
│   │   ├── rideStorage.js
│   │   └── vehicleMarkers.jsx
│   │
│   ├── App.jsx
│   ├── App.css
│   ├── config.js
│   ├── index.css
│   └── main.jsx
│
├── index.html
├── package.json
├── package-lock.json
├── vite.config.js
└── README.md
