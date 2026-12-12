// Ride completion summary with fare, distance, duration, and a new-ride action.
export default function CompletedCard({ fare, distance, duration, onNewRide }) {
  return (
    <div className="completed-card">
      <div className="completed-check">✓</div>
      <span className="eyebrow">RIDE COMPLETED</span>
      <h2>Thanks for riding with RideSync</h2>
      <div className="completion-fare">{fare != null ? `₹${fare}` : "₹--"}</div>
      <span className="completion-caption">Total fare</span>
      <div className="completion-stats">
        <div><strong>{distance != null ? `${distance} km` : "--"}</strong><span>Distance</span></div>
        <div><strong>{duration != null ? `${duration} min` : "--"}</strong><span>Duration</span></div>
      </div>
      <button type="button" className="primary-action-button" onClick={onNewRide}>Book another ride</button>
    </div>
  );
}
