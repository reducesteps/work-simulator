/**
 * Shift Hustle — boot: wires the engine, the game and the DOM together.
 */

import { Engine, DAY_LENGTH_MS, money, REPUTATION_BASE } from './engine.js';
import { Game, TASK_DEFS } from './game.js';
import { RENT_PER_DAY, BILLS_PER_DAY } from './engine.js';
import { TaskModal, taskForDay } from './taskmodal.js';

const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => Array.from(document.querySelectorAll(sel));

/** The game owns the shift; the engine owns the clock and the readouts. */
const engine = new Engine({
  clock: $('#hudTime'),
  end: $('#hudEnd'),
  day: $('#hudDay'),
  cash: $('#hudCash'),
  energy: $('#barEnergy'),
  energyText: $('#hudEnergy'),
  stress: $('#barStress'),
  stressText: $('#hudStress'),
  rep: $('#hudRep'),
  combo: $('#hudCombo'),
  queueList: $('#queueList'),
  queueCount: $('#queueCount'),
  taskList: $('#taskList'),
  taskCount: $('#taskCount'),
});

const game = new Game(engine);

/** Rebuild the ticket queue from the current state and wire up ticket clicks. */
function paintQueue() {
  const s = game.state;
  if (!s || !s.queue) return;
  engine.repaint(s.queue, (t) => game.work(t.id));
}

function renderSummary() {
  const s = game.state;
  if (!s) return;
  const bills = RENT_PER_DAY + BILLS_PER_DAY;
  const net = s.earned + s.tips - bills;
  const repChange = Math.round((s.reputation - REPUTATION_BASE) * 10) / 10;
  $('#sumEarnings').textContent = money(s.earned);
  $('#sumTips').textContent = money(s.tips);
  $('#sumBills').textContent = `−${money(bills)}`;
  $('#sumNet').textContent = `${net >= 0 ? '+' : ''}${money(net)}`;
  $('#repChange').textContent = `${repChange >= 0 ? '+' : ''}${repChange.toFixed(1)} ★`;
  $('.summary').classList.toggle('is-open', s.timeMs >= DAY_LENGTH_MS);
}

/** Render the task list for the current day. */
function renderTasks() {
  const list = $('#taskList');
  const open = TASK_DEFS.filter((t) => game.state.day >= t.since);
  list.innerHTML = '';
  open.forEach((t) => {
    const li = document.createElement('li');
    const name = t.kind === 'triage' ? 'Email triage' : t.kind === 'audit' ? 'Invoice audit' : 'Code sprint';
    li.className = 'task';
    li.innerHTML = `<button type="button" class="task__btn"><span>${name}</span></button>`;
    li.querySelector('button').addEventListener('click', () => game.openTask(t.kind));
    list.appendChild(li);
  });
  $('#taskCount').textContent = `${open.length} open`;
}

/** Wire up the quick actions. */
function wireActions() {
  const map = {
    'coffee': game.coffeeBreak,
    'breath': game.deepBreath,
    'rush': game.toggleRush,
    'tasks': () => game.openTask('triage'),
    'next-day': () => game.startNextDay(),
    'again': () => location.reload(),
  };
  $$('.action').forEach((el) => {
    const name = el.dataset.action;
    if (name && map[name]) el.addEventListener('click', () => map[name]());
  });
}

/** Start the shift and run the loop. */
function start() {
  game.startDay(1);
  engine.start(game);
  wireActions();
  paintQueue();
  renderTasks();
  renderSummary();
}

start();
window.__boot = 'ok';
window.__game = game;
window.__engine = engine;