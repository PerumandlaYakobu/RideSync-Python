// Customer ride panel: shows destination search, vehicle choices, booking progress, OTP, and completion details.
import { VehicleGlyph } from "../lib/vehicleMarkers.jsx";
import CompletedCard from "./CompletedCard";
import CustomerOtpCard from "./CustomerOtpCard";
import DestinationSearch from "./DestinationSearch";
import VehicleSelector from "./VehicleSelector";

export default function RideBottomSheet({
  status,
  rider,
  vehicleType,
  pickupAddress,
  dropAddress,
  distance,
  eta,
  fare,
  bookingOtp,
  customerLocation,
  bookingPickup,
  bookingId,
  estimateLoading,
  bookingError,
  onDestinationSelect,
  onBookRide,
  bookRideLoading,
  onUseCurrentLocation,
  onVehicleChange,
  onCancelRide,
  cancelLoading,
  onNewRide
}) {
  if (status === "COMPLETED") {
    return (
      <section className="ride-sheet ride-sheet--compact">
        <div className="sheet-handle" />
        <CompletedCard
          fare={fare}
          distance={distance}
          duration={eta != null ? Math.ceil(eta) : null}
          onNewRide={onNewRide}
        />
      </section>
    );
  }

  if (status === "CANCELLED") {
    return (
      <section className="ride-sheet ride-sheet--compact">
        <div className="sheet-handle" />
        <div className="verified-state-card cancelled-state-card">
          <span className="verified-state-icon">×</span>
          <div><strong>Ride cancelled</strong><span>This booking has been cancelled.</span></div>
        </div>
        <button type="button" className="primary-action-button" onClick={onNewRide}>Book another ride</button>
      </section>
    );
  }

  return (
    <section className="ride-sheet">
      <div className="sheet-handle" />

      {!bookingPickup && (
        <div className="pickup-start-card">
          <span className="eyebrow">PICKUP LOCATION</span>
          <h2>Start from where you are</h2>
          <p>{customerLocation ? "Your device location is ready." : "Detecting your current location…"}</p>
          <button type="button" onClick={onUseCurrentLocation} disabled={!customerLocation}>
            Use current location
          </button>
        </div>
      )}

      {bookingPickup && !bookingId && (
        <div className="prebooking-card">
          <div>
            <span className="eyebrow">PLAN YOUR RIDE</span>
            <h2>Where are you going?</h2>
          </div>

          <div className="selected-pickup-row">
            <span>Pickup</span>
            <strong>{pickupAddress || "Current pickup location"}</strong>
          </div>

          <DestinationSearch
            disabled={!bookingPickup}
            selectedAddress={dropAddress}
            onSelect={onDestinationSelect}
          />

          {estimateLoading && <div className="estimate-message">Calculating route and ETA…</div>}

          {dropAddress && distance != null && eta != null && (
            <div className="prebooking-estimate">
              <span><strong>{Number(distance).toFixed(2)} km</strong><small>Trip distance</small></span>
              <span><strong>{Math.ceil(eta)} min</strong><small>Estimated time</small></span>
            </div>
          )}

          <VehicleSelector
            value={vehicleType}
            onChange={onVehicleChange}
            distance={distance}
          />

          <div className="selected-ride-line">
            Selected ride: <strong>{vehicleType}</strong>
          </div>

          {bookingError && <div className="inline-error inline-error--wide">{bookingError}</div>}

          <button
            type="button"
            className="book-ride-button"
            onClick={onBookRide}
            disabled={bookRideLoading || !dropAddress || distance == null || eta == null || estimateLoading}
          >
            {bookRideLoading ? "Booking ride..." : `Book ${vehicleType}`}
          </button>
        </div>
      )}

      {bookingPickup && bookingId && (
        <>
          {status === "SEARCHING" || status === "CREATED" ? (
            <div className="searching-panel">
              <div className="search-radar"><span /><span /><span /></div>
              <span className="eyebrow">SEARCHING</span>
              <h2>Finding the best rider for you</h2>
              <p>Booking #{bookingId} is checking nearby available {vehicleType.toLowerCase()} riders.</p>
              <VehicleSelector value={vehicleType} distance={distance} locked />
            </div>
          ) : (
            <>
              <div className="rider-primary-row">
                <div className="avatar">{rider.initials}</div>
                <div className="rider-copy">
                  <div className="rider-title-line">
                    <h3>{rider.name}</h3>
                    {rider.name !== "Finding rider" && <span className="verified-pill">✓ Assigned</span>}
                  </div>
                  <span>{rider.rating} ★</span>
                </div>
                <div className="contact-actions">
                  <a className={!rider.phone ? "contact-disabled" : ""} href={rider.phone ? `tel:${rider.phone}` : undefined} aria-label="Call rider">☎</a>
                  <a className={!rider.phone ? "contact-disabled" : ""} href={rider.phone ? `sms:${rider.phone}` : undefined} aria-label="Message rider">✉</a>
                </div>
              </div>

              <div className="vehicle-detail-row">
                <div>
                  <strong>{rider.vehicleModel}</strong>
                  <span>{rider.vehicleNumber || rider.vehicleColor}</span>
                </div>
                <VehicleGlyph type={vehicleType} className="sheet-vehicle-glyph" />
                <span className="vehicle-type-chip">{vehicleType}</span>
              </div>

              {status === "RIDER_ARRIVED" && <CustomerOtpCard otp={bookingOtp} />}

              {status === "OTP_VERIFIED" && (
                <div className="verified-state-card">
                  <span className="verified-state-icon">✓</span>
                  <div><strong>OTP verified</strong><span>Waiting for the rider to start the trip.</span></div>
                </div>
              )}

              <div className="route-summary">
                <div className="route-rail"><span className="route-dot route-dot--pickup" /><i /><span className="route-dot route-dot--drop" /></div>
                <div className="route-addresses">
                  <div><span>Pickup</span><strong>{pickupAddress || "Current pickup location"}</strong></div>
                  <div><span>Drop</span><strong>{dropAddress || "Destination"}</strong></div>
                </div>
              </div>

              <div className="trip-metrics">
                <div><strong>{eta != null ? `${Math.ceil(eta)} min` : "--"}</strong><span>ETA</span></div>
                <div><strong>{distance != null ? `${Number(distance).toFixed(2)} km` : "--"}</strong><span>Distance</span></div>
                <div><strong>{fare != null ? `₹${fare}` : "--"}</strong><span>Fare</span></div>
              </div>

              {status === "STARTED" && (
                <div className="ride-progress-note"><span>↗</span><div><strong>Ride in progress</strong><small>Live route is tracking toward your destination.</small></div></div>
              )}
            </>
          )}

          {["SEARCHING", "RIDER_ASSIGNED", "RIDER_ARRIVED", "OTP_VERIFIED"].includes(status) && (
            <button
              type="button"
              className="cancel-ride-button"
              onClick={onCancelRide}
              disabled={cancelLoading}
            >
              {cancelLoading ? "Cancelling ride..." : "Cancel ride"}
            </button>
          )}
        </>
      )}
    </section>
  );
}
