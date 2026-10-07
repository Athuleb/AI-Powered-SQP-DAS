const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

const pad = (value) => String(value).padStart(2, '0');

function parseDate(value) {
  if (!value) return null;
  // Date-only strings ("2026-10-07") are parsed as local dates, not UTC.
  const date = /^\d{4}-\d{2}-\d{2}$/.test(value) ? new Date(`${value}T00:00:00`) : new Date(value);
  return Number.isNaN(date.getTime()) ? null : date;
}

/** "2026-10-07" -> "07 Oct 2026" */
export function formatDate(value) {
  const date = parseDate(value);
  if (!date) return '—';
  return `${pad(date.getDate())} ${MONTHS[date.getMonth()]} ${date.getFullYear()}`;
}

/** "2026-10-07T09:15:00" -> "07 Oct 2026, 09:15" */
export function formatDateTime(value) {
  const date = parseDate(value);
  if (!date) return '—';
  return `${formatDate(value)}, ${pad(date.getHours())}:${pad(date.getMinutes())}`;
}

export function getGreeting(date = new Date()) {
  const hour = date.getHours();
  if (hour < 12) return 'Good Morning';
  if (hour < 17) return 'Good Afternoon';
  return 'Good Evening';
}

export function getInitials(fullName = '') {
  return fullName
    .split(' ')
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0].toUpperCase())
    .join('');
}

export function formatPercent(value) {
  return `${value}%`;
}

export function formatQuantity(affected, inspected) {
  return `${affected} of ${inspected} units`;
}
