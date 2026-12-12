// Central place for backend service URLs, API paths, and vehicle fare rates used by the UI.
export const SERVICES = {
  location: import.meta.env.VITE_LOCATION_SERVICE_URL || "http://localhost:8000",
  booking: import.meta.env.VITE_BOOKING_SERVICE_URL || "http://localhost:8000",
  rider: import.meta.env.VITE_RIDER_SERVICE_URL || "http://localhost:8000"
};

export const BOOKING_PATHS = {
  create: "/booking/continue-Booking",
  details: "/booking/details",
  cancel: "/booking/cancel",
  accept: "/booking/accept",
  riderArrived: "/booking/rider-arrived",
  verifyOtp: "/booking/verify-otp",
  start: "/booking/start",
  complete: "/booking/complete"
};

export const LOCATION_PATHS = {
  destinationSearch: "/location/findDestinationLocation",
  reverseGeocode: "/location/reverse-geocode",
  route: "/location/trip/route",
  availableRiderLocation: "/location/rider/updatecuuloc",
  activeTripLocation: "/location/trip/rider-location",
  socket: "/ws-location"
};

export const RIDER_PATHS = {
  details: "/rider/getrider",
  requests: "/rider/requests",
  status: "/rider/status"
};

export const VEHICLE_RATES = {
  BIKE: 15,
  AUTO: 25,
  CAR: 35
};
