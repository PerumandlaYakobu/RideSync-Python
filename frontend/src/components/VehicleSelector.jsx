// Vehicle choice cards and a client-side fare estimate based on route distance.
import { VehicleGlyph } from "../lib/vehicleMarkers.jsx";
import { VEHICLE_RATES } from "../config";

const options = [
  { type: "BIKE", title: "Bike", capacity: "Quick solo ride" },
  { type: "AUTO", title: "Auto", capacity: "Everyday city ride" },
  { type: "CAR", title: "Car", capacity: "Comfort ride" }
];

function estimateFare(type, distance) {
  if (!Number.isFinite(Number(distance))) return null;
  return Number(distance) * VEHICLE_RATES[type];
}

export default function VehicleSelector({ value, onChange, distance, locked = false }) {
  return (
    <div className="vehicle-selector" aria-label="Choose vehicle type">
      {options.map((option) => {
        const estimate = estimateFare(option.type, Number(distance));
        const selected = value === option.type;

        return (
          <button
            key={option.type}
            className={`vehicle-option ${selected ? "vehicle-option--selected" : ""}`}
            onClick={() => !locked && onChange?.(option.type)}
            type="button"
            disabled={locked}
            aria-pressed={selected}
          >
            <VehicleGlyph type={option.type} />
            <span className="vehicle-option-copy">
              <strong>{option.title}</strong>
              <small>{option.capacity}</small>
              {selected && <span className="vehicle-selected-badge">Selected</span>}
            </span>
            <strong>{estimate == null ? "₹--" : `₹${estimate.toFixed(0)}`}</strong>
          </button>
        );
      })}
    </div>
  );
}
