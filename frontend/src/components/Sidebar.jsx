// Desktop navigation panel with the current customer and rider IDs.
const items = [
  ["new-ride", "⌂", "New Ride"],
  ["history", "◷", "Ride History"],
  ["payments", "▣", "Payments"],
  ["rider", "↗", "Rider App"],
  ["help", "?", "Help Center"],
  ["profile", "○", "Profile"]
];

export default function Sidebar({ activePage, onNavigate, customerId, riderId }) {
  return (
    <aside className="app-sidebar" aria-label="RideSync navigation">
      <div className="brand-lockup">
        <span className="brand-mark">R</span>
        <span>RideSync</span>
      </div>

      <nav className="sidebar-nav">
        {items.map(([page, icon, label]) => (
          <button
            key={page}
            type="button"
            className={`sidebar-item ${activePage === page ? "sidebar-item--active" : ""}`}
            onClick={() => onNavigate?.(page)}
          >
            <span>{icon}</span> {label}
          </button>
        ))}
      </nav>

      <div className="sidebar-profile">
        <div className="avatar avatar--small">C</div>
        <div>
          <strong>Customer #{customerId || "--"}</strong>
          <span>{riderId ? `Rider #${riderId} configured` : "RideSync member"}</span>
        </div>
      </div>
    </aside>
  );
}
