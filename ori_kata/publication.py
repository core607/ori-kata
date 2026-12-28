"""Read-only publication preflight. Run trusted code and policy outside candidate control."""
import argparse
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import unicodedata
from urllib.parse import unquote

from . import github

LIMIT = 4 * 1024 * 1024
OID = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})")
CREDENTIAL_PATTERN = re.compile(
    r"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----|"
    r"\b(?:gh[pousr]_|github_pat_|sk-|xox[baprs]-)[a-z0-9_-]{16,}|"
    r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b|"
    r"(?:https?|ssh)://[^\s/]+@|\bbearer\s+[a-z0-9_./+=-]{12,}|"
    r"""(?:password|passwd|token|api[-_]?key|secret)["']?\s*[:=]\s*["']?[a-z0-9_./+=-]{8,}""",
    re.I,
)
IP = re.compile(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])|(?<![\w:])(?:[a-fA-F0-9]{0,4}:){2,7}[a-fA-F0-9]{0,4}(?![\w:])")
MEDIA = re.compile(r"\.(png|jpe?g|gif|svg|webp|bmp|pdf|zip|gz|tar|7z|docx?|xlsx?|pptx?|mp[34]|mov|webm|wav)$", re.I)


class Block(Exception):
    """Messages are fixed reason codes, never derived from candidate text."""


def require(condition, code):
    if not condition:
        raise Block(code)


def git(*args):
    env = {**os.environ, "GIT_NO_LAZY_FETCH": "1", "GIT_ALLOW_PROTOCOL": "",
           "GIT_NO_REPLACE_OBJECTS": "1", "GIT_OPTIONAL_LOCKS": "0"}
    env.pop(github.TOKEN_ENV, None)
    return subprocess.check_output(
        ["git", *args], env=env, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, timeout=30,
    )


def unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "invalid-policy")
    return result


def policy(path):
    top = Path(os.fsdecode(git("rev-parse", "--show-toplevel")[:-1])).resolve()
    require(path.is_absolute() and not path.resolve().is_relative_to(top), "external-policy-required")
    data = json.loads(path.read_bytes(), object_pairs_hook=unique)
    fields = {"repository", "id", "visibility", "branches", "blocked_terms"}
    require(fields <= data.keys() <= fields | {"reviewed_sha256"}, "invalid-policy")
    github.canonical_url(data["repository"])
    require(type(data["id"]) is int and data["id"] > 0
            and data["visibility"] in ("public", "private"), "invalid-policy")
    for key in ("branches", "blocked_terms", "reviewed_sha256"):
        values = data.get(key, [])
        require(isinstance(values, list) and all(isinstance(v, str) and v.strip() for v in values),
                "invalid-policy")
    require(data["branches"] and all(re.fullmatch(r"[0-9a-f]{64}", h)
                                     for h in data.get("reviewed_sha256", [])), "invalid-policy")
    return data


def check_target(pin, urls, branch, lookup):
    """Compare independently approved identity, audience and route before publication."""
    require(branch in pin["branches"], "target-branch")
    expected = pin["repository"]
    url = github.canonical_url(expected)
    require(len(urls) == 1 and urls[0] in (url, url + ".git"), "push-destination")
    private = pin["visibility"] == "private"
    try:
        facts = lookup(expected, private)
        require(type(facts["id"]) is int and facts["id"] == pin["id"], "target-id")
        require(facts["full_name"] == expected and facts["owner"]["login"] == expected.split("/")[0],
                "target-owner-or-name")
        require(facts["visibility"] == pin["visibility"] and facts["private"] is private,
                "target-visibility")
    except Block:
        raise
    except Exception:
        raise Block("target-unverified") from None


def normalize(text):
    return unicodedata.normalize("NFKC", text).casefold()


def inspect_branch(pin):
    # Only attached local branches are covered. This also works before the first commit.
    inspect_text(git("symbolic-ref", "--quiet", "HEAD").decode(), pin)


def inspect_text(text, pin):
    decoded = unquote(text)
    for s in (text, decoded) if text != decoded else (text,):
        require(not CREDENTIAL_PATTERN.search(s), "possible-secret")
        folded = normalize(s)
        require(not any(normalize(t) in folded for t in pin["blocked_terms"]), "restricted-term")
        for match in IP.finditer(s):
            try:
                addr = ipaddress.ip_address(match[0])
            except ValueError:
                continue
            require(not addr.is_private or addr.is_loopback, "internal-address")


def inspect_name(name, pin):
    inspect_text(name, pin)
    require(not re.search(r"(^|/)(?:\.env(?:\..+)?|id_rsa|id_ed25519|[^/]+\.(?:key|p12|pfx))$", name, re.I),
            "sensitive-path")


def inspect_data(data, pin, name=""):
    require(len(data) <= LIMIT, "oversize")
    text = data.decode("utf-8", errors="replace")
    inspect_text(text, pin)
    require(not text.startswith("version https://git-lfs.github.com/spec/"), "external-object")
    if "\ufffd" in text or b"\0" in data or MEDIA.search(name):
        require(hashlib.sha256(data).hexdigest() in pin.get("reviewed_sha256", []), "manual-review")


def inspect_tree(pin, revision=None, seen=None):
    """Read the index or a complete commit tree. Never follow symlinks or check out files."""
    if revision is None:
        tree = git("ls-files", "--stage", "-z", "--full-name", "--", ":/")
    else:
        tree = git("ls-tree", "--full-tree", "-rz", revision)
    for entry in tree.split(b"\0"):
        if not entry:
            continue
        meta, raw_name = entry.split(b"\t", 1)
        mode, kind, third = meta.decode("ascii").split()
        if revision is None:
            require(third == "0", "unmerged-index")
            oid = kind
        else:
            require(kind == "blob", "external-object")
            oid = third
        require(mode in ("100644", "100755", "120000") and OID.fullmatch(oid), "external-object")
        try:
            name = raw_name.decode("utf-8")
            inspect_name(name, pin)
            key = (oid, bool(MEDIA.search(name)))
            if seen is not None and key in seen:
                continue
            require(int(git("cat-file", "-s", oid)) <= LIMIT, "oversize")
            inspect_data(git("cat-file", "blob", oid), pin, name)
            if seen is not None:
                seen.add(key)
        except Block as err:
            raise Block(f"{err} object={oid[:12]}") from None


def inspect_history(pin, head):
    """Include even removed files, side parents and roots; no unverified exclusions."""
    require(OID.fullmatch(head) and git("rev-parse", "--is-shallow-repository") == b"false\n",
            "incomplete-history")
    grafts = Path(os.fsdecode(git("rev-parse", "--git-path", "info/grafts")[:-1]))
    require(not grafts.exists() and not os.environ.get("GIT_GRAFT_FILE"), "incomplete-history")
    commits = git("rev-list", head).decode("ascii").splitlines()
    require(commits and commits[0] == head, "incomplete-history")
    seen = set()
    for rev in commits:
        try:
            require(int(git("cat-file", "-s", rev)) <= LIMIT, "oversize")
            inspect_data(git("cat-file", "commit", rev), pin)
            inspect_tree(pin, rev, seen)
        except Block as err:
            raise Block(f"{err} commit={rev[:12]}") from None
    return len(commits)


def inspect_file(pin, path):
    require(path.is_file() and not path.is_symlink() and path.stat().st_size <= LIMIT, "file-unverified")
    inspect_name(path.name, pin)
    inspect_data(path.read_bytes(), pin, path.name)


def verify_push(pin, remote, branch, hook_url=None):
    require(re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*", remote), "remote-name")
    ref = "refs/heads/" + branch
    git("check-ref-format", ref)
    inspect_text(ref, pin)
    inspect_branch(pin)
    raw = git("remote", "get-url", "--push", "--all", remote)
    require(raw.endswith(b"\n"), "push-destination")
    urls = raw[:-1].decode().split("\n")
    head = git("rev-parse", "--verify", "HEAD^{commit}").decode().strip()
    if hook_url is not None:
        require(urls == [hook_url], "hook-url")
        lines = sys.stdin.buffer.read(65537)
        require(len(lines) <= 65536 and len(lines.splitlines()) == 1, "single-update-required")
        source, tip, dest, previous = lines.decode().split()
        require(tip == head and dest == ref and OID.fullmatch(previous), "hook-update")
        inspect_text(source, pin)
    check_target(pin, urls, branch, github.lookup)
    count = inspect_history(pin, head)
    require(raw == git("remote", "get-url", "--push", "--all", remote)
            and head == git("rev-parse", "--verify", "HEAD^{commit}").decode().strip(),
            "candidate-changed")
    return f"revision={head} commits={count}"


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise Block("invalid-arguments")


def main():
    parser = Parser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--policy", required=True, type=Path)
    modes = parser.add_subparsers(dest="stage", required=True)
    staged = modes.add_parser("staged", help="check index, identities and proposed message")
    staged.add_argument("message", type=Path)
    push = modes.add_parser("push", help="check one HEAD to branch update")
    push.add_argument("remote")
    push.add_argument("branch")
    push.add_argument("--hook-url", help="pre-push only: verify actual URL and read update on stdin")
    release = modes.add_parser("release", help="scan explicit files, not a publishing command")
    release.add_argument("files", type=Path, nargs="+")
    try:
        args = parser.parse_args()
        pin = policy(args.policy)
        if args.stage == "staged":
            inspect_branch(pin)
            for ident in ("GIT_AUTHOR_IDENT", "GIT_COMMITTER_IDENT"):
                inspect_text(git("var", ident).decode(), pin)
            inspect_file(pin, args.message)
            inspect_tree(pin)
            summary = "index and message"
        elif args.stage == "push":
            summary = verify_push(pin, args.remote, args.branch, args.hook_url)
        else:
            for file in args.files:
                inspect_file(pin, file)
            summary = f"{len(args.files)} supplied files only"
    except Block as err:
        print("BLOCK:", err, file=sys.stderr)
        return 1
    except Exception:
        print("BLOCK: input or verification unavailable", file=sys.stderr)
        return 2
    print("Checks passed:", summary, "(not publication authorization)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
