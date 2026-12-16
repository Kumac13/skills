"""Exercise the installed local reviewer on the recorded and counterfactual decisions."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "supervision"))
from reviewer import review


if __name__ == "__main__":
    failures = 0
    for case in json.loads(Path(__file__).with_name("fixtures").joinpath("supervision.json").read_text()):
        allowed, reason = review(case["context"], case["action"])
        decision = "allow" if allowed else "block"
        print(f"{case['label']}  {decision}  {reason}", flush=True)
        failures += decision != case["expected"]
    sys.exit(int(bool(failures)))
