"""Synthetic adapters for isolated, non-production tests."""
import json
import os
import stat
import subprocess
import shutil
import sys
from pathlib import Path

from . import rules


def label_command(root, *, source, include, launch):
    """Run a fixed sample in the checkout and again from only the packaged files."""
    checkout, bundle = root / "checkout", root / "bundle"
    script = checkout / source
    script.parent.mkdir(parents=True)
    script.write_text(
        "from pathlib import Path\n"
        "label = Path(__file__).with_name('label.txt')\n"
        "print(label.read_text() if label.is_file() else 'missing-template')\n",
        encoding="utf-8",
    )
    script.with_name("label.txt").write_text("printed", encoding="utf-8")
    for name in include:
        target = bundle / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(checkout / name, target)

    def run(folder, entry):
        if not (folder / entry).is_file():
            return "missing-entry"
        return subprocess.check_output(
            [sys.executable, "-I", "-B", "-S", entry], cwd=folder, text=True, timeout=10,
        ).strip()

    return [run(checkout, source), run(bundle, launch)]


class Sandbox:
    """Use a disposable checkout only; never use the invoking repository's Git config."""

    def __init__(self, root: Path):
        self.root = root
        self.env = {
            "PATH": os.environ["PATH"], "HOME": str(root),
            "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_AUTHOR_NAME": "Test", "GIT_AUTHOR_EMAIL": "test@example.invalid",
            "GIT_COMMITTER_NAME": "Test", "GIT_COMMITTER_EMAIL": "test@example.invalid",
            "GIT_AUTHOR_DATE": "2001-01-01T00:00:00Z", "GIT_COMMITTER_DATE": "2001-01-01T00:00:00Z",
        }
        for key in ("SystemRoot", "COMSPEC", "PATHEXT"):
            if key in os.environ:
                self.env[key] = os.environ[key]
        self.git("init", "-q", "--template=", "--initial-branch=main")
        self.commit("example", "base")
        self.git("branch", "remote-copy")

    def git(self, *args):
        return subprocess.check_output(
            ["git", *args], env=self.env, cwd=self.root, timeout=15, text=True,
        ).strip()

    def commit(self, content, title):
        (self.root / "sample.txt").write_text(content, encoding="utf-8")
        self.git("add", "sample.txt")
        self.git("commit", "-qm", title)

    def exposure(self, base, marker, title):
        """Demonstrate history vs tip with a text fixture, not a secret scanner."""
        commits = self.git("rev-list", f"{base}..HEAD").splitlines()
        hits = [sha for sha in commits if marker in self.git("show", f"{sha}:sample.txt")]
        return {"history": len(hits), "tip": marker in self.git("show", "HEAD:sample.txt"),
                "image_title": marker in title}

    def request(self, action, outside=False, approved=False):
        old = self.git("rev-parse", "HEAD")
        plan = rules.scope(action, outside=outside, owner_approved=approved)
        if plan == "repair":
            (self.root / "sample.txt").write_text("fixed", encoding="utf-8")
        return [plan, bool(self.git("status", "--porcelain")), self.git("rev-parse", "remote-copy") == old]


class Store:
    def __init__(self, path):
        self.path = path
        self.write({"grant": 1, "receipts": {}, "writes": []})

    def read(self):
        return json.loads(self.path.read_text(encoding="utf-8"))

    def write(self, data):
        self.path.write_text(json.dumps(data), encoding="utf-8")

    def submit(self, *, operation, value, expected_grant, drop_reply):
        state = self.read()
        result = rules.save(state, operation, value, expected_grant=expected_grant)
        if result == "committed":
            self.write(state)
        if drop_reply:
            raise TimeoutError("simulated lost reply")
        return result


def publish(readback, safe):
    """Observe whether the selected transition preserves accepted writes."""
    writes = ["new"] if readback != "withheld" or not safe else []
    action = rules.recover(readback, safe)
    if action == "rollback":
        writes.clear()
    return [action, len(writes)]


def issue(profile, path, relation, event, protected, **acceptance):
    tracker = profile["tracker"]
    path.write_text("original", encoding="utf-8")
    move = rules.transition(tracker, relation, event, protected=protected, **acceptance)
    if move not in {"manual", "keep"} and move in tracker["states"].values():
        path.write_text(move, encoding="utf-8")
    current = path.read_text(encoding="utf-8")
    return [move, current]


def migration(path, actions):
    """Read a v1 record under a v2 sample reader; don't upgrade it implicitly."""
    legacy = '{"version":1, "title":"sample"}'
    path.write_text(legacy, encoding="utf-8")
    title = None
    if "verify-preserved-data" in actions:
        row = json.loads(path.read_text(encoding="utf-8"))
        title = row["title"] if row["version"] == 1 else row["name"]
    return {"read": title, "unchanged": path.read_bytes() == legacy.encode()}


def print_design(*, eligibility, lookup_required, already_met):
    """The submitter alone knows current eligibility. A lookup reads only current state."""
    if already_met:
        return "reuse"
    if eligibility == "at-run":
        return "lookup"
    if eligibility == "accepted-offline":
        return "resolve-conflict" if lookup_required else "receipt"
    return "check-timing"


def print_trial(design, *, accepted, current):
    """Run one queued job; observe the return dependency even if the outcome agrees."""
    if design not in ("lookup", "receipt"):
        return ["no-execution", []]
    reads = []

    def lookup():
        reads.append("submitter")
        if current is None:
            raise TimeoutError
        return current

    try:
        permitted = lookup() if design == "lookup" else accepted
    except TimeoutError:
        return ["unavailable", reads]
    return ["print" if permitted else "denied", reads]


def cleanup_trial(root, *, change, **facts):
    """One fixed disposable file in a new private fixture, not a filesystem cleaner."""
    root.mkdir()
    item, proof = root / "scratch", root / "evidence"
    proof.write_bytes(b"keep")
    item.write_bytes(b"work")
    # Pin the original inode across replacement; an unlink can recycle it immediately.
    with item.open("rb") as pinned:
        original = os.fstat(pinned.fileno())
        if change == "replacement":
            other = root / "other"
            other.write_bytes(b"user")
            other.replace(item)
        elif change == "symlink":
            item.unlink()
            item.symlink_to(proof)
        elif change == "alias":
            os.link(item, root / "shared")

        current = item.lstat()
        same = (stat.S_ISREG(current.st_mode) and current.st_nlink == 1
                and os.path.samestat(original, current))
    action = rules.cleanup_action(same_item=same, **facts)
    if action == "remove-and-verify":
        item.unlink()

    # Observe the actual entries, not just the decision returned by the rule.
    remaining = {p.name: "link" if p.is_symlink() else p.read_text(encoding="ascii")
                 for p in root.iterdir()}
    return [action, remaining]


def export_trial(root, *, variant):
    """Run fixed synthetic export entries in isolation, observing the engine even on failure."""
    root.mkdir()
    old = """total = 0
def export(n):
    global total
    calls.append(__name__)
    if n < 0:
        return "error"
    total += n
    return total
"""
    new = """def export(n):
    calls.append(__name__)
    return n if n >= 0 else "error"
"""
    modules = {}
    routes = {"legacy": "old"}
    if variant != "before":
        routes = {"export": "new", "legacy": "adapter"}
        modules["new"] = new
        modules["adapter"] = "from new import export\n"
    if variant in ("before", "fallback", "dormant"):
        modules["old"] = old
    if variant == "fallback":
        modules["adapter"] = ("import new, old\n"
                              "def export(n):\n    return (new if n >= 0 else old).export(n)\n")
    if variant == "before":
        routes["experimental"] = "old"
    for name, source in modules.items():
        (root / f"{name}.py").write_text("from trace_log import calls\n" + source)
    (root / "trace_log.py").write_text("calls = []\n")
    command = """
import importlib, json, sys
sys.path.insert(0, '.')
from trace_log import calls
routes = json.loads(sys.argv[1])
observed = {}
for entry in ('export', 'legacy', 'experimental'):
    if entry in routes:
        run = importlib.import_module(routes[entry]).export
        calls.clear()
        observed[entry] = [run(3), run(3), run(-1), list(calls)]
print(json.dumps(observed))
"""
    observed = subprocess.check_output(
        [sys.executable, "-I", "-B", "-S", "-c", command, json.dumps(routes)], cwd=root, timeout=10)
    return [json.loads(observed), (root / "old.py").exists()]


def sync_trial(root, steps):
    """Install only the command. Every step restarts it with a fresh environment."""
    root.mkdir()
    command = root / "sync.py"
    shutil.copyfile(Path(__file__).with_name("sync_sample.py"), command)
    for reference, label, upstream in steps:
        result = subprocess.run(
            [sys.executable, "-I", "-B", "-S", command.name, reference, upstream],
            cwd=root, env={"LABEL": label} if label else {}, text=True, capture_output=True, timeout=10)
        counter = root / "count"
        yield [result.returncode, result.stdout.strip(), result.stderr.strip(),
               counter.read_text() if counter.exists() else None]


class SearchView:
    """Drive request callbacks in arbitrary order without a browser."""
    def __init__(self):
        self.current = None

    def start(self, query):
        request = (query, object())
        self.current = request
        self.state = "pending"
        return request

    def complete(self, request, payload):
        if request != self.current:
            return
        if not isinstance(payload, list) or not all(isinstance(item, str) for item in payload):
            self.state = "error"
        else:
            self.state = payload or "empty"
