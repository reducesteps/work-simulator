/**
 * Shift Hustle — shift loop, tickets and player actions.
 *
 * A day is a 480-minute shift from 9:00 AM to 5:00 PM. Work tickets spawn into
 * the queue with a payout, an energy cost and a stress impact; each one has a
 * countdown, and letting it expire costs you reputation. Completing tickets
 * builds a combo streak, and finishing the day shows the shift summary.
 */

import { MS_PER_WALL_MS, DAY_LENGTH_MS, RENT_PER_DAY, BILLS_PER_DAY, money, REPUTATION_BASE } from './engine.js';
import { TaskModal, taskForDay } from './taskmodal.js';

const TIPS = ['great work', 'on time', 'quality output', 'reliable', 'no excuses taken'];
const CATEGORIES = [
  {
    name: 'Admin', weight: 0.3, payout: [18, 42], energy: [9, 20], stress: [2, 7],
    titles: ['File the expense report', 'Send the calendar invite', 'Update the onboarding checklist', 'Reply to the vendor email'],
    urgentTitles: ['Approve the overtime sheet', 'Chase the missing sign-off', 'Reissue the access badges'],
  },
  {
    name: 'Fix', weight: 0.35, payout: [40, 96], energy: [22, 44], stress: [8, 18],
    titles: ['Chase the broken printer queue', 'Rebuild the shared drive index', 'Fix the access-control log', 'Repair the payroll export script'],
    urgentTitles: ['Rollback the failed deploy', 'Purge the stale cache', 'Bypass the broken network switch'],
  },
  {
    name: 'Urgent', weight: 0.2, payout: [75, 165], energy: [34, 62], stress: [18, 34],
    titles: ['Patch the night-shift outage', 'Recover the backup snapshot', 'Contain the data leak report'],
    urgentTitles: ['Cut the power to the wrong rack', 'Rebuild the failed database', 'Escalate the breach window'],
  },
  {
    name: 'Manual', weight: 0.15, payout: [30, 70], energy: [12, 26], stress: [4, 10],
    titles: ['Restock the supplies shelf', 'Scan the returned equipment', 'Log the handover notes', 'Count the lost-and-found tray'],
    urgentTitles: ['Recount the safe deposit', 'Audit the spare key cabinet'],
  },
];

const DAY_END_MS = DAY_LENGTH_MS;
const billsFor = () => RENT_PER_DAY + BILLS_PER_DAY;

/** Mini-games unlocked as the day number grows. */
export const TASK_DEFS = [
  { kind: 'triage', since: 1 },
  { kind: 'audit', since: 2 },
  { kind: 'sprint', since: 3 },
];

/**
 * A ticket's work takes this many seconds of the player's time to complete, and
 * it is lost after `expiresInMs` of shift time has passed. Wall-clock values are
 * converted to shift ms with MS_PER_WALL_MS.
 */
export function makeTicket(id, queueId) {
  const cat = CATEGORIES[Math.floor(Math.random() * CATEGORIES.length)];
  const urgent = queueId % 5 === 0;
  const wallMs = (0.9 + Math.random() * 0.8) * (0.7 + Math.random() * 0.6); // seconds of the player's time to finish it
  return {
    id,
    queueId,
    category: cat.name,
    title: pick(urgent ? cat.urgentTitles : cat.titles),
    expiresInMs: (urgent ? 55 : 110) * 1000 * MS_PER_WALL_MS, // shift ms left before the ticket is lost
    payout: cat.payout[urgent ? 1 : 0] + Math.floor(Math.random() * (cat.payout[1] - cat.payout[0])),
    energyCost: cat.energy[urgent ? 1 : 0] + Math.floor(Math.random() * (cat.energy[1] - cat.energy[0])),
    stressImpact: cat.stress[urgent ? 1 : 0] + Math.floor(Math.random() * (cat.stress[1] - cat.stress[0])),
    workTimeMs: Math.round(wallMs * MS_PER_WALL_MS), // shift ms consumed by the work
  };
}

/** Pick one of `arr`. */
const pick = (arr) => arr[Math.floor(Math.random() * arr.length)];

/** A day's worth of queued work, sized by the day number. */
export function spawnQueue(queueId, day) {
  const count = Math.min(7 + day * 2, 16);
  return Array.from({ length: count }, (_, i) => makeTicket(i, queueId));
}

/**
 * The shift itself: owns the day state, the ticket queue lifecycle and the
 * player actions. The engine runs the loop and paints the HUD from it.
 */
export class Game {
  constructor(engine) {
    this.engine = engine;
    this.state = null;
    this._rush = false;
    this._gameOver = false;
    this._taskList = [];
    this._modal = null;
  }

  /** Open a mini-game in the task modal. The shift keeps running behind it. */
  openTask(kind) {
    if (this._gameOver || this.state.timeMs >= DAY_END_MS) return;
    const def = TASK_DEFS.find((t) => t.kind === kind && this.state.day >= t.since);
    if (!def) return;

    // Only one panel is on screen at a time: settle the previous task first.
    if (this._modal) {
      const prev = this._modal;
      this._modal = null;
      prev.close();
    }

    const modal = new TaskModal(this);
    modal.open(taskForDay(this.state.day, kind));
    this._modal = modal;
    this._taskList.push({ kind, def });
  }

  /** Dismiss the task modal. */
  closeTasks() {
    if (!this._modal) return;
    const modal = this._modal;
    this._modal = null;
    modal.close();
    this._taskList = this._taskList.filter((t) => t.kind !== modal.task.name);
  }

  /** Apply a tip for settling a task early. */
  applyPoints(n) {
    const s = this.state;
    if (!s) return;
    s.tips += n;
    this.engine.setState(s);
  }

  /** A wrong answer costs reputation and stress. */
  applyStress(n) {
    const s = this.state;
    if (!s) return;
    s.stress = Math.min(100, s.stress + n);
    this.engine.setState(s);
  }

  /** Start a shift. `day` is the 1-based day number. */
  startDay(day) {
    const prevStress = this._stress ?? 0;
    this.state = {
      day,
      timeMs: 0,
      cash: Math.max(0, this._cash ?? 42),
      energy: 100,
      stress: Math.min(99, prevStress),
      reputation: Math.round((this._rep ?? REPUTATION_BASE) * 10) / 10,
      combo: 0,
      queue: spawnQueue(day, day),
      earned: 0,
      tips: 0,
      completed: 0,
      expired: 0,
    };
    this._stress = this.state.stress;
    this._cash = this.state.cash;
    this._rep = this.state.reputation;
    this.engine.setState(this.state);
    this._renderActions();
    this._renderSummary();
    this.engine.syncQueue();
  }

  /**
   * Advance the clock by `shiftMs` and tick anything that expires. `wallMs` is
   * real elapsed time, used for countdowns so they keep a constant length of
   * real time regardless of how fast the shift runs.
   */
  tick(shiftMs, wallMs) {
    if (!this.state || this._gameOver) return;
    const s = this.state;
    s.timeMs += shiftMs;

    for (const t of s.queue) {
      if (t.expired) continue;
      t.expiresInMs -= wallMs * MS_PER_WALL_MS;
      if (t.expiresInMs <= 0) {
        t.expired = true;
        this._expireTicket(t.id);
      }
    }

    if (s.timeMs >= DAY_END_MS) {
      s.timeMs = DAY_END_MS;
      this._endShift();
      return;
    }

    this.engine.updateHud();
  }

  _expireTicket(id) {
    const s = this.state;
    s.stress = Math.min(100, s.stress + 8);
    s.reputation = Math.round((s.reputation - 0.25) * 10) / 10;
    s.expired += 1;
    this._comboBroke();
    this.engine.setState(s);
    this.engine.syncQueue();
  }

  _comboBroke() {
    const s = this.state;
    s.combo = 0;
    if (s.combo >= 3) s.reputation = Math.round((s.reputation + 0.5) * 10) / 10;
  }

  /** Click a ticket to start working it. */
  work(id) {
    const s = this.state;
    if (!s || s.timeMs >= DAY_END_MS || this._gameOver) return;
    const t = s.queue.find((x) => x.id === id);
    if (!t || t.expired) return;

    // Working consumes a slice of the shift, energy and time.
    const rush = this._rush;
    const wallMs = (rush ? 1.1 : 2.2) * (0.7 + Math.random() * 0.6); // seconds of the player's time
    t.workTimeMs = Math.round(wallMs * MS_PER_WALL_MS);
    s.energy = Math.max(0, s.energy - t.energyCost);
    s.timeMs += t.workTimeMs;

    const el = document.querySelector(`[data-ticket="${id}"]`);
    if (el) el.querySelector('.ticket__btn').textContent = 'Working...';
    this.engine.setState(s);

    // Complete the work once the timer runs out.
    window.setTimeout(() => {
      const live = s.queue.find((x) => x.id === id);
      if (!live || live.expired) return;
      s.combo += 1;
      s.earned += t.payout;
      s.tips += Math.round(6 + Math.random() * 8);
      const repGain = this._rush ? -0.15 : 0.12 + s.combo * 0.05;
      s.reputation = Math.round((s.reputation + repGain) * 10) / 10;
      if (s.energy <= 0) s.energy = 15; // a small recharge after a hard run

      const node = document.querySelector(`[data-ticket="${id}"]`);
      if (node) {
        node.classList.add('ticket--done');
        node.querySelector('.ticket__btn').textContent = 'Done';
        node.querySelector('.ticket__btn').disabled = true;
      }
      this.engine.setState(s);

      s.queue = s.queue.filter((x) => x.id !== id);
      this.engine.setState(s);
      this.engine.syncQueue();
      this._renderSummary();
    }, t.workTimeMs);
  }

  coffeeBreak() {
    const s = this.state;
    if (!s || s.timeMs >= DAY_END_MS || this._gameOver) return;
    s.cash = Math.max(0, s.cash - 8);
    s.energy = Math.min(100, s.energy + 25);
    s.timeMs += 3 * 60000;
    this.engine.setState(s);
  }

  deepBreath() {
    const s = this.state;
    if (!s || s.timeMs >= DAY_END_MS || this._gameOver) return;
    s.stress = Math.max(0, s.stress - 15);
    s.timeMs += 2 * 60000;
    this.engine.setState(s);
  }

  toggleRush() {
    this._rush = !this._rush;
    const btn = document.querySelector('.action--rush');
    if (btn) {
      btn.classList.toggle('is-on', this._rush);
      btn.textContent = this._rush ? 'Rush mode: on' : 'Rush mode: off';
    }
  }

  _renderActions() {
    const s = this.state;
    if (!s) return;
    document.querySelectorAll('.action:not(.action--next)').forEach((el) => {
      el.disabled = this._shiftOver || this._gameOver;
    });
  }

  _renderSummary() {
    const s = this.state;
    if (!s) return;
    const repChange = Math.round((s.reputation - REPUTATION_BASE) * 10) / 10;
    document.getElementById('repChange').textContent = `${repChange >= 0 ? '+' : ''}${repChange.toFixed(1)} ★`;
  }

  /** Finish the current day and show the shift summary or game over. */
  _endShift() {
    const s = this.state;
    this._shiftOver = true;
    if (s.cash < 0) {
      s.cash = 0;
      this._showGameOver(false, 'Bankrupt \u2014 rent ate the last of it.');
    } else if (s.stress >= 100) {
      this._showGameOver(true, 'Burnout: the shift has ground you down to nothing.');
    } else {
      const net = s.earned + s.tips - billsFor();
      const repChange = Math.round((s.reputation - REPUTATION_BASE) * 10) / 10;
      this._showSummary(net, repChange);
    }
    this._renderActions();
  }

  _showGameOver(burnedOut, reason) {
    const s = this.state;
    const score = Math.max(0, s.earned + s.tips - billsFor() + s.combo * 5);
    document.getElementById('modalTitle').textContent = burnedOut ? 'Burnout' : 'You went bankrupt';
    document.getElementById('modalBody').innerHTML = `
      <p>${reason} The shift ends at ${s.day}:00 PM.</p>
      <div class="final__row"><span>Final score</span><b>${money(score)}</b></div>
      <div class="final__row"><span>Earnings</span><b>${money(s.earned + s.tips)}</b></div>
      <div class="final__row"><span>Completed / expired</span><b>${s.completed} / ${s.expired}</b></div>
    `;
    this._showModal('modalGameOver');
  }

  _showSummary(net, repChange) {
    const s = this.state;
    document.getElementById('modalSummaryTitle').textContent = 'End of shift';
    document.getElementById('modalSummaryBody').innerHTML = `
      <div class="summary__row"><span>Shift earnings</span><b>${money(s.earned)}</b></div>
      <div class="summary__row"><span>Tips earned</span><b>${money(s.tips)}</b></div>
      <div class="summary__row"><span>Daily rent + bills</span><b>-${money(billsFor())}</b></div>
      <div class="summary__row summary__row--total"><span>Net for the day</span><b>${net >= 0 ? '+' : ''}${money(net)}</b></div>
      <div class="summary__row"><span>Reputation change</span><b>${repChange >= 0 ? '+' : ''}${repChange.toFixed(1)} \u2605</b></div>
    `;
    this._showModal('modalSummary');
  }

  _showModal(id) {
    const el = document.getElementById(id);
    if (!el) return;
    el.hidden = false;
    this.engine.setState(this.state);
  }

  /** Finish the current day and start the next one. */
  startNextDay() {
    const s = this.state;
    if (s.timeMs < DAY_END_MS || this._gameOver) return;

    if (s.cash < 0) {
      s.cash = 0;
      this._showGameOver(false, 'Bankrupt \u2014 you owe more than you have.');
      return;
    }

    s.cash = Math.max(0, s.cash - billsFor());
    this.startDay(s.day + 1);
  }

  /** Burnout or bankruptcy — both end the run with a final score. */
  _checkGameOver() {
    const s = this.state;
    if (!s || this._gameOver) return;
    if (s.cash < 0) {
      this._gameOver = true;
      this._showGameOver(false, 'Bankruptcy: your account is in the red.');
    } else if (s.stress >= 100) {
      this._gameOver = true;
      this._showGameOver(true, 'Burnout: the shift has ground you down to nothing.');
    }
  }

  /** Public entry point used by the engine loop. */
  update(shiftMs, wallMs) {
    if (!this.state || this._gameOver) return;
    this.tick(shiftMs, wallMs);
    this._checkGameOver();
  }
}
