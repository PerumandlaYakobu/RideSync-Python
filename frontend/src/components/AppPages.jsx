// Simple content for the app’s profile, help, payment, and ride-history pages.
function formatDate(value) {
  if (!value) return "--";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? "--" : date.toLocaleString();
}

export function HistoryPage({ history, onOpenRide }) {
  return (
    <section className="content-page">
      <div className="page-heading">
        <span className="eyebrow">ACTIVITY</span>
        <h1>Ride History</h1>
        <p>Trips loaded from real bookings used in this browser.</p>
      </div>

      {history.length === 0 ? (
        <div className="empty-state-card">
          <strong>No rides yet</strong>
          <span>Your real bookings will appear here after you create them.</span>
        </div>
      ) : (
        <div className="history-list">
          {history.map((ride) => (
            <button
              type="button"
              className="history-card"
              key={ride.bookingId}
              onClick={() => onOpenRide?.(ride)}
            >
              <div className="history-card-top">
                <span>Booking #{ride.bookingId}</span>
                <strong className={`status-chip status-chip--${String(ride.bookingStatus || "").toLowerCase()}`}>
                  {ride.bookingStatus || "UNKNOWN"}
                </strong>
              </div>
              <div className="history-route">
                <span><i className="history-dot history-dot--pickup" />{ride.pickupAddress || "Pickup"}</span>
                <span><i className="history-dot history-dot--drop" />{ride.dropAddress || "Destination"}</span>
              </div>
              <div className="history-meta">
                <span>{ride.distance != null ? `${ride.distance} km` : "--"}</span>
                <span>{ride.fare != null ? `₹${ride.fare}` : "--"}</span>
                <span>{formatDate(ride.createdAt)}</span>
              </div>
            </button>
          ))}
        </div>
      )}
    </section>
  );
}

export function PaymentsPage({ history }) {
  const completed = history.filter((item) => item.bookingStatus === "COMPLETED");
  const total = completed.reduce((sum, item) => sum + Number(item.fare || 0), 0);

  return (
    <section className="content-page">
      <div className="page-heading">
        <span className="eyebrow">PAYMENTS</span>
        <h1>Ride Fares</h1>
        <p>Completed-trip fare records from bookings already loaded by this frontend.</p>
      </div>

      <div className="payments-summary">
        <span>Completed ride fares</span>
        <strong>₹{total.toFixed(2)}</strong>
        <small>{completed.length} completed {completed.length === 1 ? "ride" : "rides"}</small>
      </div>

      <div className="simple-list">
        {completed.length === 0 ? (
          <div className="empty-state-card"><strong>No completed rides</strong><span>Completed ride fares will appear here.</span></div>
        ) : completed.map((ride) => (
          <div className="simple-row" key={ride.bookingId}>
            <div><strong>Booking #{ride.bookingId}</strong><span>{ride.dropAddress || "Destination"}</span></div>
            <strong>₹{Number(ride.fare || 0).toFixed(2)}</strong>
          </div>
        ))}
      </div>
    </section>
  );
}

export function HelpPage() {
  return (
    <section className="content-page">
      <div className="page-heading">
        <span className="eyebrow">SUPPORT</span>
        <h1>Help Center</h1>
        <p>Quick help for the RideSync booking flow.</p>
      </div>

      <div className="faq-grid">
        <article><strong>How do I book?</strong><p>Use your current pickup, search a destination, choose BIKE, AUTO or CAR, then tap Book Ride.</p></article>
        <article><strong>Where is my OTP?</strong><p>When the rider reaches pickup, the customer screen displays the booking OTP to share with the rider.</p></article>
        <article><strong>Can I cancel?</strong><p>The Cancel Ride button is available only in backend-supported cancellable states.</p></article>
        <article><strong>Live tracking not moving?</strong><p>Confirm Location Service and its WebSocket are running and the rider app is sending active-trip coordinates.</p></article>
      </div>
    </section>
  );
}

export function ProfilePage({ customerId, riderId, onSave }) {
  return (
    <section className="content-page">
      <div className="page-heading">
        <span className="eyebrow">ACCOUNT</span>
        <h1>Profile Settings</h1>
        <p>Use your existing backend IDs while authentication is not yet part of this frontend.</p>
      </div>
      <ProfileForm customerId={customerId} riderId={riderId} onSave={onSave} />
    </section>
  );
}

function ProfileForm({ customerId, riderId, onSave }) {
  const handleSubmit = (event) => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    onSave?.({
      customerId: Number(form.get("customerId")),
      riderId: Number(form.get("riderId")) || null
    });
  };

  return (
    <form className="profile-form" onSubmit={handleSubmit}>
      <label>
        Customer ID
        <input name="customerId" type="number" min="1" defaultValue={customerId || ""} required />
      </label>
      <label>
        Rider ID
        <input name="riderId" type="number" min="1" defaultValue={riderId || ""} placeholder="Enter rider ID for Rider App" />
      </label>
      <button type="submit">Save IDs</button>
    </form>
  );
}
