// Main customer app coordinator: loads saved IDs, calls backend APIs, and connects booking, map, and rider screens.
import { useCallback, useEffect, useRef, useState } from "react";
import { Client } from "@stomp/stompjs";
import Sidebar from "./components/Sidebar";
import BottomNav from "./components/BottomNav";
import TopRideStatus from "./components/TopRideStatus";
import RideBottomSheet from "./components/RideBottomSheet";
import RideMap from "./components/RideMap";
import RiderDashboard from "./components/RiderDashboard";
import { HelpPage, HistoryPage, PaymentsPage, ProfilePage } from "./components/AppPages";
import { BOOKING_PATHS, LOCATION_PATHS, RIDER_PATHS, SERVICES } from "./config";
import {
  getActiveBookingId,
  getCustomerId,
  getRideHistory,
  getRiderId,
  saveRideSnapshot,
  setActiveBookingId,
  setCustomerId as persistCustomerId,
  setRiderId as persistRiderId
} from "./lib/rideStorage";
import "./App.css";

const EMPTY_RIDER = {
  name: "Finding rider",
  initials: "R",
  rating: "0.0",
  phone: null,
  status: "",
  vehicleModel: "Vehicle details pending",
  vehicleNumber: "",
  vehicleColor: "",
  vehicleCapacity: null,
  vehicleType: ""
};

function getStatusCode(result) {
  return Number(result?.statuscode ?? result?.statusCode ?? 0);
}

function bookingVehicleStorageKey(bookingId) {
  return `ridesync.bookingVehicle.${bookingId}`;
}

function getStoredBookingVehicle(bookingId) {
  if (!bookingId) return null;
  const value = localStorage.getItem(bookingVehicleStorageKey(bookingId));
  return ["BIKE", "AUTO", "CAR"].includes(value) ? value : null;
}

function setStoredBookingVehicle(bookingId, vehicleType) {
  if (!bookingId) return;
  if (["BIKE", "AUTO", "CAR"].includes(vehicleType)) {
    localStorage.setItem(bookingVehicleStorageKey(bookingId), vehicleType);
  } else {
    localStorage.removeItem(bookingVehicleStorageKey(bookingId));
  }
}

function getTripDurationMinutes(booking) {
  if (!booking?.startedAt || !booking?.completedAt) return booking?.estimatedTime ?? null;
  const start = new Date(booking.startedAt).getTime();
  const end = new Date(booking.completedAt).getTime();
  if (!Number.isFinite(start) || !Number.isFinite(end) || end <= start) return booking.estimatedTime ?? null;
  return Math.max(1, Math.round((end - start) / 60000));
}

export default function App() {
  const [activePage, setActivePage] = useState("new-ride");
  const [customerId, setCustomerId] = useState(getCustomerId);
  const [riderAppId, setRiderAppId] = useState(getRiderId);
  const [history, setHistory] = useState(getRideHistory);

  const [bookingId, setBookingId] = useState(getActiveBookingId);
  const [bookingStatus, setBookingStatus] = useState(null);
  const [bookingOtp, setBookingOtp] = useState(null);
  const [bookingData, setBookingData] = useState(null);
  const [assignedRiderId, setAssignedRiderId] = useState(null);
  const [bookingFare, setBookingFare] = useState(null);
  const [bookingDistance, setBookingDistance] = useState(null);
  const [bookingEstimatedTime, setBookingEstimatedTime] = useState(null);
  const [bookingLoading, setBookingLoading] = useState(false);
  const [bookingError, setBookingError] = useState("");

  const [vehicleType, setVehicleType] = useState("BIKE");
  const [customerLocation, setCustomerLocation] = useState(null);
  const [customerLocationError, setCustomerLocationError] = useState("");
  const [bookingPickup, setBookingPickup] = useState(null);
  const [bookingPickupAddress, setBookingPickupAddress] = useState("");
  const [dropLocation, setDropLocation] = useState(null);
  const [dropAddress, setDropAddress] = useState("");
  const [planningRoute, setPlanningRoute] = useState(null);
  const [estimateLoading, setEstimateLoading] = useState(false);

  const [connected, setConnected] = useState(false);
  const [riderLocation, setRiderLocation] = useState(null);
  const [displayedRiderLocation, setDisplayedRiderLocation] = useState(null);
  const [riderRouteData, setRiderRouteData] = useState(null);
  const [rider, setRider] = useState(EMPTY_RIDER);
  const [riderError, setRiderError] = useState("");

  const [recenterSignal, setRecenterSignal] = useState(0);
  const [cancelLoading, setCancelLoading] = useState(false);
  const [bookRideLoading, setBookRideLoading] = useState(false);

  const displayedLocationRef = useRef(null);
  const animationFrameRef = useRef(null);

  const applyBooking = useCallback((booking) => {
    if (!booking) return;

    setBookingData(booking);
    setBookingStatus(booking.bookingStatus || null);
    setBookingOtp(booking.otp ?? null);

    const bookingVehicle = booking.vehicleType || getStoredBookingVehicle(booking.bookingId);
    if (["BIKE", "AUTO", "CAR"].includes(bookingVehicle)) {
      setVehicleType(bookingVehicle);
    }
    setAssignedRiderId(booking.riderId > 0 ? booking.riderId : null);
    setBookingFare(booking.fare ?? null);
    setBookingDistance(booking.distance ?? null);
    setBookingEstimatedTime(booking.estimatedTime ?? null);

    if (Number.isFinite(Number(booking.pickupLatitude)) && Number.isFinite(Number(booking.pickupLongitude))) {
      setBookingPickup({
        latitude: Number(booking.pickupLatitude),
        longitude: Number(booking.pickupLongitude)
      });
    }
    setBookingPickupAddress(booking.pickupAddress || "");

    if (Number.isFinite(Number(booking.dropLatitude)) && Number.isFinite(Number(booking.dropLongitude))) {
      setDropLocation({
        latitude: Number(booking.dropLatitude),
        longitude: Number(booking.dropLongitude)
      });
    }
    setDropAddress(booking.dropAddress || "");

    saveRideSnapshot(booking);
    setHistory(getRideHistory());
  }, []);

  const loadBookingDetails = useCallback(async (id = bookingId, silent = false) => {
    if (!id) return null;
    if (!silent) setBookingLoading(true);

    try {
      const response = await fetch(`${SERVICES.booking}${BOOKING_PATHS.details}?bookingId=${id}`);
      const result = await response.json();

      if (!response.ok || getStatusCode(result) !== 200 || !result.data) {
        throw new Error(result.message || "Unable to load booking details.");
      }

      setBookingError("");
      applyBooking(result.data);
      return result.data;
    } catch (error) {
      if (!silent) setBookingError(error.message || "Unable to connect to Booking Service.");
      return null;
    } finally {
      if (!silent) setBookingLoading(false);
    }
  }, [bookingId, applyBooking]);

  useEffect(() => {
    if (!bookingId) return undefined;

    setActiveBookingId(bookingId);
    loadBookingDetails(bookingId);

    if (["COMPLETED", "CANCELLED"].includes(bookingStatus)) return undefined;

    const timer = window.setInterval(() => {
      loadBookingDetails(bookingId, true);
    }, 2500);

    return () => window.clearInterval(timer);
  }, [bookingId, bookingStatus, loadBookingDetails]);

  useEffect(() => {
    if (!assignedRiderId) {
      setRider(EMPTY_RIDER);
      setRiderError("");
      return;
    }

    let cancelled = false;

    const loadRiderDetails = async () => {
      try {
        const response = await fetch(
          `${SERVICES.rider}${RIDER_PATHS.details}?id=${assignedRiderId}`,
          { method: "POST" }
        );

        if (!response.ok) throw new Error("Unable to load rider details.");
        const result = await response.json();
        if (cancelled) return;

        const vehicle = result.vehicle;
        const name = result.name || "Assigned Rider";
        setRider({
          name,
          initials: name.split(" ").map((part) => part[0]).join("").slice(0, 2).toUpperCase() || "R",
          rating: Number(result.averageRating || 0).toFixed(1),
          phone: result.phone,
          status: result.status,
          vehicleModel: vehicle ? `${vehicle.brand} ${vehicle.model}` : "Vehicle",
          vehicleNumber: vehicle?.vehicleNumber || "",
          vehicleColor: vehicle?.color || "",
          vehicleCapacity: vehicle?.vehicleCapacity,
          vehicleType: vehicle?.vehicleType || ""
        });
        setRiderError("");

        if (vehicle?.vehicleType && ["BIKE", "AUTO", "CAR"].includes(vehicle.vehicleType)) {
          setVehicleType(vehicle.vehicleType);
        }
      } catch (error) {
        if (!cancelled) {
          setRiderError(error.message || "Unable to load rider details.");
          setRider(EMPTY_RIDER);
        }
      }
    };

    loadRiderDetails();
    return () => { cancelled = true; };
  }, [assignedRiderId]);

  useEffect(() => {
    if (!bookingId || typeof BroadcastChannel === "undefined") return undefined;

    const channel = new BroadcastChannel("ridesync-rider-location");
    channel.onmessage = (event) => {
      const payload = event?.data;
      if (Number(payload?.bookingId) !== Number(bookingId)) return;

      const latitude = Number(payload?.latitude);
      const longitude = Number(payload?.longitude);
      if (Number.isFinite(latitude) && Number.isFinite(longitude)) {
        setRiderLocation({ ...payload, latitude, longitude });
      }
    };

    return () => channel.close();
  }, [bookingId]);

  useEffect(() => {
    if (!bookingId) {
      setConnected(false);
      return undefined;
    }

    const client = new Client({
      brokerURL: `${SERVICES.location.replace(/^http/, "ws")}${LOCATION_PATHS.socket}`,
      reconnectDelay: 5000,
      onConnect: () => {
        setConnected(true);
        client.subscribe(`/topic/booking/${bookingId}/rider-location`, (message) => {
          try {
            const payload = JSON.parse(message.body);
            const raw = payload?.data && typeof payload.data === "object" ? payload.data : payload;
            const latitude = Number(raw?.latitude);
            const longitude = Number(raw?.longitude);

            if (Number.isFinite(latitude) && Number.isFinite(longitude)) {
              setRiderLocation({ ...raw, latitude, longitude });
            }
          } catch {
            // Ignore malformed location messages without breaking the trip screen.
          }
        });
      },
      onDisconnect: () => setConnected(false),
      onWebSocketError: () => setConnected(false)
    });

    client.activate();
    return () => client.deactivate();
  }, [bookingId]);

  useEffect(() => {
    if (!navigator.geolocation) {
      setCustomerLocationError("Geolocation is not supported by this browser.");
      return undefined;
    }

    const watchId = navigator.geolocation.watchPosition(
      (position) => {
        setCustomerLocation({
          latitude: position.coords.latitude,
          longitude: position.coords.longitude,
          accuracy: position.coords.accuracy
        });
        setCustomerLocationError("");
      },
      (error) => {
        const message = error.code === 1
          ? "Location permission denied."
          : error.code === 2
            ? "Current location unavailable."
            : "Location request timed out.";
        setCustomerLocationError(message);
      },
      { enableHighAccuracy: true, timeout: 10000, maximumAge: 5000 }
    );

    return () => navigator.geolocation.clearWatch(watchId);
  }, []);

  useEffect(() => {
    if (!riderLocation) return;

    if (!displayedLocationRef.current) {
      displayedLocationRef.current = riderLocation;
      setDisplayedRiderLocation(riderLocation);
      return;
    }

    const start = displayedLocationRef.current;
    const started = performance.now();
    const duration = 1800;

    if (animationFrameRef.current) cancelAnimationFrame(animationFrameRef.current);

    const animate = (now) => {
      const progress = Math.min((now - started) / duration, 1);
      const eased = 1 - Math.pow(1 - progress, 3);
      const animated = {
        ...riderLocation,
        latitude: start.latitude + (riderLocation.latitude - start.latitude) * eased,
        longitude: start.longitude + (riderLocation.longitude - start.longitude) * eased
      };

      displayedLocationRef.current = animated;
      setDisplayedRiderLocation(animated);

      if (progress < 1) animationFrameRef.current = requestAnimationFrame(animate);
      else {
        displayedLocationRef.current = riderLocation;
        setDisplayedRiderLocation(riderLocation);
      }
    };

    animationFrameRef.current = requestAnimationFrame(animate);
    return () => animationFrameRef.current && cancelAnimationFrame(animationFrameRef.current);
  }, [riderLocation]);

  useEffect(() => {
    if (!riderLocation || !bookingPickup || !bookingId) return;

    const target = ["STARTED", "COMPLETED"].includes(bookingStatus) && dropLocation
      ? dropLocation
      : bookingPickup;

    let cancelled = false;

    const getRoute = async () => {
      try {
        const url = `${SERVICES.location}${LOCATION_PATHS.route}`
          + `?riderLatitude=${riderLocation.latitude}`
          + `&riderLongitude=${riderLocation.longitude}`
          + `&pickupLatitude=${target.latitude}`
          + `&pickupLongitude=${target.longitude}`;
        const response = await fetch(url);
        const result = await response.json();
        if (!cancelled && result.data) setRiderRouteData(result.data);
      } catch {
        // Booking details still provide trip distance/time when route service is temporarily unavailable.
      }
    };

    getRoute();
    return () => { cancelled = true; };
  }, [riderLocation, bookingPickup, bookingStatus, dropLocation, bookingId]);

  const useCurrentLocationAsPickup = async () => {
    if (!customerLocation) return;

    const selected = {
      latitude: customerLocation.latitude,
      longitude: customerLocation.longitude
    };

    setBookingPickup(selected);
    setPlanningRoute(null);
    setDropLocation(null);
    setDropAddress("");
    setBookingError("");
    setBookingPickupAddress("Finding pickup address…");

    try {
      const response = await fetch(
        `${SERVICES.location}${LOCATION_PATHS.reverseGeocode}?latitude=${selected.latitude}&longitude=${selected.longitude}`
      );
      const result = await response.json();
      setBookingPickupAddress(result.data || "Current pickup location");
    } catch {
      setBookingPickupAddress("Current pickup location");
    }
  };

  const selectDestination = async (destination) => {
    if (!bookingPickup) return;

    setDropLocation({ latitude: destination.latitude, longitude: destination.longitude });
    setDropAddress(destination.address);
    setPlanningRoute(null);
    setEstimateLoading(true);
    setBookingError("");

    try {
      const url = `${SERVICES.location}${LOCATION_PATHS.route}`
        + `?riderLatitude=${bookingPickup.latitude}`
        + `&riderLongitude=${bookingPickup.longitude}`
        + `&pickupLatitude=${destination.latitude}`
        + `&pickupLongitude=${destination.longitude}`;
      const response = await fetch(url);
      const result = await response.json();
      if (!response.ok || !result.data) throw new Error(result.message || "Unable to calculate route.");
      setPlanningRoute(result.data);
    } catch (error) {
      setBookingError(error.message || "Unable to calculate route and ETA.");
    } finally {
      setEstimateLoading(false);
    }
  };

  const bookRide = async () => {
    if (!bookingPickup || !dropLocation || !planningRoute) {
      setBookingError("Select a pickup and destination before booking.");
      return;
    }

    setBookRideLoading(true);
    setBookingError("");

    try {
      const requestBody = {
        pickupLatitude: bookingPickup.latitude,
        pickupLongitude: bookingPickup.longitude,
        pickupAddress: bookingPickupAddress || "Current pickup location",
        dropLatitude: dropLocation.latitude,
        dropLongitude: dropLocation.longitude,
        dropAddress,
        distance: Number(planningRoute.distance),
        estimatedTime: Math.ceil(Number(planningRoute.estimatedTime)),
        vehicleType
      };

      const response = await fetch(
        `${SERVICES.booking}${BOOKING_PATHS.create}?customerId=${customerId}`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(requestBody)
        }
      );

      let result;
      try {
        result = await response.json();
      } catch {
        throw new Error(`Booking Service returned HTTP ${response.status}.`);
      }

      if (!response.ok || getStatusCode(result) !== 200 || !result.data?.bookingId) {
        throw new Error(result.message || "Unable to create booking.");
      }

      const booking = result.data;
      setStoredBookingVehicle(booking.bookingId, vehicleType);
      setBookingId(booking.bookingId);
      setActiveBookingId(booking.bookingId);
      setBookingStatus(booking.bookingStatus || "SEARCHING");
      setBookingOtp(booking.otp ?? null);
      setBookingFare(booking.fare ?? null);
      setBookingDistance(Number(planningRoute.distance));
      setBookingEstimatedTime(Math.ceil(Number(planningRoute.estimatedTime)));
      setPlanningRoute(null);
      await loadBookingDetails(booking.bookingId, true);
    } catch (error) {
      setBookingError(
        error instanceof TypeError
          ? `Cannot reach Booking Service at ${SERVICES.booking}. Make sure it is running.`
          : error.message || "Unable to create booking."
      );
    } finally {
      setBookRideLoading(false);
    }
  };

  const cancelRide = async () => {
    if (!bookingId) return;
    if (!window.confirm("Are you sure you want to cancel this ride?")) return;

    setCancelLoading(true);
    setBookingError("");

    try {
      const response = await fetch(
        `${SERVICES.booking}${BOOKING_PATHS.cancel}?bookingId=${bookingId}`,
        { method: "PATCH" }
      );
      const result = await response.json();
      if (!response.ok || getStatusCode(result) !== 200) throw new Error(result.message || "Unable to cancel ride.");
      setBookingStatus("CANCELLED");
      await loadBookingDetails(bookingId, true);
    } catch (error) {
      setBookingError(error.message || "Unable to cancel ride.");
    } finally {
      setCancelLoading(false);
    }
  };

  const startFreshRide = () => {
    if (bookingId) setStoredBookingVehicle(bookingId, null);
    setActiveBookingId(null);
    setBookingId(null);
    setBookingStatus(null);
    setBookingOtp(null);
    setBookingData(null);
    setAssignedRiderId(null);
    setBookingFare(null);
    setBookingDistance(null);
    setBookingEstimatedTime(null);
    setBookingPickup(null);
    setBookingPickupAddress("");
    setDropLocation(null);
    setDropAddress("");
    setPlanningRoute(null);
    setRiderRouteData(null);
    setRiderLocation(null);
    setDisplayedRiderLocation(null);
    displayedLocationRef.current = null;
    setRider(EMPTY_RIDER);
    setBookingError("");
    setVehicleType("BIKE");
    setActivePage("new-ride");
  };

  const openHistoryRide = (ride) => {
    if (!ride?.bookingId) return;
    setBookingId(Number(ride.bookingId));
    setActiveBookingId(Number(ride.bookingId));
    applyBooking(ride);
    setActivePage("new-ride");
  };

  const saveProfileIds = ({ customerId: nextCustomerId, riderId: nextRiderId }) => {
    if (Number.isInteger(nextCustomerId) && nextCustomerId > 0) {
      setCustomerId(nextCustomerId);
      persistCustomerId(nextCustomerId);
    }
    setRiderAppId(nextRiderId || null);
    persistRiderId(nextRiderId || null);
  };

  const updateRiderAppId = (nextRiderId) => {
    setRiderAppId(nextRiderId);
    persistRiderId(nextRiderId);
  };

  const plannedDistance = planningRoute?.distance ?? null;
  const plannedEta = planningRoute?.estimatedTime ?? null;
  const customerDistance = bookingId ? bookingDistance : plannedDistance;
  const customerEta = bookingId
    ? (bookingStatus === "STARTED" ? riderRouteData?.estimatedTime ?? bookingEstimatedTime : bookingEstimatedTime)
    : plannedEta;
  const topDistance = riderRouteData?.distance ?? bookingDistance;
  const topEta = riderRouteData?.estimatedTime ?? bookingEstimatedTime;
  const completedDuration = getTripDurationMinutes(bookingData);

  let pageContent = null;

  if (activePage === "new-ride") {
    pageContent = (
      <>
        <RideMap
          vehicleType={vehicleType}
          riderLocation={riderLocation}
          displayedRiderLocation={displayedRiderLocation}
          customerLocation={customerLocation}
          pickupLocation={bookingPickup}
          dropLocation={dropLocation}
          routePoints={bookingId ? riderRouteData?.routePoints : planningRoute?.routePoints}
          status={bookingStatus}
          recenterSignal={recenterSignal}
        />

        {bookingId && (
          <TopRideStatus
            status={bookingStatus}
            eta={topEta}
            distance={topDistance}
            vehicleType={vehicleType}
            connected={connected}
          />
        )}

        {(bookingError || riderError) && bookingId && (
          <div className="service-error-banner">{bookingError || riderError}</div>
        )}

        <button
          className="map-recenter-button"
          type="button"
          onClick={() => customerLocation && setRecenterSignal((value) => value + 1)}
          aria-label="Recenter on my location"
          title={customerLocationError || "Recenter on my location"}
        >
          ◎
        </button>

        <RideBottomSheet
          status={bookingStatus}
          rider={rider}
          vehicleType={vehicleType}
          pickupAddress={bookingPickupAddress}
          dropAddress={dropAddress}
          distance={customerDistance}
          eta={bookingStatus === "COMPLETED" ? completedDuration : customerEta}
          fare={bookingFare}
          bookingOtp={bookingOtp}
          customerLocation={customerLocation}
          bookingPickup={bookingPickup}
          bookingId={bookingId}
          estimateLoading={estimateLoading}
          bookingError={!bookingId ? bookingError : ""}
          onDestinationSelect={selectDestination}
          onBookRide={bookRide}
          bookRideLoading={bookRideLoading || bookingLoading}
          onUseCurrentLocation={useCurrentLocationAsPickup}
          onVehicleChange={setVehicleType}
          onCancelRide={cancelRide}
          cancelLoading={cancelLoading}
          onNewRide={startFreshRide}
        />
      </>
    );
  } else if (activePage === "history") {
    pageContent = <HistoryPage history={history} onOpenRide={openHistoryRide} />;
  } else if (activePage === "payments") {
    pageContent = <PaymentsPage history={history} />;
  } else if (activePage === "help") {
    pageContent = <HelpPage />;
  } else if (activePage === "profile") {
    pageContent = <ProfilePage customerId={customerId} riderId={riderAppId} onSave={saveProfileIds} />;
  } else if (activePage === "rider") {
    pageContent = (
      <RiderDashboard
        riderId={riderAppId}
        onRiderIdChange={updateRiderAppId}
        currentLocation={customerLocation}
        currentBookingId={bookingId}
        customerVehicleType={vehicleType}
        customerBookingStatus={bookingStatus}
        onRiderLocation={setRiderLocation}
        onBookingSnapshot={(booking) => {
          saveRideSnapshot(booking);
          setHistory(getRideHistory());
        }}
      />
    );
  }

  return (
    <main className={`premium-app-shell ${activePage === "new-ride" ? "" : "premium-app-shell--content"}`}>
      <Sidebar
        activePage={activePage}
        onNavigate={setActivePage}
        customerId={customerId}
        riderId={riderAppId}
      />

      <section className={activePage === "new-ride" ? "tracking-stage" : "content-stage"}>
        {pageContent}
        <BottomNav activePage={activePage} onNavigate={setActivePage} />
      </section>
    </main>
  );
}
