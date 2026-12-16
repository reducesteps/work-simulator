# Work simulator

Simulate work end to end: take a description of work to be done, plan it into an ordered set of
steps, execute each step in an isolated sandboxed process, observe the accumulated state, remember
what is worth persisting, and report the outcome. The whole thing replays this VM's own agent loop
(reading A from `01-scope-0`) so the behaviour can be observed, measured and re-run.

The simulator runs headlessly from the CLI with no interactive input.

## Requirements

- Python 3.11 or newer.
- No runtime dependencies: the simulator uses only the standard library.
- Test and lint tooling for development (optional here, enforced in CI): `pytest`, `ruff`.

## Install

```sh
pip install .            # builds and runs without network
pip install -e ".[dev]"  # plus pytest + ruff
```

The project is importable from `src` (or a virtualenv), with no top-level imports of the repo dir.

## Run

```sh
python -m sim.cli run "Write a short report about the project" \
    --constraints "keep it under 50 words"
```

`run` prints a JSON record of the whole state: objective, constraints, final step, the log, and any
failures. `replay` reads such a record file and prints it again, so a run can be inspected mid-way
or diffed against another run of the same input.

```sh
python -m sim.cli replay <record.json> -v
```

## CLI reference

| Command | Description |
| --- | --- |
| `run [objective]` | Run the simulator on an objective, optionally with hard constraints. |
| `run --constraints <text>` | Add a constraint (e.g. "keep it under 50 words"). Repeatable. |
| `run --seed <id>` | Fixed seed for a reproducible run. |
| `run -v` | Print the human-readable report in addition to the JSON record. |
| `run -q` | Suppress the report. |
| `replay <file>` | Read and print an exported JSON record. `-v` prints the report. |

## Layout

```
src/sim/
  cli.py            command line entry point (run / replay)
  core/run.py       driver for one simulation run: plan -> execute -> observe -> remember -> report
  core/steps.py     the step set; the current step is the only callable one
  intake/__init__.py  free text in, structured plan out (objective, constraints, steps)
  memory/__init__.py    append-only persisted context keyed by run id
  report/__init__.py   structured logging, per-run traces and reporting
  tools/registry.py   tool definitions (name, arguments, effect)
  tools/__init__.py   sandboxed execution with recording
tests/             unit tests
```

## Tests

```sh
pytest -q            # or: python tests/run_all.py
ruff check src tests
```

CI fails on lint errors, test failures or type drift.