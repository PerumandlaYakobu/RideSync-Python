// Search box that waits briefly after typing, requests matching destinations, and returns the chosen place to its parent.
import { useEffect, useState } from "react";
import { LOCATION_PATHS, SERVICES } from "../config";

export default function DestinationSearch({ disabled, selectedAddress, onSelect }) {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    const text = query.trim();
    if (text.length < 3 || selectedAddress === text) {
      setResults([]);
      setError("");
      return undefined;
    }

    const timer = window.setTimeout(async () => {
      setLoading(true);
      setError("");

      try {
        const response = await fetch(
          `${SERVICES.location}${LOCATION_PATHS.destinationSearch}?skey=${encodeURIComponent(text)}`
        );
        const result = await response.json();

        if (!response.ok || !Array.isArray(result.data)) {
          throw new Error(result.message || "Unable to search destinations.");
        }

        setResults(result.data);
      } catch (requestError) {
        setResults([]);
        setError(requestError.message || "Destination search is unavailable.");
      } finally {
        setLoading(false);
      }
    }, 450);

    return () => window.clearTimeout(timer);
  }, [query, selectedAddress]);

  const selectDestination = (item) => {
    const longitude = Number(item.longtitude ?? item.longitude);
    const latitude = Number(item.latitude);
    const displayName = item.displayName || item.display_name || "Selected destination";

    if (!Number.isFinite(latitude) || !Number.isFinite(longitude)) return;

    setQuery(displayName);
    setResults([]);
    onSelect?.({ latitude, longitude, address: displayName });
  };

  return (
    <div className="destination-search">
      <label htmlFor="ridesync-destination">Destination</label>
      <div className="destination-input-wrap">
        <span aria-hidden="true">⌖</span>
        <input
          id="ridesync-destination"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          placeholder="Search area, landmark or address"
          disabled={disabled}
          autoComplete="off"
        />
        {loading && <small>Searching…</small>}
      </div>

      {error && <div className="inline-error">{error}</div>}

      {results.length > 0 && (
        <div className="destination-results" role="listbox">
          {results.map((item, index) => (
            <button
              type="button"
              key={`${item.latitude}-${item.longtitude ?? item.longitude}-${index}`}
              onClick={() => selectDestination(item)}
            >
              <span className="destination-pin">●</span>
              <span>
                <strong>{item.displayName || item.display_name}</strong>
                <small>
                  {[item.subrub, item.city, item.state].filter(Boolean).join(", ")}
                </small>
              </span>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
