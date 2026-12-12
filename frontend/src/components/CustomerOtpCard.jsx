// Displays the OTP the customer gives the assigned rider before the ride can start.
export default function CustomerOtpCard({ otp }) {
  return (
    <div className="otp-display-card">
      <div>
        <span className="eyebrow">RIDER ARRIVED</span>
        <h3>Share this OTP with your rider</h3>
        <p>The rider enters this code before starting the trip.</p>
      </div>
      <strong className="otp-display-value">{otp || "••••"}</strong>
    </div>
  );
}
