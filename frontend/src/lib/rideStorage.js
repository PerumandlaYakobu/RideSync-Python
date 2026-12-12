// Small browser-storage helpers that keep customer/rider IDs, the active booking, and ride history across refreshes.
const ACTIVE_BOOKING_KEY = "ridesync.activeBookingId";
const CUSTOMER_ID_KEY = "ridesync.customerId";
const RIDER_ID_KEY = "ridesync.riderId";
const HISTORY_KEY = "ridesync.rideHistory";

export function readStoredNumber(key, fallback = null) {
  const value = Number(localStorage.getItem(key));
  return Number.isInteger(value) && value > 0 ? value : fallback;
}

export function getActiveBookingId() {
  return readStoredNumber(ACTIVE_BOOKING_KEY);
}

export function setActiveBookingId(bookingId) {
  if (bookingId) localStorage.setItem(ACTIVE_BOOKING_KEY, String(bookingId));
  else localStorage.removeItem(ACTIVE_BOOKING_KEY);
}

export function getCustomerId() {
  return readStoredNumber(CUSTOMER_ID_KEY, 1);
}

export function setCustomerId(customerId) {
  localStorage.setItem(CUSTOMER_ID_KEY, String(customerId));
}

export function getRiderId() {
  return readStoredNumber(RIDER_ID_KEY);
}

export function setRiderId(riderId) {
  if (riderId) localStorage.setItem(RIDER_ID_KEY, String(riderId));
  else localStorage.removeItem(RIDER_ID_KEY);
}

export function getRideHistory() {
  try {
    const value = JSON.parse(localStorage.getItem(HISTORY_KEY) || "[]");
    return Array.isArray(value) ? value : [];
  } catch {
    return [];
  }
}

export function saveRideSnapshot(booking) {
  if (!booking?.bookingId) return;

  const history = getRideHistory();
  const nextItem = {
    ...booking,
    savedAt: new Date().toISOString()
  };

  const next = [
    nextItem,
    ...history.filter((item) => Number(item.bookingId) !== Number(booking.bookingId))
  ].slice(0, 30);

  localStorage.setItem(HISTORY_KEY, JSON.stringify(next));
}
