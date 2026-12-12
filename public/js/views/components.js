// Small HTML builders shared by the views.
import { dueLabel, escapeHtml, formatDateTime, minutesLabel, quickAction } from '../format.js';

/** Page heading with an optional primary action button. */
export function pageHeader(title, action = null) {
  const button = action
    ? `<button class="button primary" type="button" data-action="${action.name}">${escapeHtml(action.label)}</button>`
    : '';
  return `<header class="page-header"><h1>${escapeHtml(title)}</h1>${button}</header>`;
}

export function statusTag(status) {
  const kind = status.toLowerCase().replace(' ', '-');
  return `<span class="tag tag-${kind}">${escapeHtml(status)}</span>`;
}

export function emptyRow(message) {
  return `<p class="empty">${escapeHtml(message)}</p>`;
}

/** One task as a row: title and subject, deadline, status, and its next step. */
export function taskRow(task, transitions, { now = new Date(), manage = false } = {}) {
  const next = quickAction(task.status, transitions);
  const overdue = task.status === 'Overdue' || (new Date(task.deadline) <= now && task.status !== 'Completed' && task.status !== 'Cancelled');
  const manageButtons = manage
    ? `<button class="link" type="button" data-action="task-edit" data-id="${task.id}">Edit</button>
       <button class="link danger" type="button" data-action="task-delete" data-id="${task.id}">Delete</button>`
    : '';
  const nextButton = next
    ? `<button class="button small" type="button" data-action="task-status" data-id="${task.id}" data-status="${next.status}">${next.label}</button>`
    : '';
  return `<li class="row">
    <div class="row-main">
      <span class="row-title">${escapeHtml(task.title)}${task.kind === 'Exam' ? ' <span class="kind">Exam</span>' : ''}</span>
      <span class="row-meta">${escapeHtml(task.subject)} · ${formatDateTime(task.deadline)}${task.priority === 'High' ? ' · High priority' : ''}</span>
    </div>
    <span class="row-due${overdue ? ' is-overdue' : ''}">${task.status === 'Completed' ? 'Done' : dueLabel(task.deadline, now)}</span>
    ${statusTag(task.status)}
    <span class="row-actions">${nextButton}${manageButtons}</span>
  </li>`;
}

/** One study session as a row, with a Log time button for past sessions that have no time recorded. */
export function sessionRow(session, { now = new Date(), manage = false } = {}) {
  const past = new Date(session.starts_at) <= now;
  const recorded = session.actual_minutes !== null && session.actual_minutes !== undefined;
  const time = recorded
    ? `${minutesLabel(session.actual_minutes)} studied`
    : `${minutesLabel(session.planned_minutes)} planned`;
  const logButton = past && !recorded
    ? `<button class="button small" type="button" data-action="session-log" data-id="${session.id}">Log time</button>`
    : '';
  const manageButtons = manage
    ? `<button class="link" type="button" data-action="session-edit" data-id="${session.id}">Edit</button>
       <button class="link danger" type="button" data-action="session-delete" data-id="${session.id}">Delete</button>`
    : '';
  return `<li class="row">
    <div class="row-main">
      <span class="row-title">${escapeHtml(session.title)}</span>
      <span class="row-meta">${escapeHtml(session.subject)} · ${formatDateTime(session.starts_at)}${session.task_title ? ` · for ${escapeHtml(session.task_title)}` : ''}</span>
    </div>
    <span class="row-due">${time}</span>
    <span></span>
    <span class="row-actions">${logButton}${manageButtons}</span>
  </li>`;
}

export function list(rows, emptyMessage) {
  return rows.length ? `<ul class="rows">${rows.join('')}</ul>` : emptyRow(emptyMessage);
}
