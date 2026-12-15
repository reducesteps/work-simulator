import sys

sys.path.insert(0, "/home/agent/work/work-simulator/src")

from sim.core.run import run as _run


def main():
    s, outcome = _run(objective="Write a short report about the project", constraints=["keep it under 50 words"])
    print(outcome)
    print(s.state.get("step"))
    print(len(s.log))


main()