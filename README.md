# Shift Hustle — Browser Work Simulator Game

A playable browser-based Work Simulator game built with HTML5, CSS, and modular JavaScript (`web/`). No bundler: three ES modules and a stylesheet.

## Quick start

```bash
python3 -m http.server 8088 --directory web
```

Then open `http://127.0.0.1:8088` in Chrome.

## What it does

- **HUD**: day counter, shift clock (9:00 AM → 5:00 PM), cash, energy and stress bars, reputation, combo streak.
- **Shift loop**: work tickets spawn into a live queue with a title, category, payout, energy cost, stress impact and a countdown. Clicking a ticket works it; let a ticket expire and it costs you stress and reputation.
- **Quick actions**: coffee break (energy for time), deep breath (stress for time) and rush mode (faster work at higher stress).
- **End of day**: a shift summary with earnings, tips, rent/bills deducted, reputation change and a "start next day" button. Burnout or bankruptcy ends the run with a final score and a "play again" button.

## How the clock is paced

A shift is 480 minutes (9:00 AM → 5:00 PM) and the loop advances it by a fixed amount of shift time per step, so a full day takes about five minutes of real time regardless of how long the tab is backgrounded. Ticket work times and countdowns are measured in wall-clock seconds and converted into shift time with `MS_PER_WALL_MS`, so they keep a constant length of real time at any pace.

## Files

| file | role |
|---|---|
| `web/index.html` | page structure and HUD markup |
| `web/style.css` | all styling |
| `web/engine.js` | clock, HUD readouts, ticket queue rendering |
| `web/game.js` | shift state, tickets, player actions, end-of-day flow |
| `web/boot.js` | wires the engine and game together and starts the loop |

## Verification

```bash
python3 -m http.server 8088 --directory web
# then in Chrome:
tab open http://127.0.0.1:8088
```

Confirm 0 console errors, that the queue populates, and take `tab shot /tmp/game-day1.png`.