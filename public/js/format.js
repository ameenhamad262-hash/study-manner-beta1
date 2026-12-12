// Pure helpers for showing dates, durations and groups. No DOM access, so they
// are unit-tested with `node --test tests/js`.

const HOUR_MS = 60 * 60 * 1000;
const DAY_MS = 24 * HOUR_MS;
const WEEK_DAYS = 7;
const MINUTES_PER_HOUR = 60;

const HTML_ESCAPES = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };

/** Escape text before putting it into HTML, so a task title cannot inject markup. */
export function escapeHtml(value) {
  return String(value ?? '').replace(/[&<>"']/g, (char) => HTML_ESCAPES[char]);
}

/** "Fri 11 Dec, 10:00" in the student's own time zone. */
export function formatDateTime(iso, locale = undefined) {
  return new Date(iso).toLocaleString(locale, {
    weekday: 'short', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit',
  });
}

/** The value a <input type="datetime-local"> needs for a stored UTC time. */
export function toLocalInputValue(iso) {
  const date = new Date(iso);
  const local = new Date(date.getTime() - date.getTimezoneOffset() * 60000);
  return local.toISOString().slice(0, 16);
}

/** Convert a datetime-local value (the student's local time) to an ISO string in UTC. */
export function fromLocalInputValue(value) {
  return new Date(value).toISOString();
}

/** Whole days between two dates' calendar days (local time). */
function calendarDaysBetween(from, to) {
  const start = new Date(from.getFullYear(), from.getMonth(), from.getDate());
  const end = new Date(to.getFullYear(), to.getMonth(), to.getDate());
  return Math.round((end - start) / DAY_MS);
}

/** Short, specific wording for how far away a deadline is. */
export function dueLabel(iso, now = new Date()) {
  const due = new Date(iso);
  const diff = due - now;
  if (diff <= 0) {
    const days = Math.floor(-diff / DAY_MS);
    return days >= 1 ? `${days} ${days === 1 ? 'day' : 'days'} overdue` : 'Overdue';
  }
  if (diff < HOUR_MS) return `Due in ${Math.max(1, Math.round(diff / 60000))} min`;
  const days = calendarDaysBetween(now, due);
  if (days === 0) return `Due in ${Math.round(diff / HOUR_MS)} h`;
  if (days === 1) return 'Due tomorrow';
  return `Due in ${days} days`;
}

/** Split unfinished tasks into overdue, due within 7 days, and later. Input order is kept. */
export function groupByDue(tasks, now = new Date()) {
  const groups = { overdue: [], thisWeek: [], later: [] };
  const weekEnd = now.getTime() + WEEK_DAYS * DAY_MS;
  for (const task of tasks) {
    const due = new Date(task.deadline).getTime();
    if (due <= now.getTime()) groups.overdue.push(task);
    else if (due <= weekEnd) groups.thisWeek.push(task);
    else groups.later.push(task);
  }
  return groups;
}

/** "1 h 5 min", "40 min", "0 min". */
export function minutesLabel(minutes) {
  const total = Number(minutes) || 0;
  const hours = Math.floor(total / MINUTES_PER_HOUR);
  const rest = total % MINUTES_PER_HOUR;
  if (!hours) return `${rest} min`;
  return rest ? `${hours} h ${rest} min` : `${hours} h`;
}

/** Recorded minutes per subject, largest first. Sessions without recorded time are skipped. */
export function minutesBySubject(sessions) {
  const totals = new Map();
  for (const session of sessions) {
    if (session.actual_minutes === null || session.actual_minutes === undefined) continue;
    totals.set(session.subject, (totals.get(session.subject) || 0) + session.actual_minutes);
  }
  return [...totals].map(([subject, minutes]) => ({ subject, minutes }))
    .sort((a, b) => b.minutes - a.minutes || a.subject.localeCompare(b.subject));
}

/** Statuses that still need work. */
export const UNFINISHED = ['Pending', 'In Progress', 'Overdue'];

/** The one-click next step for a task, or null. Follows the server's transition rules. */
export function quickAction(status, transitions) {
  const allowed = transitions[status] || [];
  if (allowed.includes('Completed')) return { label: 'Complete', status: 'Completed' };
  if (allowed.includes('In Progress')) return { label: 'Start', status: 'In Progress' };
  return null;
}
