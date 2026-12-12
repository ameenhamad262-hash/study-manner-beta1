// Unit tests for public/js/format.js and the view helpers. Owner: Shnyan (front-end).
// Run with: node --test tests/js
import assert from 'node:assert/strict';
import { test } from 'node:test';

import {
  dueLabel, escapeHtml, groupByDue, minutesBySubject, minutesLabel, quickAction,
} from '../../public/js/format.js';
import { taskRow } from '../../public/js/views/components.js';

const NOW = new Date('2026-12-07T09:00:00Z');
const TRANSITIONS = {
  Pending: ['In Progress', 'Cancelled'], 'In Progress': ['Completed', 'Cancelled'],
  Overdue: ['In Progress', 'Cancelled'], Completed: [], Cancelled: [],
};
const hoursFromNow = (hours) => new Date(NOW.getTime() + hours * 3600000).toISOString();

test('escapeHtml neutralises markup in a task title', () => {
  assert.equal(escapeHtml('<img src=x onerror="alert(1)">'), '&lt;img src=x onerror=&quot;alert(1)&quot;&gt;');
  assert.equal(escapeHtml(null), '');
});

for (const [minutes, expected] of [[0, '0 min'], [40, '40 min'], [60, '1 h'], [65, '1 h 5 min'], [null, '0 min']]) {
  test(`minutesLabel(${minutes}) is "${expected}"`, () => assert.equal(minutesLabel(minutes), expected));
}

test('dueLabel describes past and future deadlines', () => {
  assert.equal(dueLabel(hoursFromNow(-1), NOW), 'Overdue');
  assert.equal(dueLabel(hoursFromNow(-49), NOW), '2 days overdue');
  assert.equal(dueLabel(hoursFromNow(0.5), NOW), 'Due in 30 min');
  assert.equal(dueLabel(hoursFromNow(5), NOW), 'Due in 5 h');
});

test('groupByDue puts the 7-day boundary in this week and later after it', () => {
  const tasks = [
    { id: 1, deadline: hoursFromNow(-2) },
    { id: 2, deadline: hoursFromNow(7 * 24) },      // exactly on the boundary
    { id: 3, deadline: hoursFromNow(7 * 24 + 1) },  // just after it
  ];
  const groups = groupByDue(tasks, NOW);
  assert.deepEqual(groups.overdue.map((t) => t.id), [1]);
  assert.deepEqual(groups.thisWeek.map((t) => t.id), [2]);
  assert.deepEqual(groups.later.map((t) => t.id), [3]);
});

test('minutesBySubject skips sessions without recorded time and sorts largest first', () => {
  const sessions = [
    { subject: 'Networks', actual_minutes: 25 },
    { subject: 'Maths', actual_minutes: 40 },
    { subject: 'Networks', actual_minutes: 30 },
    { subject: 'Maths', actual_minutes: null, planned_minutes: 60 },
  ];
  assert.deepEqual(minutesBySubject(sessions), [
    { subject: 'Networks', minutes: 55 }, { subject: 'Maths', minutes: 40 },
  ]);
});

test('quickAction offers the next allowed step only', () => {
  assert.deepEqual(quickAction('Pending', TRANSITIONS), { label: 'Start', status: 'In Progress' });
  assert.deepEqual(quickAction('In Progress', TRANSITIONS), { label: 'Complete', status: 'Completed' });
  assert.equal(quickAction('Completed', TRANSITIONS), null);
});

test('taskRow escapes the title and marks overdue work', () => {
  const html = taskRow({
    id: 7, title: '<b>Essay</b>', subject: 'English', kind: 'Assignment', priority: 'Low',
    status: 'Overdue', deadline: hoursFromNow(-30),
  }, TRANSITIONS, { now: NOW });
  assert.ok(html.includes('&lt;b&gt;Essay&lt;/b&gt;'));
  assert.ok(html.includes('is-overdue'));
  assert.ok(html.includes('data-status="In Progress"'));
});
