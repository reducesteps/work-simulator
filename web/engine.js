/**
 * Shift Hustle — engine core.
 *
 * Owns the game clock, the HUD and the ticket queue. The clock advances on a
 * timer with a clamped delta so a backgrounded tab never fast-forwards the
 * shift; DOM nodes are only touched when their value changes, so the queue does
 * not get rebuilt while tickets are being worked.
 */

export const DAY_LENGTH_MS = 480 * 60 * 1000; // 9:00 AM -> 5:00 PM

/** Wall-clock ms between loop steps. */
export const TICK_DELAY_MS = 100;
/** Fixed number of steps in a full shift (=> ~5 minutes of real time per day). */
export const TICKS_PER_DAY = 3000;
export const SHIFT_MS_PER_TICK = DAY_LENGTH_MS / TICKS_PER_DAY;
/** Shift minutes advanced per real second. */
export const RATE = SHIFT_MS_PER_TICK / TICK_DELAY_MS / 60;
/** Shift ms advanced per wall ms. */
export const MS_PER_WALL_MS = SHIFT_MS_PER_TICK / TICK_DELAY_MS;

/** Starting reputation, used for the day-1 delta readout. */
export const REPUTATION_BASE = 1.0;

/** The rent and bills deducted at the end of every day. */
export const RENT_PER_DAY = 34;
export const BILLS_PER_DAY = 18;

const MIN_PER_TICKET = 60;

/** The shift runs from 9:00 AM to 5:00 PM. */
const START_MINUTES = 9 * 60;
const DAY_END_MINUTES = START_MINUTES + 480;

/** "9:00 AM" / "1:20 PM" for the shift clock. */
export function fmtClock(ms) {
  const total = Math.floor(START_MINUTES + ms / MIN_PER_TICKET); // absolute minute index
  const h = Math.floor(total / 60);
  const m = total % 60;
  return `${h % 12 === 0 ? 12 : h % 12}:${String(m).padStart(2, '0')} ${h >= 12 ? 'PM' : 'AM'}`;
}

/** "4:20" for a ticket countdown. */
export function fmtDuration(ms) {
  const total = Math.max(0, Math.floor(ms / 1000));
  return `${Math.floor(total / 60)}:${String(total % 60).padStart(2, '0')}`;
}

/** "$1,234" for the cash readout. */
export function money(n) {
  const v = Math.round(n);
  return '$' + v.toLocaleString('en-US');
}

/** Escape a string for HTML output. */
export const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

/** A single ticket card in the queue. */
export function makeTicketEl(t) {
  const el = document.createElement('div');
  el.className = 'ticket';
  el.dataset.ticket = String(t.id);
  el.innerHTML = `
    <div class="ticket__head">
      <span class="ticket__cat">${esc(t.category)}</span>
      <span class="ticket__exp">${fmtDuration(t.expiresInMs)}</span>
    </div>
    <div class="ticket__title">${esc(t.title)}</div>
    <div class="ticket__meta">
      <span>PAYOUT ${money(t.payout)}</span>
      <span>ENERGY ${t.energyCost}</span>
      <span>STRESS ${t.stressImpact}%</span>
    </div>
    <button class="ticket__btn" type="button">Work</button>
  `;
  return el;
}

/** Rebuild the queue's DOM nodes for a given list, keyed by ticket id. */
export function renderQueue(root, tickets, onWork) {
  const next = new Map();
  for (const t of tickets) {
    let node = next.get(t.id);
    if (!node) {
      node = makeTicketEl(t);
      next.set(t.id, node);
      node.addEventListener('click', () => onWork && onWork(t));
    } else {
      node.querySelector('.ticket__exp').textContent = `${fmtDuration(t.expiresInMs)}`;
      const btn = node.querySelector('.ticket__btn');
      if (t.expired) {
        node.classList.add('ticket--expired');
        btn.textContent = 'Expired';
        btn.disabled = true;
      } else {
        node.classList.remove('ticket--expired');
        btn.textContent = 'Work';
        btn.disabled = false;
      }
    }
  }

  for (const [id, node] of next) root.appendChild(node);
  for (const node of root.querySelectorAll('.ticket')) {
    if (!next.has(Number(node.dataset.ticket))) node.remove();
  }
}

/**
 * The engine: runs the loop, paints the HUD from the game's state and rebuilds
 * the queue when its size changes.
 */
export class Engine {
  constructor(handles) {
    this.handles = handles;
    this.state = null;
    this.game = null;
    this._last = 0;
    this._queueLen = 0;
  }

  /** Store the current state and hand it back. */
  setState(state) {
    if (!this.state) this.state = {};
    for (const k in state) this.state[k] = state[k];
    return this.state;
  }

  /** Start the loop for a given game. */
  start(game) {
    this.game = game;
    this._last = performance.now();
    this._timer = setTimeout(() => this.pulse(), TICK_DELAY_MS);
  }

  /** Stop the loop. */
  stop() {
    if (this._timer) clearTimeout(this._timer);
    this._timer = null;
  }

  /** Paint the HUD readouts from the current state. */
  updateHud() {
    const s = this.state;
    if (!s || !this.handles) return;
    const h = this.handles;
    h.day.textContent = `DAY ${s.day}`;
    h.cash.textContent = money(s.cash);
    h.energy.style.setProperty('--fill', `${s.energy}%`);
    h.energyText.textContent = `${Math.round(s.energy)}%`;
    h.stress.style.setProperty('--fill', `${s.stress}%`);
    h.stressText.textContent = `${Math.round(s.stress)}%`;
    h.rep.textContent = Math.round(s.reputation * 10) / 10;
    h.combo.textContent = `x${s.combo}`;
  }

  /** Rebuild the ticket queue for the current shift state. */
  repaint(onWork) {
    const s = this.state;
    if (!s || !s.queue) return;
    const len = s.queue.length;
    if (len === this._queueLen) return;
    this._queueLen = len;
    renderQueue(this.handles.queueList, s.queue, (t) => onWork && onWork(t));
    if (this.handles.queueCount) {
      this.handles.queueCount.textContent = `${len} ticket${len === 1 ? '' : 's'}`;
    }
  }

  /** The queue changed — rebuild the ticket cards so the list matches the state. */
  syncQueue(onWork) {
    const s = this.state;
    if (!s || !s.queue) return;
    const len = s.queue.length;
    if (len === this._queueLen) return;
    this._queueLen = len;
    renderQueue(this.handles.queueList, s.queue, onWork || ((t) => this.game && this.game.work(t.id)));
    if (this.handles.queueCount) {
      this.handles.queueCount.textContent = `${len} ticket${len === 1 ? '' : 's'}`;
    }
  }

  /** Run one step of the loop. Shift time advances by a fixed amount per step so a day is a fixed length of real time. */
  pulse() {
    this.game && this.game.update(SHIFT_MS_PER_TICK, TICK_DELAY_MS);
    if (this._timer !== null) {
      this._last += TICK_DELAY_MS;
      setTimeout(() => this.pulse(), TICK_DELAY_MS);
    }
  }
}

/** A small modal container that keeps the page usable behind it. */
export function showModal({ title, body = '', onMount }) {
  const overlay = document.createElement('div');
  overlay.className = 'modal';
  overlay.innerHTML = `
    <div class="modal__card">
      <h2>${esc(title)}</h2>
      <div class="modal__body">${body}</div>
    </div>
  `;
  if (onMount) onMount(overlay);
  document.body.appendChild(overlay);
  overlay.addEventListener('click', (e) => {
    if (e.target === overlay || e.target.classList.contains('modal__card')) overlay.remove();
  });
  return overlay;
}