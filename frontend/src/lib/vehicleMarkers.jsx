// Reusable vehicle icons for map markers and ride cards so each vehicle type looks consistent.
const shells = {
  BIKE: `
    <svg viewBox="0 0 64 64" aria-hidden="true">
      <circle cx="18" cy="44" r="9" fill="none" stroke="#111317" stroke-width="4"/>
      <circle cx="47" cy="44" r="9" fill="none" stroke="#111317" stroke-width="4"/>
      <path d="M18 44l9-17h11l9 17M27 27l-5-8h9M32 31h12l6-9h6" fill="none" stroke="#111317" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>
      <path d="M31 31l-6 13h22" fill="none" stroke="#f5c518" stroke-width="5" stroke-linecap="round"/>
    </svg>`,
  AUTO: `
    <svg viewBox="0 0 64 64" aria-hidden="true">
      <path d="M13 38h37l5 10H11z" fill="#111317"/>
      <path d="M20 18h23l9 20H15z" fill="#f5c518" stroke="#111317" stroke-width="3" stroke-linejoin="round"/>
      <path d="M24 22h14l6 12H19z" fill="#eaf2f6" stroke="#111317" stroke-width="2"/>
      <circle cx="19" cy="49" r="7" fill="#fff" stroke="#111317" stroke-width="4"/>
      <circle cx="47" cy="49" r="7" fill="#fff" stroke="#111317" stroke-width="4"/>
      <path d="M14 38h42" stroke="#111317" stroke-width="4"/>
    </svg>`,
  CAR: `
    <svg viewBox="0 0 64 64" aria-hidden="true">
      <path d="M10 37l6-14h31l8 14v12H9V39c0-1 .4-1.6 1-2z" fill="#111317"/>
      <path d="M21 26h21l5 10H16z" fill="#eaf2f6"/>
      <path d="M12 39h42" stroke="#f5c518" stroke-width="4"/>
      <circle cx="19" cy="49" r="7" fill="#fff" stroke="#111317" stroke-width="4"/>
      <circle cx="47" cy="49" r="7" fill="#fff" stroke="#111317" stroke-width="4"/>
    </svg>`
};

export function getVehicleMarkerHtml(vehicleType = "BIKE") {
  const type = shells[vehicleType] ? vehicleType : "BIKE";
  return `<div class="premium-vehicle-marker premium-vehicle-marker--${type.toLowerCase()}">${shells[type]}</div>`;
}

export function VehicleGlyph({ type = "BIKE", className = "" }) {
  const safe = shells[type] ? type : "BIKE";
  return (
    <span
      className={`vehicle-glyph ${className}`}
      dangerouslySetInnerHTML={{ __html: shells[safe] }}
      aria-label={safe.toLowerCase()}
      role="img"
    />
  );
}
