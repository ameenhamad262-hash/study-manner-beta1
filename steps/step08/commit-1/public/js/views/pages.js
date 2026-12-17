// One function per page. Each takes the state from the server and returns HTML.
import { escapeHtml, formatDateTime, groupByDue, minutesBySubject, minutesLabel, UNFINISHED } from '../format.js';
import { list, pageHeader, sessionRow, taskRow } from './components.js';

const OVERVIEW_SESSION_LIMIT = 4;

function unfinished(tasks) {
  return tasks.filter((task) => UNFINISHED.includes(task.status));
}

function reminderBanner(state) {
  const unread = state.reminders.filter((reminder) => !reminder.read_at);
  if (!unread.length) return '';
  const names = unread.slice(0, 2).map((r) => escapeHtml(r.title)).join(', ');
  const more = unread.length > 2 ? ` and ${unread.length - 2} more` : '';
  return `<div class="notice" role="status"><span><strong>Reminder:</strong> ${names}${more} due within 24 hours.</span>
    <button class="link" type="button" data-go="reminders">Open reminders</button></div>`;
}

function figures(items) {
  return `<dl class="figures">${items.map(([label, value]) => `<div><dt>${label}</dt><dd>${value}</dd></div>`).join('')}</dl>`;
}

function section(title, body, extra = '') {
  return `<section class="panel"><div class="panel-head"><h2>${title}</h2>${extra}</div>${body}</section>`;
}

export function overviewPage(state, now = new Date()) {
  const transitions = state.rules.transitions;
  const groups = groupByDue(unfinished(state.tasks), now);
  const upcoming = state.sessions.filter((s) => new Date(s.starts_at) > now).slice(0, OVERVIEW_SESSION_LIMIT);
  const toLog = state.sessions.filter((s) => new Date(s.starts_at) <= now && s.actual_minutes === null);
  const dueSoon = [...groups.overdue, ...groups.thisWeek].map((t) => taskRow(t, transitions, { now }));
  return pageHeader('Overview', { name: 'task-new', label: 'Add task' })
    + reminderBanner(state)
    + figures([
      ['Overdue', groups.overdue.length],
      ['Due in 7 days', groups.thisWeek.length],
      ['Completed', state.progress.completed_tasks],
      ['Time studied', minutesLabel(state.progress.minutes_studied)],
    ])
    + section(groups.overdue.length ? 'Overdue and due in the next 7 days' : 'Due in the next 7 days', list(dueSoon, groups.later.length
      ? `Nothing due this week. Next deadline: ${formatDateTime(groups.later[0].deadline)}.`
      : 'No unfinished tasks.'), '<button class="link" type="button" data-go="tasks">All tasks</button>')
    + (toLog.length ? section('Log your study time', list(toLog.map((s) => sessionRow(s, { now })), '')) : '')
    + section('Next study sessions', list(upcoming.map((s) => sessionRow(s, { now })), 'No sessions planned.'),
      '<button class="link" type="button" data-action="session-new">Plan session</button>');
}

export const TASK_FILTERS = { active: 'Unfinished', completed: 'Completed', all: 'All' };

export function tasksPage(state, filter = 'active', now = new Date()) {
  const transitions = state.rules.transitions;
  const shown = state.tasks.filter((task) => {
    if (filter === 'active') return UNFINISHED.includes(task.status);
    if (filter === 'completed') return task.status === 'Completed';
    return true;
  });
  const tabs = Object.entries(TASK_FILTERS).map(([key, label]) => {
    const count = key === 'all' ? state.tasks.length
      : key === 'active' ? unfinished(state.tasks).length
        : state.tasks.filter((t) => t.status === 'Completed').length;
    return `<button type="button" class="tab${key === filter ? ' is-active' : ''}" data-filter="${key}" aria-pressed="${key === filter}">${label} <span class="count">${count}</span></button>`;
  }).join('');
  return pageHeader('Tasks and exams', { name: 'task-new', label: 'Add task' })
    + `<div class="tabs" role="group" aria-label="Show tasks">${tabs}</div>`
    + section('', list(shown.map((t) => taskRow(t, transitions, { now, manage: true })),
      state.subjects.length ? 'No tasks here.' : 'Add a subject first, then add your first task.'));
}

export function schedulePage(state, now = new Date()) {
  const upcoming = state.sessions.filter((s) => new Date(s.starts_at) > now);
  const past = state.sessions.filter((s) => new Date(s.starts_at) <= now).reverse();
  return pageHeader('Study schedule', { name: 'session-new', label: 'Plan session' })
    + section('Upcoming', list(upcoming.map((s) => sessionRow(s, { now, manage: true })), 'No sessions planned.'))
    + section('Past', list(past.map((s) => sessionRow(s, { now, manage: true })), 'No past sessions yet.'));
}

export function subjectsPage(state) {
  const rows = state.subjects.map((subject) => {
    const tasks = unfinished(state.tasks.filter((t) => t.subject_id === subject.id)).length;
    const sessions = state.sessions.filter((s) => s.subject_id === subject.id).length;
    return `<li class="row row-simple">
      <div class="row-main"><span class="row-title">${escapeHtml(subject.name)}</span>
      <span class="row-meta">${tasks} unfinished ${tasks === 1 ? 'task' : 'tasks'} · ${sessions} ${sessions === 1 ? 'session' : 'sessions'}</span></div>
      <span class="row-actions"><button class="link danger" type="button" data-action="subject-delete" data-id="${subject.id}">Delete</button></span>
    </li>`;
  });
  return pageHeader('Subjects', { name: 'subject-new', label: 'Add subject' })
    + section('', list(rows, 'No subjects yet. Add one for each course you take.'))
    + '<p class="hint">A subject can only be deleted when it has no tasks or study sessions.</p>';
}

export function progressPage(state) {
  const bySubject = minutesBySubject(state.sessions);
  const largest = bySubject.length ? bySubject[0].minutes : 0;
  const bars = bySubject.map(({ subject, minutes }) => `<li class="bar-row">
      <span>${escapeHtml(subject)}</span>
      <span class="bar"><span style="width:${largest ? Math.round((minutes / largest) * 100) : 0}%"></span></span>
      <span class="num">${minutesLabel(minutes)}</span></li>`);
  return pageHeader('Progress')
    + figures([
      ['Tasks completed', state.progress.completed_tasks],
      ['Sessions recorded', state.progress.recorded_sessions],
      ['Time studied', minutesLabel(state.progress.minutes_studied)],
    ])
    + section('Time studied by subject', bars.length ? `<ul class="bars">${bars.join('')}</ul>`
      : '<p class="empty">Log the minutes you actually studied after a session to see them here.</p>')
    + '<p class="hint">Only recorded minutes count. Planned time is never added to your total.</p>';
}

export function remindersPage(state) {
  const rows = state.reminders.map((r) => `<li class="row row-simple${r.read_at ? ' is-read' : ''}">
    <div class="row-main"><span class="row-title">${escapeHtml(r.title)}</span>
    <span class="row-meta">Due ${formatDateTime(r.deadline)} · reminder from ${formatDateTime(r.created_at)}</span></div>
    <span class="row-actions">${r.read_at ? '<span class="muted">Read</span>'
      : `<button class="button small" type="button" data-action="reminder-read" data-id="${r.id}">Mark read</button>`}</span>
  </li>`);
  return pageHeader('Reminders')
    + section('', list(rows, 'No reminders. Turn on “Remind me 24 hours before” when you add a task.'))
    + '<p class="hint">Reminders appear 24 hours before a deadline. If you were signed out then, they are waiting the next time you open Study Manner.</p>';
}
