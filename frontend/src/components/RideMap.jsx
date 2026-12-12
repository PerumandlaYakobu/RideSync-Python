// Map display: draws pickup, destination, route, and rider markers, then adjusts the view as the ride changes.
import { useEffect, useMemo, useRef } from "react";
import {
  CircleMarker,
  MapContainer,
  Marker,
  Polyline,
  Popup,
  TileLayer,
  useMap
} from "react-leaflet";
import L from "leaflet";
import { getVehicleMarkerHtml } from "../lib/vehicleMarkers.jsx";

function OneTimeTripFit({ riderLocation, targetLocation, phase }) {
  const map = useMap();
  const fittedKey = useRef("");

  useEffect(() => {
    if (!riderLocation || !targetLocation || !phase) return;

    const key = `${phase}:${targetLocation.latitude}:${targetLocation.longitude}`;

    // Do not keep calling fitBounds on every live GPS update.
    // This lets the user freely drag/zoom the map after the initial fit.
    if (fittedKey.current === key) return;
    fittedKey.current = key;

    map.fitBounds(
      [
        [riderLocation.latitude, riderLocation.longitude],
        [targetLocation.latitude, targetLocation.longitude]
      ],
      { padding: [90, 90], maxZoom: 16 }
    );
  }, [map, riderLocation, targetLocation, phase]);

  return null;
}

function PlanningFit({ pickupLocation, dropLocation, riderLocation }) {
  const map = useMap();

  useEffect(() => {
    if (riderLocation || !pickupLocation || !dropLocation) return;
    map.fitBounds(
      [
        [pickupLocation.latitude, pickupLocation.longitude],
        [dropLocation.latitude, dropLocation.longitude]
      ],
      { padding: [80, 80], maxZoom: 15 }
    );
  }, [map, pickupLocation, dropLocation, riderLocation]);

  return null;
}

function CompletionFocus({ status, dropLocation }) {
  const map = useMap();
  const focusedKey = useRef("");

  useEffect(() => {
    if (status !== "COMPLETED" || !dropLocation) return;

    const key = `${dropLocation.latitude}:${dropLocation.longitude}`;
    if (focusedKey.current === key) return;
    focusedKey.current = key;

    // On completion, show the destination instead of jumping back to pickup.
    map.flyTo(
      [dropLocation.latitude, dropLocation.longitude],
      Math.max(map.getZoom(), 16),
      { duration: 0.8 }
    );
  }, [map, status, dropLocation]);

  return null;
}

function RecenterController({ customerLocation, recenterSignal }) {
  const map = useMap();
  const handled = useRef(0);

  useEffect(() => {
    if (!customerLocation || recenterSignal === 0 || handled.current === recenterSignal) return;
    handled.current = recenterSignal;
    map.flyTo([customerLocation.latitude, customerLocation.longitude], 17, { duration: 0.8 });
  }, [customerLocation, recenterSignal, map]);

  return null;
}

export default function RideMap({
  vehicleType,
  riderLocation,
  displayedRiderLocation,
  customerLocation,
  pickupLocation,
  dropLocation,
  routePoints,
  status,
  recenterSignal
}) {
  const approachingPickup = ["RIDER_ASSIGNED", "RIDER_ARRIVED", "OTP_VERIFIED"].includes(status);
  const tripStarted = status === "STARTED";

  const target = tripStarted
    ? dropLocation
    : approachingPickup
      ? pickupLocation
      : null;

  const fitPhase = tripStarted
    ? "ride-to-destination"
    : approachingPickup
      ? "rider-to-pickup"
      : null;

  const markerIcon = useMemo(
    () =>
      L.divIcon({
        className: "vehicle-marker-shell",
        html: getVehicleMarkerHtml(vehicleType),
        iconSize: [58, 58],
        iconAnchor: [29, 29]
      }),
    [vehicleType]
  );

  const initialCenter = pickupLocation
    ? [pickupLocation.latitude, pickupLocation.longitude]
    : customerLocation
      ? [customerLocation.latitude, customerLocation.longitude]
      : [17.385, 78.4867];

  return (
    <div className="ride-map-wrap">
      <MapContainer center={initialCenter} zoom={15} zoomControl={false} className="ride-map">
        <TileLayer
          attribution='&copy; OpenStreetMap contributors'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />

        {routePoints?.length > 1 && (
          <Polyline positions={routePoints} pathOptions={{ weight: 5.5, opacity: 0.95, color: "#111317" }} />
        )}

        {pickupLocation && (
          <CircleMarker
            center={[pickupLocation.latitude, pickupLocation.longitude]}
            radius={10}
            pathOptions={{ color: "#278f61", fillColor: "#ffffff", fillOpacity: 1, weight: 5 }}
          >
            <Popup>Pickup</Popup>
          </CircleMarker>
        )}

        {dropLocation && (
          <CircleMarker
            center={[dropLocation.latitude, dropLocation.longitude]}
            radius={9}
            pathOptions={{ color: "#ef5a54", fillColor: "#ef5a54", fillOpacity: 1, weight: 3 }}
          >
            <Popup>Destination</Popup>
          </CircleMarker>
        )}

        {customerLocation && (
          <CircleMarker
            center={[customerLocation.latitude, customerLocation.longitude]}
            radius={7}
            pathOptions={{ color: "#ffffff", fillColor: "#2979ff", fillOpacity: 1, weight: 4 }}
          >
            <Popup>Your live location</Popup>
          </CircleMarker>
        )}

        {displayedRiderLocation && (
          <Marker
            position={[displayedRiderLocation.latitude, displayedRiderLocation.longitude]}
            icon={markerIcon}
          >
            <Popup>Live rider</Popup>
          </Marker>
        )}

        {riderLocation && target && fitPhase && (
          <OneTimeTripFit
            riderLocation={riderLocation}
            targetLocation={target}
            phase={fitPhase}
          />
        )}

        <PlanningFit
          pickupLocation={pickupLocation}
          dropLocation={dropLocation}
          riderLocation={riderLocation}
        />

        <CompletionFocus status={status} dropLocation={dropLocation} />
        <RecenterController customerLocation={customerLocation} recenterSignal={recenterSignal} />
      </MapContainer>
    </div>
  );
}
