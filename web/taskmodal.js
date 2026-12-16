/**
 * Shift Hustle — the task modal: a clean panel with a live countdown bar that
 * hosts one of the three mini-games while the shift keeps running behind it.
 */

import { makeEmailTask, makeInvoiceTask, makeSprintTask } from './minigames.js';

const DURATION = { triage: 60000, audit: 75000, sprint: 90000 }; // ms the task is open for
const FAST_MS = 12000; // settling inside this earns a speed bonus

/** Pick one of `arr`. */
const pick = (arr) => arr[Math.floor(Math.random() * arr.length)];

/** A task factory. `day` scales the difficulty slightly. */
const TASKS = {};

export function registerTask(kind, factory) {
  TASKS[kind] = factory;
}

/* ---------------------------- Email Triage ---------------------------- */

registerTask('triage', (day) => ({
  name: 'Email triage',
  kind: 'triage', duration: DURATION.triage, task: makeEmailTask(day),
}));

/* ------------------------ Invoice / Spreadsheet Audit ------------------------ */

registerTask('audit', (day) => ({
  name: 'Invoice audit',
  kind: 'audit', duration: DURATION.audit, task: makeInvoiceTask(day),
}));

/* ------------------------- Quick Code / Memo Sprint ------------------------- */

registerTask('sprint', (day) => ({
  name: 'Code sprint',
  kind: 'sprint', duration: DURATION.sprint, task: makeSprintTask(day),
}));

/**
 * Build the active task for a given day. Returns a task with a countdown; the
 * inner game's prompt/check/score are forwarded so the modal can settle it. */
export function taskForDay(day, kind) {
  const t = TASKS[kind || pick(['triage', 'audit', 'sprint'])](day);
  const inner = t.task;
  return Object.assign({}, t, {
    prompt() { return inner.prompt(); },
    check(value) { return inner.check(value); },
    score() { return inner.score(); }
  });
}

/** The modal itself: renders the panel, runs the countdown and settles up. */
export class TaskModal {
  constructor(game) {
    this.game = game;
    this.root = null;
    this.bar = null;
    this.barText = null;
    this.timer = null;
    this.left = 0;
    this.done = false;
  }

  /** Listen once on the modal root, which outlives every prompt it renders. */
  _wireControls() {
    const root = this.root;
    if (!root) return;
    root.addEventListener('click', (e) => {
      const el = e.target.closest('[data-action]');
      if (!el) return;
      // The submit button is a control, not an answer: it sends whatever is typed.
      if (el.dataset.action === 'submit') {
        const input = root.querySelector('input');
        this.answer(input && input.value);
        return;
      }
      this.answer(el.dataset.action);
    });
    this.onKey(root);
  }

  /** Open a task and start the countdown. */
  open(task) {
    this.closeTimer();
    this.task = task;
    this.left = task.duration;
    this.done = false;
    this.start = Date.now();
    this.root = document.createElement('div');
    this.root.className = 'taskmodal';
    this.root.innerHTML = `
      <h2>${esc(task.name)}</h2>
      <div class="taskmodal__bar"><div class="taskmodal__fill" style="--fill:100%"></div></div>
      <p class="taskmodal__time"></p>
      <div class="taskmodal__body"></div>
    `;
    this.bar = this.root.querySelector('.taskmodal__fill');
    this.barText = this.root.querySelector('.taskmodal__time');
    this.barText.textContent = `${Math.floor(this.task.duration / 1000)}s`;
    document.body.appendChild(this.root);
    this._wireControls();
    this.renderPrompt();
    this.startTimer();
  }

  /** Show the prompt for the current task and wire its controls. `note` is a
   *  result line to append after the card — the round is over, so there is no
   *  next prompt to render. */
  renderPrompt(note) {
    const t = this.task;
    let p = null;
    if (t && (p = t.prompt())) {
      const body = document.createElement('div');
      body.innerHTML = this.bodyHTML(t, p, note);
      this.root.querySelector('.taskmodal__body').innerHTML = '';
      this.root.querySelector('.taskmodal__body').appendChild(body);
    } else if (note) {
      this.root.querySelector('.taskmodal__body').innerHTML =
        `<p class="taskmodal__note">${esc(note)}</p>`;
    } else {
      this.root.querySelector('.taskmodal__body').innerHTML = `<p>Task complete. Well done.</p>`;
    }
  }

  /** Keyboard support: 1/2/3 classify an email, Enter submits a typed command. */
  onKey(root) {
    root.addEventListener('keydown', (e) => {
      const t = this.task;
      if (!t || this.done) return;
      const map = { '1': 'urgent', '2': 'archive', '3': 'spam' };
      if (t.kind === 'triage' && map[e.key]) {
        e.preventDefault();
        this.answer(map[e.key]);
        return;
      }
      if (e.key === 'Enter') {
        const el = e.target.closest('[data-action]');
        if (el) {
          e.preventDefault();
          this.answer(el.dataset.action);
        }
      }
    });

    const input = root.querySelector('input');
    if (!input) return;
    input.addEventListener('keydown', (e) => {
      if (e.key === 'Enter') {
        e.preventDefault();
        this.answer(input.value);
      }
    });
  }

  /** The player made a move — check it and report the outcome. */
  answer(value) {
    if (this.done || !this.task || !this.task.check) return;
    const t = this.task;
    let ok = false;
    if (t.kind === 'triage') ok = t.check(value);
    else if (t.kind === 'audit') ok = t.check(value);
    else ok = t.check(value);
    this.done = true;

    // Settling well inside the window earns a speed bonus on top of the tip.
    const elapsed = Date.now() - this.start;
    const fast = elapsed < FAST_MS;
    let note;
    if (ok) {
      note = `Correct${fast ? ', +1 speed bonus — that was quick.' : ''}. +${fast ? 2 : 1} tips.`;
      this.game.applyPoints(fast ? 2 : 1);
    } else {
      note = 'Not quite. That added stress.';
      this.game.applyStress(6);
    }

    // the round is settled: show the result, then report complete when there is no prompt left
    this.renderPrompt(note);
  }

  /** The countdown ran out with nothing settled. */
  timeout() {
    if (this.done) return;
    this.done = true;
    this.root.querySelector('.taskmodal__body').innerHTML = `<p>Time ran out. The shift carries on.</p>`;
  }

  startTimer() {
    this.closeTimer();
    this._step = setInterval(() => {
      this.left -= 100;
      if (this.left <= 0) {
        this.left = 0;
        clearInterval(this._step);
        this.timeout();
        return;
      }
      const pct = Math.max(0, (this.left / this.task.duration) * 100);
      this.bar.style.setProperty('--fill', `${pct}%`);
      this.barText.textContent = `${Math.floor(this.left / 1000)}s`;
    }, 100);
  }

  closeTimer() {
    if (this._step) clearInterval(this._step);
    this._step = null;
  }

  /** Close the panel and hand back the result. */
  close() {
    this.closeTimer();
    if (this.root && this.root.parentNode) this.root.remove();
    return { ok: !this.done, score: 0 };
  }
}

/** Escape a string for HTML output. */
export const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

/** Which body to render for a prompt. `note` is the result line to append. */
TaskModal.prototype.bodyHTML = function (t, p, note) {
  const t2 = this.task;
  if (t2.kind === 'triage') {
    return `<div class="taskmodal__card">
      <p class="taskmodal__subject">${esc(p.subject)}</p>
      <p class="taskmodal__body">${esc(p.body)}</p>
      <div class="choices">
        <button type="button" data-action="urgent">Urgent</button>
        <button type="button" data-action="archive">Archive</button>
        <button type="button" data-action="spam">Spam</button>
      </div></div>` + (note ? `<p class="taskmodal__note">${esc(note)}</p>` : '');
  }

  if (t2.kind === 'audit') {
    const rows = p.map((r, i) =>
      `<tr role="button" tabindex="0" data-action="row-${i}" aria-label="row ${i} — ${esc(r.vendor)}"><td>${esc(r.vendor)}</td><td>${r.qty} × $${r.unit}</td><td>$${r.total}</td></tr>`).join('');
    return `<div class="taskmodal__card">
      <table>
        <thead><tr><th>Vendor</th><th>Qty × unit</th><th>Total</th></tr></thead>
        <tbody>${rows}</tbody></table>
      <p class="taskmodal__body">One row has a math or typo error. Find it.</p>
      <p class="taskmodal__hint">Select a row to check it, or say all is correct.</p>
      <button type="button" data-action="all">All correct?</button>
    </div>` + (note ? `<p class="taskmodal__note">${esc(note)}</p>` : '');
  }

  return `<div class="taskmodal__card">
    <p class="taskmodal__body">Type the command before the window runs out.</p>
    <input type="text" placeholder="${esc(p.phrase)}" data-answer>
    <button type="button" data-action="submit">Submit</button>
  </div>` + (note ? `<p class="taskmodal__note">${esc(note)}</p>` : '');
};