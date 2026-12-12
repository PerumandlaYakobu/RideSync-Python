// Mobile navigation bar; sends the selected page back to the app coordinator.
const items = [
  ["new-ride", "⌂", "Home"],
  ["history", "◫", "Activity"],
  ["rider", "↗", "Rider"],
  ["profile", "○", "Profile"]
];

export default function BottomNav({ activePage, onNavigate }) {
  return (
    <nav className="mobile-bottom-nav" aria-label="Mobile navigation">
      {items.map(([page, icon, label]) => (
        <button
          key={page}
          type="button"
          className={`mobile-nav-item ${activePage === page ? "mobile-nav-item--active" : ""}`}
          onClick={() => onNavigate?.(page)}
        >
          <span>{icon}</span><small>{label}</small>
        </button>
      ))}
    </nav>
  );
}
