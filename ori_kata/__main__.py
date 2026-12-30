"""Offline replay. The report records observations, not approval to ship."""
import argparse
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from .scenarios import examples

ROOT = Path(__file__).resolve().parents[1]
SCENARIOS = {f"S{i:02}" for i in range(1, 22)}
LIMITS = {
    "S01": "Local checkout and a local reference, not a hosting API.",
    "S02": "Scope is supplied by the fixture, not inferred from language.",
    "S03": "Decision routing only; a reviewer must evaluate rationale and links.",
    "S04": "Declaration exists, not proof that an integration ran.",
    "S05": "Synthetic approvals; no real queues or branch deletion.",
    "S06": "Synthetic job records and advisory counter; no live CI or billing.",
    "S07": "Serial single-principal fixture, not database crash or concurrency safety.",
    "S08": "Simulated traffic state and rollback, no real restore.",
    "S09": "Synthetic history, title and destination evidence; no live API, upload or OCR.",
    "S10": "File-backed tracker double, no account or service integration.",
    "S11": "Plan and one synthetic legacy reader only, not product migration.",
    "S12": "Evidence policy only; no browser or screenshot was used.",
    "S13": "Synthetic requests, search results and acceptance facts; no real tracker writes.",
    "S14": "Synthetic review and ownership facts, isolated sample command; no project analysis or approval.",
    "S15": "Synthetic consumer and cost facts only; no automatic code analysis or deletion.",
    "S16": "Synthetic design routing and print queue only; no reviewer, model or live service.",
    "S17": "Fixed files in private fixtures; synthetic permissions, use and mounts. No concurrent actors.",
    "S18": "Synthetic design and retirement facts; isolated exports, not a live migration.",
    "S19": "Synthetic compatibility and cost evidence, not an assessment of real libraries.",
    "S20": "Isolated command, simulated upstream; no target deployment or recovery certification.",
    "S21": "Simulated view and request order only; no browser or rendering evidence.",
}


def digest(files):
    h = hashlib.sha256()
    for path in sorted(files):
        h.update(path.name.encode() + b"\0" + hashlib.sha256(path.read_bytes()).digest())
    return h.hexdigest()


def load_profile(project):
    profile = json.loads((project / "project.json").read_text(encoding="utf-8"))
    if type(profile.get("version")) is not int or profile["version"] <= 0:
        raise ValueError("Missing project version")
    for flag in ("browser", "screenshots", "advisory"):
        if type(profile[flag]) is not bool:
            raise ValueError(f"Invalid boolean: {flag}")
    if profile.get("task_mode") not in ("issue", "lightweight"):
        raise ValueError("Select an explicit task mode")
    jobs = profile["required"]
    if not isinstance(jobs, list) or not jobs or not all(isinstance(j, str) and j.strip() for j in jobs):
        raise ValueError("Non-empty required jobs must be declared")
    tracker = profile.get("tracker")
    if (not isinstance(tracker, dict) or type(tracker.get("write")) is not bool
            or not isinstance(tracker.get("states"), dict)
            or set(tracker["states"]) != {"changes", "merged", "review"}
            or not all(isinstance(value, str) and value.strip() for value in tracker["states"].values())):
        raise ValueError("Missing tracker capabilities")
    return profile


def replay(project):
    profile = load_profile(project)
    with TemporaryDirectory(prefix="ori-replay-") as tmp:
        results = [
            dict(scenario=case, inputs=data, expected=wanted, observed=got, match=wanted == got)
            for case, data, wanted, got in examples(project, profile, Path(tmp))
        ]
    return {"profile": profile, "cases": results}


def run():
    return {
        "format": 1,
        "engine": digest((ROOT / "ori_kata").glob("*.py")),
        "limits": LIMITS,
        "projects": {name: replay(ROOT / "examples" / name) for name in ("single", "workspace")},
    }


def index(data, *, scenarios=SCENARIOS):
    if data["format"] != 1 or set(data["projects"]) != {"single", "workspace"}:
        raise ValueError("unexpected report version or project set")
    result = {}
    for name, project in data["projects"].items():
        seen = set()
        for case in project["cases"]:
            key = name, case["scenario"], json.dumps(case["inputs"], sort_keys=True)
            if key in result:
                raise ValueError(f"duplicate case: {key}")
            seen.add(case["scenario"])
            result[key] = case
        if seen != scenarios:
            raise ValueError(f"{name}: inconsistent scenarios: {seen ^ scenarios}")
    return result


def violations(data, baseline=None):
    current = index(data)
    for key, row in current.items():
        if row["observed"] != row["expected"]:
            yield f"{key}: expected {row['expected']!r}, observed {row['observed']!r}"
    if baseline is None:
        return
    # Check an earlier report against its own declared scope. The union below
    # still flags every new or removed case; current coverage stays mandatory.
    previous = index(baseline, scenarios=set(baseline["limits"]))
    for name, project in data["projects"].items():
        if project["profile"] != baseline["projects"][name]["profile"]:
            yield f"{name}: project inputs changed"
    for key in sorted(previous.keys() | current.keys()):
        if key not in current or key not in previous:
            yield f"{key}: case added or missing"
        elif previous[key]["expected"] != current[key]["expected"]:
            yield f"{key}: expectation changed; review required"
        elif previous[key]["observed"] != current[key]["observed"]:
            yield f"{key}: observation changed; review required"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, help="write a new JSON evidence file (never overwrite)")
    parser.add_argument("--baseline", type=Path, help="compare against an earlier report")
    args = parser.parse_args()
    previous = json.loads(args.baseline.read_text(encoding="utf-8")) if args.baseline else None
    result = run()
    if args.report:
        with args.report.open("x", encoding="utf-8") as stream:
            json.dump(result, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
    print("Engine SHA-256:", result["engine"])
    for name, project in result["projects"].items():
        rows = project["cases"]
        print(f"{name}: {sum(row['match'] for row in rows)}/{len(rows)} fixture assertions matched")
    print("Offline examples only. No live approvals, deployment, browser or model calls.")
    errors = list(violations(result, previous))
    if errors:
        raise SystemExit("\n".join(errors))


if __name__ == "__main__":
    main()
