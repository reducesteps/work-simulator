/**
 * Shift Hustle — the three inline mini-games that run inside a task modal.
 *
 * Pure logic, no DOM: each game builds a task instance you can prompt, check and
 * score as the player interacts with it. Difficulty comes from `day`, so the
 * tasks get harder as the shift goes on (more emails, more audit rows, faster
 * typing windows).
 */

const pick = (arr) => arr[Math.floor(Math.random() * arr.length)];
const shuffled = (arr) => {
  const a = arr.slice();
  for (let i = a.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
};

/* ========================= Email Triage ========================= */

const URGENT = [
  { kind: 'urgent', subject: 'Overdue — vendor invoice', body: 'Payment is 12 days late and interest is accruing.' },
  { kind: 'urgent', subject: 'Asap — server is down', body: 'Checkout has been returning 503 for the last ten minutes.' },
  { kind: 'urgent', subject: 'Deadline moved up', body: 'Compliance needs the signed-off retention policy by end of day.' },
  { kind: 'urgent', subject: 'Act now — access review', body: 'Six accounts are flagged for deprovisioning before the audit call.' },
  { kind: 'urgent', subject: 'Emergency — data leak report', body: 'A support ticket mentions a customer number in the public thread. Contain it.' },
  { kind: 'urgent', subject: 'Right away — printer queue broken', body: 'Everyone is stuck on job 4471. The page has gone stale and needs rebuilding.' },
];

const ARCHIVE = [
  { kind: 'archive', subject: 'Meeting notes — standup', body: 'Recap of yesterday\'s sync, plus the action list for this week.' },
  { kind: 'archive', subject: 'Monthly team recap', body: 'A summary of what we shipped and where we landed this month.' },
  { kind: 'archive', subject: 'Reminder — all-hands Friday', body: 'Calendar invite for the monthly all-hands meeting.' },
  { kind: 'archive', subject: 'Status update — onboarding', body: 'New starters are through day two and settling in well.' },
  { kind: 'archive', subject: 'Housekeeping — shared drive', body: 'A note about tidying the old project folder before quarter end.' },
  { kind: 'archive', subject: 'Social — lunch rota', body: 'Suggested times for next week\'s team lunches.' },
];

const SPAM = [
  { kind: 'spam', subject: 'Verify your account', body: 'Confirm your email address to keep your account active. Click the link below.' },
  { kind: 'spam', subject: 'You won a prize', body: 'Congratulations — you are one of our winners. Claim before the offer expires.' },
  { kind: 'spam', subject: 'Limited time offer', body: 'Get 90% off everything, just for a short while. Act now or miss out.' },
  { kind: 'spam', subject: 'Confirm your password', body: 'Someone is trying to log in as you. Reset it here to stay safe.' },
  { kind: 'spam', subject: 'Reset your OTP', body: 'Enter the code sent to your phone to complete verification.' },
  { kind: 'spam', subject: 'Click here to claim', body: 'Your reward is waiting. Send this address to a friend and collect yours.' },
];

/** A round of `n` emails, shown one at a time. The player classifies each as urgent, archive or spam. */
export function makeEmailTask(day) {
  const n = Math.min(4 + day, 9);
  const pool = shuffled([pick(URGENT), pick(URGENT), pick(ARCHIVE), pick(ARCHIVE),
    pick(SPAM), pick(SPAM)]).slice(0, n);

  let i = 0;
  let correct = 0;

  return {
    name: 'Email triage',
    prompt() {
      if (i >= pool.length) return null;
      const email = pool[i];
      i += 1;
      return email;
    },
    check(picked) {
      const want = pool[i - 1].kind;
      let ok = false;
      if (want === 'urgent' && picked === 'urgent') ok = true;
      else if (want === 'archive' && picked === 'archive') ok = true;
      else if (want === 'spam' && picked === 'spam') ok = true;
      this.done = true;   // this round is settled — no more prompts
      if (ok) correct += 1;
      return ok;
    },
    score() { return correct; },
  };
}

/* ================= Invoice / Spreadsheet Audit ================= */

const VENDOR = [
  'Acme Supplies', 'Bright & Co', 'Cloud Hosting Ltd', 'Delta Printworks', 'Echo Freight',
  'Formwork Studios', 'Grove Office Mart', 'Harbour Telecoms', 'Ironclad Security', 'Junction Canteen',
];

/** A 3-row expense table where exactly one row carries a math or typo error. */
export function makeInvoiceTask(day) {
  const n = Math.min(3 + day, 6);
  const rows = [];
  for (let i = 0; i < n; i++) {
    const vendor = pick(VENDOR);
    const qty = 1 + Math.floor(Math.random() * 24);
    const unit = 5 + Math.floor(Math.random() * 90);
    rows.push({ id: 'row-' + i, vendor, qty, unit, total: qty * unit });
  }
  // On some days every row is clean, so "all correct?" is the right answer.
  const clean = day % 3 === 0;
  const bugIndex = clean ? -1 : rows.length - 1;
  if (!clean) {
    const buggy = rows[bugIndex];
    if (day < 4) {
      buggy.total = (buggy.qty + 1) * buggy.unit; // the total was computed off a different quantity
    } else {
      const digits = String(buggy.total).padStart(3, '0').split('');
      const [a, b] = digits;
      buggy.total = Number(a + b + digits.slice(2).join('')); // a transposed pair of digits
    }
  }

  let done = false;   // the player has settled up — no more prompts

  return {
    name: 'Invoice audit',
    rows,
    bugIndex,
    prompt() {
      if (done) return null;
      return this.rows;
    },
    check(value) {
      done = true;
      if (this.bugIndex < 0) return String(value).toLowerCase() === 'all'; // nothing is wrong here
      const n = Number(String(value).replace(/\D/g, ''));
      return Number.isInteger(n) && n >= 0 && n < rows.length && n === this.bugIndex;
    },
    score() { return 1; },
  };
}

/* ================= Quick Code / Memo Sprint ================= */

const PHRASES = [
  'git commit -m fix',
  'npm test --watch',
  'docker compose up',
  'sudo apt install ripgrep',
  "echo 'hi' | grep hi",
  'curl https://api.github.com/repos/reducesteps/work-simulator',
  'git log --oneline -5',
];

/** Type the command before the window runs out. */
export function makeSprintTask(day) {
  const n = Math.min(3 + day, 6);
  const pool = shuffled(PHRASES).slice(0, n);
  let i = 0;
  let budget = Math.max(4200, 7200 - day * 180); // ms to type it in
  let done = false;   // the player has settled up — no more prompts

  return {
    name: 'Code sprint',
    last: null,
    prompt() {
      if (done || i >= pool.length) return null;
      const p = pool[i];
      i += 1;
      this.last = p;
      return { phrase: p, budget };
    },
    check(answer) {
      const want = this.last && this.last.toLowerCase().replace(/\s+/g, ' ');
      done = true;
      return String(answer).toLowerCase().replace(/\s+/g, ' ') === want;
    },
    score() { return 1; },
  };
}

/* ================= Task Modal host ================= */

/** A task instance with a live countdown bar. `prompt()` returns what to show,
 *  `check()` answers the player's move, `score()` reports the result. */