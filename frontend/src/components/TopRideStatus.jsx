// Compact status banner showing the current ride phase and connection details.
import { VehicleGlyph } from "../lib/vehicleMarkers.jsx";

const labels = {
  CREATED: "Preparing your ride",
  SEARCHING: "Finding your rider",
  RIDER_ASSIGNED: "Rider is on the way",
  RIDER_ACCEPTED: "Rider accepted your ride",
  RIDER_REJECTED: "Searching for another rider",
  RIDER_ARRIVED: "Your rider has arrived",
  OTP_VERIFIED: "OTP verified",
  STARTED: "Ride in progress",
  COMPLETED: "Ride completed",
  CANCELLED: "Ride cancelled"
};

export default function TopRideStatus({ status, eta, distance, vehicleType, connected }) {
  if (!status) return null;

  return (
    <div className="top-ride-status glass-card">
      <div className="status-vehicle-wrap">
        <VehicleGlyph type={vehicleType} className="status-vehicle" />
      </div>
      <div className="top-status-copy">
        <strong>{labels[status] ?? "RideSync trip"}</strong>
        <span>
          {status === "RIDER_ASSIGNED" && eta != null
            ? `${distance ?? "--"} km away • ${Math.ceil(eta)} min`
            : status === "STARTED" && eta != null
              ? `${Math.ceil(eta)} min to destination`
              : status === "SEARCHING"
                ? "Scanning nearby available riders"
                : status === "RIDER_ARRIVED"
                  ? "Meet your rider at the pickup point"
                  : "Live booking status"}
        </span>
      </div>
      <div className={`live-pill ${connected ? "live-pill--on" : ""}`}>
        <span /> {connected ? "Live" : "Offline"}
      </div>
    </div>
  );
}
