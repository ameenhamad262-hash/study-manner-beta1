// The add/edit forms shown in the dialog. Each returns { title, body } HTML.
import { escapeHtml, toLocalInputValue } from '../format.js';

const DEFAULT_PLANNED_MINUTES = 60;

function options(items, selected, label = (item) => item.name) {
  return items.map((item) => `<option value="${item.id}"${Number(selected) === item.id ? ' selected' : ''}>${escapeHtml(label(item))}</option>`).join('');
}

function plainOptions(values, selected) {
  return values.map((value) => `<option${value === selected ? ' selected' : ''}>${escapeHtml(value)}</option>`).join('');
}

export function subjectForm() {
  return {
    title: 'Add subject',
    body: '<label>Name<input name="name" required maxlength="160" placeholder="Mathematics" autocomplete="off"></label>',
  };
}

export function taskForm(state, task = {}) {
  const editing = Boolean(task.id);
  const statuses = editing ? [task.status, ...(state.rules.transitions[task.status] || [])] : [];
  return {
    title: editing ? 'Edit task' : 'Add task',
    body: `<label>Title<input name="title" required maxlength="160" value="${escapeHtml(task.title || '')}" placeholder="Maths exam"></label>
      <div class="field-row">
        <label>Subject<select name="subject_id" required><option value="">Choose…</option>${options(state.subjects, task.subject_id)}</select></label>
        <label>Type<select name="kind">${plainOptions(state.rules.kinds, task.kind || 'Assignment')}</select></label>
      </div>
      <div class="field-row">
        <label>Deadline<input type="datetime-local" name="deadline" required value="${task.deadline ? toLocalInputValue(task.deadline) : ''}"></label>
        <label>Priority<select name="priority">${plainOptions(state.rules.priorities, task.priority || 'Medium')}</select></label>
      </div>
      ${editing ? `<label>Status<select name="status">${plainOptions(statuses, task.status)}</select></label>` : ''}
      <label class="check"><input type="checkbox" name="reminder_enabled"${task.reminder_enabled || !editing ? ' checked' : ''}> Remind me 24 hours before the deadline</label>`,
  };
}

export function sessionForm(state, session = {}) {
  const editing = Boolean(session.id);
  const tasksForSubject = state.tasks.filter((t) => t.subject_id === session.subject_id);
  return {
    title: editing ? 'Edit study session' : 'Plan study session',
    body: `<label>What you will study<input name="title" required maxlength="160" value="${escapeHtml(session.title || '')}" placeholder="Algebra revision"></label>
      <div class="field-row">
        <label>Subject<select name="subject_id" required><option value="">Choose…</option>${options(state.subjects, session.subject_id)}</select></label>
        <label>For task (optional)<select name="task_id"><option value="">None</option>${options(tasksForSubject, session.task_id, (t) => t.title)}</select></label>
      </div>
      <div class="field-row">
        <label>Starts<input type="datetime-local" name="starts_at" required value="${session.starts_at ? toLocalInputValue(session.starts_at) : ''}"></label>
        <label>Planned minutes<input type="number" name="planned_minutes" min="1" max="10080" required value="${session.planned_minutes || DEFAULT_PLANNED_MINUTES}"></label>
      </div>
      <label>Minutes actually studied<input type="number" name="actual_minutes" min="0" max="10080" value="${session.actual_minutes ?? ''}" placeholder="Leave empty until you have studied"></label>`,
  };
}

export function minutesForm(session) {
  return {
    title: 'Log study time',
    body: `<p class="dialog-note">${escapeHtml(session.title)} · planned ${session.planned_minutes} min</p>
      <label>Minutes actually studied<input type="number" name="actual_minutes" min="0" max="10080" required autofocus></label>`,
  };
}

/** Task options for the session form after the subject changes. */
export function taskOptionsFor(state, subjectId) {
  const tasks = state.tasks.filter((t) => t.subject_id === Number(subjectId));
  return `<option value="">None</option>${options(tasks, null, (t) => t.title)}`;
}
