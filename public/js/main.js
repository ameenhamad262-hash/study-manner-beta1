// Starts the app: sign-in, navigation, the dialog and the click handlers.
import { api } from './api.js';
import { fromLocalInputValue } from './format.js';
import { minutesForm, sessionForm, subjectForm, taskForm, taskOptionsFor } from './views/forms.js';
import { overviewPage, progressPage, remindersPage, schedulePage, subjectsPage, tasksPage } from './views/pages.js';

const MESSAGE_MS = 4000;
const $ = (selector) => document.querySelector(selector);

let state = null;
let page = 'overview';
let taskFilter = 'active';
let registering = false;
let dialogAction = null;

const pages = {
  overview: () => overviewPage(state),
  tasks: () => tasksPage(state, taskFilter),
  schedule: () => schedulePage(state),
  subjects: () => subjectsPage(state),
  progress: () => progressPage(state),
  reminders: () => remindersPage(state),
};

let messageTimer;
function showMessage(text, isError = false) {
  const box = $('#message');
  box.textContent = text;
  box.className = isError ? 'message is-error is-visible' : 'message is-visible';
  clearTimeout(messageTimer);
  messageTimer = setTimeout(() => { box.className = 'message'; }, MESSAGE_MS);
}

function render() {
  if (!state) return;
  document.querySelectorAll('[data-page]').forEach((link) => {
    link.toggleAttribute('aria-current', link.dataset.page === page);
  });
  const unread = state.reminders.filter((r) => !r.read_at).length;
  $('#reminder-count').textContent = unread || '';
  $('#student-name').textContent = state.user.name;
  $('#view').innerHTML = pages[page]();
}

async function refresh() {
  state = await api.state();
  $('#sign-in').hidden = true;
  $('#app').hidden = false;
  render();
}

function goTo(name) {
  page = name;
  render();
  $('#view').focus();
  window.scrollTo(0, 0);
}

function showSignIn() {
  state = null;
  $('#app').hidden = true;
  $('#sign-in').hidden = false;
}

function setRegistering(value) {
  registering = value;
  $('#name-field').hidden = !value;
  $('#name-field input').required = value;
  $('#auth-heading').textContent = value ? 'Create an account' : 'Sign in';
  $('#auth-submit').textContent = value ? 'Create account' : 'Sign in';
  $('#auth-switch').textContent = value ? 'I already have an account' : 'Create an account';
  $('#password').autocomplete = value ? 'new-password' : 'current-password';
}

$('#auth-switch').addEventListener('click', () => setRegistering(!registering));

$('#auth-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  const details = Object.fromEntries(new FormData(event.target));
  const button = $('#auth-submit');
  button.disabled = true;
  try {
    if (registering) {
      await api.register(details);
      setRegistering(false);
      showMessage('Account created. Sign in with your email and password.');
    } else {
      await api.login(details);
      event.target.reset();
      page = 'overview';
      await refresh();
    }
  } catch (error) {
    showMessage(error.message, true);
  } finally {
    button.disabled = false;
  }
});

$('#sign-out').addEventListener('click', async () => {
  try {
    await api.logout();
  } finally {
    showSignIn();
  }
});

$('#nav').addEventListener('click', (event) => {
  const link = event.target.closest('[data-page]');
  if (link) {
    event.preventDefault();
    goTo(link.dataset.page);
  }
});

function openDialog(kind, form, record = {}) {
  dialogAction = { kind, id: record.id, record };
  $('#dialog-title').textContent = form.title;
  $('#dialog-body').innerHTML = form.body;
  $('#dialog-save').textContent = record.id || kind === 'minutes' ? 'Save' : 'Add';
  const subject = $('#dialog-form').elements.subject_id;
  if (kind === 'session' && subject) {
    subject.addEventListener('change', () => {
      $('#dialog-form').elements.task_id.innerHTML = taskOptionsFor(state, subject.value);
    });
  }
  $('#dialog').showModal();
}

function needSubjectFirst() {
  if (state.subjects.length) return false;
  showMessage('Add a subject first.', true);
  goTo('subjects');
  return true;
}

const find = (list, id) => list.find((item) => item.id === id);

const actions = {
  'subject-new': () => openDialog('subject', subjectForm()),
  'task-new': () => needSubjectFirst() || openDialog('task', taskForm(state)),
  'task-edit': (id) => openDialog('task', taskForm(state, find(state.tasks, id)), find(state.tasks, id)),
  'session-new': () => needSubjectFirst() || openDialog('session', sessionForm(state)),
  'session-edit': (id) => openDialog('session', sessionForm(state, find(state.sessions, id)), find(state.sessions, id)),
  'session-log': (id) => openDialog('minutes', minutesForm(find(state.sessions, id)), find(state.sessions, id)),
  'task-status': async (id, button) => {
    const task = find(state.tasks, id);
    await api.saveTask({ ...task, status: button.dataset.status }, id);
    await refresh();
    showMessage(button.dataset.status === 'Completed' ? `“${task.title}” marked complete.` : `Started “${task.title}”.`);
  },
  'reminder-read': async (id) => { await api.markReminderRead(id); await refresh(); },
  'task-delete': (id) => confirmDelete(() => api.deleteTask(id), 'Delete this task?'),
  'session-delete': (id) => confirmDelete(() => api.deleteSession(id), 'Delete this study session?'),
  'subject-delete': (id) => confirmDelete(() => api.deleteSubject(id), 'Delete this subject?'),
};

async function confirmDelete(request, question) {
  if (!window.confirm(question)) return;
  await request();
  await refresh();
  showMessage('Deleted.');
}

$('#view').addEventListener('click', async (event) => {
  const go = event.target.closest('[data-go]');
  if (go) { goTo(go.dataset.go); return; }
  const filter = event.target.closest('[data-filter]');
  if (filter) { taskFilter = filter.dataset.filter; render(); return; }
  const button = event.target.closest('[data-action]');
  if (!button || !actions[button.dataset.action]) return;
  button.disabled = true;
  try {
    await actions[button.dataset.action](Number(button.dataset.id), button);
  } catch (error) {
    showMessage(error.message, true);
  } finally {
    button.disabled = false;
  }
});

function formDetails(form) {
  const details = Object.fromEntries(new FormData(form));
  if ('reminder_enabled' in form.elements) details.reminder_enabled = form.elements.reminder_enabled.checked;
  if (details.deadline) details.deadline = fromLocalInputValue(details.deadline);
  if (details.starts_at) details.starts_at = fromLocalInputValue(details.starts_at);
  return details;
}

const savers = {
  subject: (details) => api.addSubject(details.name),
  task: (details, id) => api.saveTask(details, id),
  session: (details, id) => api.saveSession(details, id),
  minutes: (details, id) => api.recordMinutes(id, details.actual_minutes),
};

$('#dialog-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  const { kind, id } = dialogAction;
  const button = $('#dialog-save');
  button.disabled = true;
  try {
    await savers[kind](formDetails(event.target), id);
    $('#dialog').close();
    await refresh();
    showMessage('Saved.');
  } catch (error) {
    showMessage(error.message, true);
  } finally {
    button.disabled = false;
  }
});

$('#dialog-cancel').addEventListener('click', () => $('#dialog').close());

refresh().catch(showSignIn);
