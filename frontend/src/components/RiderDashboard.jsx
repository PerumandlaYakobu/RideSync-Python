// Rider workflow: loads requests, updates availability, accepts rides, verifies OTP, and shares live rider location.
import { useCallback, useEffect, useRef, useState } from "react";
import { BOOKING_PATHS, LOCATION_PATHS, RIDER_PATHS, SERVICES } from "../config";
import { VehicleGlyph } from "../lib/vehicleMarkers";

const LOCATION_CHANNEL = "ridesync-rider-location";

function parseRequest(item) {
  if (item && typeof item === "object") return item;
  if (typeof item !== "string") return null;
  try {
    const parsed = JSON.parse(item);
    return parsed && typeof parsed === "object" ? parsed : null;
  } catch {
    return null;
  }
}

function statusCode(result) {
  return Number(result?.statuscode ?? result?.statusCode ?? 0);
}

function riderBookingStorageKey(riderId) {
  return `ridesync.riderActiveBooking.${riderId}`;
}

function riderLastLocationKey(riderId) {
  return `ridesync.riderLastLocation.${riderId}`;
}

function getStoredRiderBookingId(riderId) {
  if (!riderId) return null;
  const value = Number(localStorage.getItem(riderBookingStorageKey(riderId)));
  return Number.isInteger(value) && value > 0 ? value : null;
}

function setStoredRiderBookingId(riderId, bookingId) {
  if (!riderId) return;
  const key = riderBookingStorageKey(riderId);
  if (bookingId) localStorage.setItem(key, String(bookingId));
  else localStorage.removeItem(key);
}

function getStoredRiderLocation(riderId) {
  if (!riderId) return null;
  try {
    const parsed = JSON.parse(localStorage.getItem(riderLastLocationKey(riderId)) || "null");
    const latitude = Number(parsed?.latitude);
    const longitude = Number(parsed?.longitude);
    if (!Number.isFinite(latitude) || !Number.isFinite(longitude)) return null;
    return { latitude, longitude };
  } catch {
    return null;
  }
}

function storeRiderLocation(riderId, location) {
  if (!riderId || !location) return;
  localStorage.setItem(
    riderLastLocationKey(riderId),
    JSON.stringify({
      latitude: Number(location.latitude),
      longitude: Number(location.longitude)
    })
  );
}

function isActiveTripStatus(status) {
  return ["RIDER_ASSIGNED", "RIDER_ARRIVED", "OTP_VERIFIED", "STARTED"].includes(status);
}

function normalizeRoutePoint(point) {
  if (Array.isArray(point) && point.length >= 2) {
    const latitude = Number(point[0]);
    const longitude = Number(point[1]);
    if (Number.isFinite(latitude) && Number.isFinite(longitude)) {
      return { latitude, longitude };
    }
  }

  if (point && typeof point === "object") {
    const latitude = Number(point.latitude ?? point.lat);
    const longitude = Number(point.longitude ?? point.lng ?? point.lon);
    if (Number.isFinite(latitude) && Number.isFinite(longitude)) {
      return { latitude, longitude };
    }
  }

  return null;
}

function sampleRoute(points, maxPoints = 26) {
  const normalized = (Array.isArray(points) ? points : [])
    .map(normalizeRoutePoint)
    .filter(Boolean);

  if (normalized.length <= maxPoints) return normalized;

  const result = [];
  const lastIndex = normalized.length - 1;
  for (let index = 0; index < maxPoints; index += 1) {
    const sourceIndex = Math.round((index / (maxPoints - 1)) * lastIndex);
    result.push(normalized[sourceIndex]);
  }
  return result;
}

export default function RiderDashboard({
  riderId,
  onRiderIdChange,
  currentLocation,
  currentBookingId,
  customerVehicleType,
  customerBookingStatus,
  onBookingSnapshot,
  onRiderLocation
}) {
  const [draftRiderId, setDraftRiderId] = useState(riderId ? String(riderId) : "");
  const [profile, setProfile] = useState(null);
  const [requests, setRequests] = useState([]);
  const [dismissed, setDismissed] = useState(() => new Set());
  const [activeBooking, setActiveBooking] = useState(null);
  const [otp, setOtp] = useState("");
  const [loading, setLoading] = useState(false);
  const [actionLoading, setActionLoading] = useState("");
  const [error, setError] = useState("");
  const [liveLocation, setLiveLocation] = useState(() => getStoredRiderLocation(riderId));
  const [locationMessage, setLocationMessage] = useState("Waiting for rider GPS…");
  const [autoMoveActive, setAutoMoveActive] = useState(false);

  const availableLocationSentAt = useRef(0);
  const tripLocationSentAt = useRef(0);
  const currentLocationRef = useRef(currentLocation);
  const lastRiderLocationRef = useRef(getStoredRiderLocation(riderId));
  const simulationTimerRef = useRef(null);
  const simulationKeyRef = useRef("");
  const locationChannelRef = useRef(null);

  useEffect(() => {
    currentLocationRef.current = currentLocation;
  }, [currentLocation]);

  useEffect(() => {
    setDraftRiderId(riderId ? String(riderId) : "");
    const stored = getStoredRiderLocation(riderId);
    lastRiderLocationRef.current = stored;
    setLiveLocation(stored);
    setLocationMessage(stored ? "Last rider location restored." : "Waiting for rider GPS…");

    // Remove the old V3 manual-location mode so it cannot block automatic GPS.
    if (riderId) localStorage.removeItem(`ridesync.riderTestLocation.${riderId}`);
  }, [riderId]);

  useEffect(() => {
    if (typeof BroadcastChannel === "undefined") return undefined;
    const channel = new BroadcastChannel(LOCATION_CHANNEL);
    locationChannelRef.current = channel;
    return () => {
      channel.close();
      locationChannelRef.current = null;
    };
  }, []);

  useEffect(() => () => {
    if (simulationTimerRef.current) {
      window.clearInterval(simulationTimerRef.current);
      simulationTimerRef.current = null;
    }
  }, []);

  const rememberLocation = useCallback((location) => {
    if (!location) return;
    const normalized = {
      latitude: Number(location.latitude),
      longitude: Number(location.longitude)
    };
    if (!Number.isFinite(normalized.latitude) || !Number.isFinite(normalized.longitude)) return;
    lastRiderLocationRef.current = normalized;
    setLiveLocation(normalized);
    storeRiderLocation(riderId, normalized);
  }, [riderId]);

  const notifyCustomerLocally = useCallback((location, bookingId) => {
    if (!location || !bookingId) return;
    const payload = {
      bookingId: Number(bookingId),
      riderId: Number(riderId),
      latitude: Number(location.latitude),
      longitude: Number(location.longitude),
      source: "rider-app"
    };

    onRiderLocation?.(payload);
    try {
      locationChannelRef.current?.postMessage(payload);
    } catch {
      // Local cross-tab fallback is optional. Backend WebSocket remains primary.
    }
  }, [onRiderLocation, riderId]);

  const fetchRider = useCallback(async () => {
    if (!riderId) return null;
    const response = await fetch(`${SERVICES.rider}${RIDER_PATHS.details}?id=${riderId}`, { method: "POST" });
    if (!response.ok) throw new Error("Unable to load rider profile.");
    const result = await response.json();
    setProfile(result);
    return result;
  }, [riderId]);

  const fetchBooking = useCallback(async (bookingId) => {
    if (!bookingId) return null;
    const response = await fetch(`${SERVICES.booking}${BOOKING_PATHS.details}?bookingId=${bookingId}`);
    const result = await response.json();
    if (!response.ok || statusCode(result) !== 200 || !result.data) {
      throw new Error(result.message || "Unable to load booking.");
    }
    setActiveBooking(result.data);
    onBookingSnapshot?.(result.data);
    return result.data;
  }, [onBookingSnapshot]);

  const fetchRequests = useCallback(async () => {
    if (!riderId) return;
    try {
      const response = await fetch(`${SERVICES.rider}${RIDER_PATHS.requests}?riderId=${riderId}`);
      if (!response.ok) throw new Error("Unable to load ride requests.");
      const result = await response.json();
      const normalized = (Array.isArray(result) ? result : [])
        .map(parseRequest)
        .filter(Boolean)
        .filter((item) => !dismissed.has(Number(item.bookingId)));
      setRequests(normalized);
      setError("");
    } catch (requestError) {
      setError(requestError.message);
    }
  }, [riderId, dismissed]);

  const publishAvailableLocation = useCallback(async (location, vehicleType, quiet = false) => {
    if (!riderId || !location || !vehicleType) return false;

    const normalized = {
      latitude: Number(location.latitude),
      longitude: Number(location.longitude)
    };
    rememberLocation(normalized);

    const response = await fetch(`${SERVICES.location}${LOCATION_PATHS.availableRiderLocation}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        riderId,
        vehicleType,
        latitude: normalized.latitude,
        longitude: normalized.longitude
      })
    });

    if (!response.ok) throw new Error("Location Service rejected the rider location.");
    if (!quiet) {
      setLocationMessage(
        `Rider is online at ${normalized.latitude.toFixed(6)}, ${normalized.longitude.toFixed(6)}.`
      );
    }
    return true;
  }, [riderId, rememberLocation]);

  const publishActiveTripLocation = useCallback(async (location, bookingId, quiet = false) => {
    if (!riderId || !bookingId || !location) return false;

    const normalized = {
      latitude: Number(location.latitude),
      longitude: Number(location.longitude)
    };

    rememberLocation(normalized);
    notifyCustomerLocally(normalized, bookingId);

    try {
      const response = await fetch(`${SERVICES.location}${LOCATION_PATHS.activeTripLocation}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          bookingId: Number(bookingId),
          riderId: Number(riderId),
          latitude: normalized.latitude,
          longitude: normalized.longitude
        })
      });

      if (!response.ok) {
        if (!quiet) setLocationMessage("Customer map updated locally. Location Service trip sync was unavailable.");
        return false;
      }

      if (!quiet) {
        setLocationMessage(
          `Live rider GPS sent: ${normalized.latitude.toFixed(6)}, ${normalized.longitude.toFixed(6)}.`
        );
      }
      return true;
    } catch {
      if (!quiet) setLocationMessage("Customer map updated locally. Location Service trip sync was unavailable.");
      return false;
    }
  }, [riderId, rememberLocation, notifyCustomerLocally]);

  useEffect(() => {
    if (!riderId) {
      setProfile(null);
      setRequests([]);
      setActiveBooking(null);
      return;
    }

    setLoading(true);
    setError("");
    fetchRider()
      .catch((requestError) => setError(requestError.message))
      .finally(() => setLoading(false));
  }, [riderId, fetchRider]);

  useEffect(() => {
    if (!riderId || activeBooking) return undefined;

    const storedBookingId = getStoredRiderBookingId(riderId);
    const candidateBookingId = storedBookingId || currentBookingId;
    if (!candidateBookingId) return undefined;

    let cancelled = false;

    const restoreActiveBooking = async () => {
      try {
        const response = await fetch(`${SERVICES.booking}${BOOKING_PATHS.details}?bookingId=${candidateBookingId}`);
        const result = await response.json();
        if (!response.ok || statusCode(result) !== 200 || !result.data) return;

        const booking = result.data;
        const belongsToRider = Number(booking.riderId) === Number(riderId);
        const riderTripStatus = [
          "RIDER_ASSIGNED",
          "RIDER_ARRIVED",
          "OTP_VERIFIED",
          "STARTED",
          "COMPLETED",
          "CANCELLED"
        ].includes(booking.bookingStatus);

        if (!cancelled && belongsToRider && riderTripStatus) {
          setActiveBooking(booking);
          setStoredRiderBookingId(riderId, booking.bookingId);
          onBookingSnapshot?.(booking);
        } else if (storedBookingId && !belongsToRider) {
          setStoredRiderBookingId(riderId, null);
        }
      } catch {
        // Dashboard remains usable if restoration temporarily fails.
      }
    };

    restoreActiveBooking();
    return () => { cancelled = true; };
  }, [riderId, currentBookingId, activeBooking, onBookingSnapshot]);

  useEffect(() => {
    if (!riderId || activeBooking) return undefined;
    fetchRequests();
    const timer = window.setInterval(fetchRequests, 3000);
    return () => window.clearInterval(timer);
  }, [riderId, activeBooking, fetchRequests]);

  useEffect(() => {
    if (!activeBooking?.bookingId || ["COMPLETED", "CANCELLED"].includes(activeBooking.bookingStatus)) return undefined;
    const timer = window.setInterval(() => {
      fetchBooking(activeBooking.bookingId).catch(() => {});
    }, 2500);
    return () => window.clearInterval(timer);
  }, [activeBooking?.bookingId, activeBooking?.bookingStatus, fetchBooking]);

  // AVAILABLE rider GPS is automatic. No latitude/longitude typing is required.
  useEffect(() => {
    if (!riderId || !profile || profile.status !== "AVAILABLE" || !currentLocation || activeBooking) return;
    const now = Date.now();
    if (now - availableLocationSentAt.current < 3500) return;
    availableLocationSentAt.current = now;

    const vehicleType = profile.vehicle?.vehicleType;
    if (!vehicleType) return;
    publishAvailableLocation(currentLocation, vehicleType, true)
      .then(() => setLocationMessage("Automatic rider GPS is active. Waiting for a matching nearby booking."))
      .catch(() => setLocationMessage("Unable to publish rider GPS to Location Service."));
  }, [riderId, profile, currentLocation, activeBooking, publishAvailableLocation]);

  // Real GPS continues automatically for active states that are not being demo-animated.
  useEffect(() => {
    if (!riderId || !activeBooking?.bookingId || !currentLocation) return;
    if (!isActiveTripStatus(activeBooking.bookingStatus)) return;
    if (["RIDER_ASSIGNED", "STARTED"].includes(activeBooking.bookingStatus)) return;

    const now = Date.now();
    if (now - tripLocationSentAt.current < 1800) return;
    tripLocationSentAt.current = now;
    publishActiveTripLocation(currentLocation, activeBooking.bookingId, true);
  }, [riderId, activeBooking, currentLocation, publishActiveTripLocation]);

  // Local demo movement: no manual coordinate entry. It follows the REAL route returned
  // by Location Service, first to pickup and then to destination after STARTED.
  useEffect(() => {
    const bookingId = activeBooking?.bookingId;
    const status = activeBooking?.bookingStatus;

    if (!bookingId || !["RIDER_ASSIGNED", "STARTED"].includes(status)) {
      if (simulationTimerRef.current) {
        window.clearInterval(simulationTimerRef.current);
        simulationTimerRef.current = null;
      }
      setAutoMoveActive(false);
      return;
    }

    const phaseKey = `${bookingId}:${status}`;
    if (simulationKeyRef.current === phaseKey) return;
    simulationKeyRef.current = phaseKey;

    if (simulationTimerRef.current) {
      window.clearInterval(simulationTimerRef.current);
      simulationTimerRef.current = null;
    }

    const target = status === "STARTED"
      ? {
          latitude: Number(activeBooking.dropLatitude),
          longitude: Number(activeBooking.dropLongitude)
        }
      : {
          latitude: Number(activeBooking.pickupLatitude),
          longitude: Number(activeBooking.pickupLongitude)
        };

    if (!Number.isFinite(target.latitude) || !Number.isFinite(target.longitude)) return;

    const runSimulation = async () => {
      const start = lastRiderLocationRef.current
        || currentLocationRef.current
        || (status === "STARTED"
          ? {
              latitude: Number(activeBooking.pickupLatitude),
              longitude: Number(activeBooking.pickupLongitude)
            }
          : null);

      if (!start || !Number.isFinite(Number(start.latitude)) || !Number.isFinite(Number(start.longitude))) {
        setLocationMessage("Waiting for rider GPS before automatic movement can begin.");
        return;
      }

      try {
        const url = `${SERVICES.location}${LOCATION_PATHS.route}`
          + `?riderLatitude=${Number(start.latitude)}`
          + `&riderLongitude=${Number(start.longitude)}`
          + `&pickupLatitude=${target.latitude}`
          + `&pickupLongitude=${target.longitude}`;

        const response = await fetch(url);
        const result = await response.json();
        const points = sampleRoute(result?.data?.routePoints);

        if (!response.ok || points.length < 2) {
          throw new Error("Route is unavailable for automatic movement.");
        }

        setAutoMoveActive(true);
        setLocationMessage(
          status === "STARTED"
            ? "Automatic live movement to destination is running."
            : "Automatic live movement to pickup is running."
        );

        let index = 0;
        const publishNext = () => {
          const point = points[index];
          if (!point) return;
          publishActiveTripLocation(point, bookingId, true);
          index += 1;

          if (index >= points.length) {
            if (simulationTimerRef.current) {
              window.clearInterval(simulationTimerRef.current);
              simulationTimerRef.current = null;
            }
            setAutoMoveActive(false);
            setLocationMessage(
              status === "STARTED"
                ? "Rider reached the destination. Complete the ride when ready."
                : "Rider reached the pickup. Tap Arrived at pickup when ready."
            );
          }
        };

        publishNext();
        if (points.length > 1) {
          simulationTimerRef.current = window.setInterval(publishNext, 850);
        }
      } catch (routeError) {
        setAutoMoveActive(false);
        setLocationMessage(routeError.message || "Automatic route movement could not start.");
      }
    };

    runSimulation();

    return () => {
      if (simulationTimerRef.current) {
        window.clearInterval(simulationTimerRef.current);
        simulationTimerRef.current = null;
      }
    };
  }, [activeBooking?.bookingId, activeBooking?.bookingStatus, publishActiveTripLocation]);

  const configureRider = (event) => {
    event.preventDefault();
    const value = Number(draftRiderId);
    if (!Number.isInteger(value) || value <= 0) return;
    onRiderIdChange?.(value);
  };

  const updateAvailability = async (nextStatus) => {
    if (!riderId) return;
    setActionLoading("availability");
    setError("");
    try {
      const response = await fetch(
        `${SERVICES.rider}${RIDER_PATHS.status}?riderId=${riderId}&status=${nextStatus}`,
        { method: "PATCH" }
      );
      const result = await response.json();
      const code = statusCode(result);
      if (!response.ok || (code && code >= 400)) {
        throw new Error(result.message || "Unable to update rider status.");
      }

      const updatedProfile = await fetchRider();

      if (nextStatus === "AVAILABLE") {
        const location = currentLocationRef.current || lastRiderLocationRef.current;
        const vehicleType = updatedProfile?.vehicle?.vehicleType || profile?.vehicle?.vehicleType;
        if (location && vehicleType) {
          await publishAvailableLocation(location, vehicleType);
        } else {
          setLocationMessage("Rider is online. Allow browser location so matching can begin.");
        }
      }
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setActionLoading("");
    }
  };

  const acceptBooking = async (request) => {
    setActionLoading(`accept-${request.bookingId}`);
    setError("");
    try {
      const response = await fetch(
        `${SERVICES.booking}${BOOKING_PATHS.accept}?bookingId=${request.bookingId}&riderId=${riderId}`,
        { method: "PATCH" }
      );
      const result = await response.json();
      if (!response.ok || statusCode(result) !== 200) throw new Error(result.message || "Unable to accept ride.");
      setRequests([]);
      setStoredRiderBookingId(riderId, request.bookingId);
      simulationKeyRef.current = "";
      await fetchRider();
      await fetchBooking(request.bookingId);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setActionLoading("");
    }
  };

  const bookingAction = async (action, path, extraQuery = "") => {
    if (!activeBooking?.bookingId) return null;
    setActionLoading(action);
    setError("");
    try {
      const response = await fetch(
        `${SERVICES.booking}${path}?bookingId=${activeBooking.bookingId}&riderId=${riderId}${extraQuery}`,
        { method: "PATCH" }
      );
      const result = await response.json();
      if (!response.ok || statusCode(result) !== 200) throw new Error(result.message || `Unable to ${action}.`);

      simulationKeyRef.current = "";
      const updated = await fetchBooking(activeBooking.bookingId);

      if (action === "complete") {
        const updatedProfile = await fetchRider();
        const location = lastRiderLocationRef.current || currentLocationRef.current;
        const vehicleType = updatedProfile?.vehicle?.vehicleType || profile?.vehicle?.vehicleType;
        if (location && vehicleType) {
          await publishAvailableLocation(location, vehicleType, true);
        }
      }
      return updated;
    } catch (requestError) {
      setError(requestError.message);
      return null;
    } finally {
      setActionLoading("");
    }
  };

  const verifyOtp = async () => {
    if (otp.length !== 4) return;
    const result = await bookingAction("verify OTP", BOOKING_PATHS.verifyOtp, `&otp=${otp}`);
    if (result) setOtp("");
  };

  const clearCompleted = () => {
    setStoredRiderBookingId(riderId, null);
    setActiveBooking(null);
    setOtp("");
    simulationKeyRef.current = "";
    fetchRider().catch(() => {});
    fetchRequests();
  };

  const riderVehicleType = profile?.vehicle?.vehicleType || null;
  const searchingCustomerBooking = currentBookingId && ["CREATED", "SEARCHING"].includes(customerBookingStatus);
  const vehicleMismatch = searchingCustomerBooking
    && customerVehicleType
    && riderVehicleType
    && customerVehicleType !== riderVehicleType;
  const busyWithOtherBooking = activeBooking
    && currentBookingId
    && Number(activeBooking.bookingId) !== Number(currentBookingId)
    && !["COMPLETED", "CANCELLED"].includes(activeBooking.bookingStatus);

  if (!riderId) {
    return (
      <section className="rider-dashboard rider-dashboard--setup">
        <div className="page-heading">
          <span className="eyebrow">RIDER APP</span>
          <h1>Connect your rider profile</h1>
          <p>Enter an existing Rider Service ID. The rider vehicle type comes from the backend profile.</p>
        </div>
        <form className="rider-id-form" onSubmit={configureRider}>
          <input value={draftRiderId} onChange={(event) => setDraftRiderId(event.target.value.replace(/\D/g, ""))} placeholder="Rider ID" />
          <button type="submit">Open dashboard</button>
        </form>
      </section>
    );
  }

  return (
    <section className="rider-dashboard">
      <div className="rider-dashboard-header">
        <div>
          <span className="eyebrow">RIDER APP</span>
          <h1>{profile?.name || `Rider #${riderId}`}</h1>
          <p>{profile?.vehicle ? `${profile.vehicle.brand} ${profile.vehicle.model} • ${profile.vehicle.vehicleNumber} • ${profile.vehicle.vehicleType}` : "Loading vehicle details…"}</p>
          <button type="button" className="change-rider-button" onClick={() => onRiderIdChange?.(null)}>Change rider</button>
        </div>
        <div className="rider-online-control">
          <span className={`availability-dot ${profile?.status === "AVAILABLE" ? "availability-dot--online" : ""}`} />
          <strong>{profile?.status || (loading ? "LOADING" : "UNKNOWN")}</strong>
          <button
            type="button"
            disabled={actionLoading === "availability" || Boolean(activeBooking)}
            onClick={() => updateAvailability(profile?.status === "AVAILABLE" ? "OFFLINE" : "AVAILABLE")}
          >
            {profile?.status === "AVAILABLE" ? "Go offline" : "Go online"}
          </button>
        </div>
      </div>

      {error && <div className="inline-error inline-error--wide">{error}</div>}

      {vehicleMismatch && (
        <div className="rider-match-warning">
          Booking #{currentBookingId} requests <strong>{customerVehicleType}</strong>, but Rider #{riderId} has <strong>{riderVehicleType}</strong>. This rider will correctly not receive that request. Connect a {customerVehicleType} rider to test it.
        </div>
      )}

      {busyWithOtherBooking && (
        <div className="rider-match-warning">
          Rider #{riderId} is already handling Booking #{activeBooking.bookingId}. Complete or cancel that ride before expecting a new request.
        </div>
      )}

      <div className="rider-live-location-panel">
        <div>
          <span className="eyebrow">LIVE RIDER LOCATION</span>
          <h2>{autoMoveActive ? "Moving automatically" : "Automatic GPS active"}</h2>
          <p>{locationMessage}</p>
        </div>
        <div className="rider-live-location-value">
          <strong>{liveLocation ? Number(liveLocation.latitude).toFixed(6) : "--"}</strong>
          <span>{liveLocation ? Number(liveLocation.longitude).toFixed(6) : "Waiting for location"}</span>
        </div>
      </div>

      {!currentLocation && !liveLocation && (
        <div className="rider-location-note">Allow browser location. Rider location is now published automatically and no manual latitude/longitude entry is required.</div>
      )}

      {activeBooking ? (
        <div className="rider-active-trip">
          <div className="rider-trip-status">
            <span>Booking #{activeBooking.bookingId}</span>
            <strong>{activeBooking.bookingStatus}</strong>
          </div>

          <div className="rider-trip-route">
            <div><span>Pickup</span><strong>{activeBooking.pickupAddress}</strong></div>
            <div><span>Drop</span><strong>{activeBooking.dropAddress}</strong></div>
          </div>

          <div className="rider-trip-metrics">
            <span><strong>{activeBooking.distance} km</strong><small>Distance</small></span>
            <span><strong>₹{activeBooking.fare}</strong><small>Fare</small></span>
            <span><strong>{activeBooking.estimatedTime} min</strong><small>Estimate</small></span>
          </div>

          {activeBooking.bookingStatus === "RIDER_ASSIGNED" && (
            <button type="button" className="primary-action-button" disabled={Boolean(actionLoading)} onClick={() => bookingAction("arrived", BOOKING_PATHS.riderArrived)}>
              {actionLoading === "arrived" ? "Updating…" : "Arrived at pickup"}
            </button>
          )}

          {activeBooking.bookingStatus === "RIDER_ARRIVED" && (
            <div className="rider-otp-form">
              <label>Customer OTP</label>
              <div><input value={otp} onChange={(event) => setOtp(event.target.value.replace(/\D/g, "").slice(0, 4))} inputMode="numeric" placeholder="4-digit OTP" />
              <button type="button" onClick={verifyOtp} disabled={otp.length !== 4 || Boolean(actionLoading)}>{actionLoading === "verify OTP" ? "Verifying…" : "Verify"}</button></div>
            </div>
          )}

          {activeBooking.bookingStatus === "OTP_VERIFIED" && (
            <button type="button" className="primary-action-button" disabled={Boolean(actionLoading)} onClick={() => bookingAction("start", BOOKING_PATHS.start)}>
              {actionLoading === "start" ? "Starting…" : "Start ride"}
            </button>
          )}

          {activeBooking.bookingStatus === "STARTED" && (
            <button type="button" className="primary-action-button" disabled={Boolean(actionLoading)} onClick={() => bookingAction("complete", BOOKING_PATHS.complete)}>
              {actionLoading === "complete" ? "Completing…" : "Complete ride"}
            </button>
          )}

          {["COMPLETED", "CANCELLED"].includes(activeBooking.bookingStatus) && (
            <button type="button" className="secondary-action-button" onClick={clearCompleted}>Back to requests</button>
          )}
        </div>
      ) : (
        <div className="rider-request-section">
          <div className="section-heading-row">
            <div><span className="eyebrow">INCOMING REQUESTS</span><h2>Nearby ride requests</h2></div>
            <button type="button" className="refresh-button" onClick={fetchRequests}>Refresh</button>
          </div>

          {requests.length === 0 ? (
            <div className="empty-state-card">
              <strong>No ride requests right now</strong>
              <span>
                {vehicleMismatch
                  ? `This rider is ${riderVehicleType}; the current customer booking is ${customerVehicleType}.`
                  : profile?.status === "AVAILABLE"
                    ? `Waiting for nearby ${riderVehicleType || "matching"} bookings. Rider GPS is publishing automatically.`
                    : "Go online first. Rider GPS will then publish automatically."}
              </span>
            </div>
          ) : (
            <div className="request-grid">
              {requests.map((request) => (
                <article className="request-card" key={request.bookingId}>
                  <div className="request-card-top">
                    <VehicleGlyph type={request.vehicleType || profile?.vehicle?.vehicleType || "BIKE"} />
                    <div><strong>Booking #{request.bookingId}</strong><span>{request.vehicleType || "Ride"}</span></div>
                    <strong>₹{request.fare ?? "--"}</strong>
                  </div>
                  <div className="request-address"><span>Pickup</span><strong>{request.pickupAddress || "Pickup location"}</strong></div>
                  <div className="request-meta"><span>{request.tripdistance ?? "--"} km</span><span>{request.estimateTime ?? "--"} min</span></div>
                  <div className="request-actions">
                    <button type="button" className="secondary-action-button" onClick={() => setDismissed((current) => new Set([...current, Number(request.bookingId)]))}>Dismiss</button>
                    <button type="button" className="primary-action-button" disabled={Boolean(actionLoading)} onClick={() => acceptBooking(request)}>{actionLoading === `accept-${request.bookingId}` ? "Accepting…" : "Accept ride"}</button>
                  </div>
                </article>
              ))}
            </div>
          )}
        </div>
      )}
    </section>
  );
}
