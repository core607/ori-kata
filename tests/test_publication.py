"""Exercise the real index, commit graph, remote expansion, hook input and HTTP boundary."""
from contextlib import redirect_stdout, redirect_stderr
import hashlib
from io import BytesIO, StringIO
import ipaddress
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from ori_kata import github, publication
from ori_kata.fixtures import Sandbox

BASE = Path(__file__).resolve().parents[1]
SLUG = "example/fixture"
URL = "https://github.com/" + SLUG + ".git"
REPO = {"id": 37, "full_name": SLUG, "owner": {"login": "example"},
        "private": False, "visibility": "public"}


class PublicationTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.top = Path(tmp.name)
        root = self.top / "repo"
        root.mkdir()
        self.repo = Sandbox(root)
        self.repo.git("remote", "add", "origin", URL)
        self.marker = "internal-" + os.urandom(8).hex()
        self.pin = dict(repository=SLUG, id=37, visibility="public",
                        branches=["main", "lab"], blocked_terms=[self.marker])
        self.path = self.top / "policy.json"
        self.write_policy()
        self.msg = self.top / "message"
        self.msg.write_text("reviewed", encoding="utf-8")

    def write_policy(self):
        self.path.write_text(json.dumps(self.pin), encoding="utf-8")

    def invoke(self, *args, ok=False, lookup=None, hook_data=b"", policy=None):
        # Stub only the metadata call. Keep all Git queries and the command parser real.
        stream = StringIO()
        previous = Path.cwd()
        self.addCleanup(os.chdir, previous)
        os.chdir(self.repo.root)
        argv = ["preflight", "--policy", str(policy or self.path), *map(str, args)]
        with patch.dict(os.environ, self.repo.env, clear=True), patch.object(sys, "argv", argv), \
                patch.object(sys, "stdin") as stdin, redirect_stdout(stream), redirect_stderr(stream), \
                patch.object(github, "lookup", return_value=REPO, side_effect=lookup) as queried:
            stdin.buffer = BytesIO(hook_data)
            code = publication.main()
        os.chdir(previous)
        self.assertEqual(code == 0, ok, stream.getvalue())
        self.assertNotIn(self.marker, stream.getvalue())
        return stream.getvalue(), queried

    def test_staged_snapshot_ignores_clean_worktree(self):
        file = self.repo.root / "sample.txt"
        file.write_text(self.marker.upper())
        self.repo.git("add", ".")
        file.write_text("clean")
        output, _ = self.invoke("staged", self.msg)
        self.assertIn("restricted-term", output)
        self.repo.git("add", ".")
        self.invoke("staged", self.msg, ok=True)
        self.msg.write_text(self.marker)
        self.invoke("staged", self.msg)

    def test_staged_path_and_identity(self):
        self.repo.env["GIT_AUTHOR_NAME"] = self.marker
        self.invoke("staged", self.msg)
        self.repo.env["GIT_AUTHOR_NAME"] = "Sample"
        (self.repo.root / self.marker).write_text("clean")
        self.repo.git("add", ".")
        self.invoke("staged", self.msg)

    def test_untrusted_or_ambiguous_policy(self):
        path = self.repo.root / "policy"
        path.write_bytes(self.path.read_bytes())
        self.invoke("push", "origin", "main", policy=path)
        self.path.write_text('{"id": 9,' + json.dumps(self.pin)[1:])
        self.invoke("push", "origin", "main")
        self.pin["id"] = True
        self.write_policy()
        self.invoke("push", "origin", "main")

    def test_same_address_new_id_or_visibility(self):
        self.invoke("push", "origin", "main", ok=True)
        for facts in ({"id": 38}, {"id": None}, {"full_name": "example/other"},
                      {"owner": {"login": "other"}}, {"private": True}, {"visibility": "internal"}):
            self.invoke("push", "origin", "main", lookup=lambda *_: {**REPO, **facts})
        self.pin["visibility"] = "private"
        self.write_policy()
        self.invoke("push", "origin", "lab")
        self.invoke("push", "origin", "lab", ok=True,
                    lookup=lambda *_: {**REPO, "private": True, "visibility": "private"})

    def test_unverified_or_redirect_is_not_retried(self):
        with patch("ori_kata.github.HTTPSConnection") as client:
            connection = client.return_value
            response = connection.getresponse.return_value
            for status in (301, 302, 307, 308, 401, 403, 404, 429, 500):
                connection.reset_mock()
                response.status = status
                with self.assertRaises(ValueError):
                    github.lookup(SLUG, False)
                connection.request.assert_called_once()
                self.assertNotIn("Authorization", connection.request.call_args.kwargs["headers"])
            response.status = 200
            response.read.return_value = json.dumps(REPO).encode()
            with patch.dict(os.environ, {github.TOKEN_ENV: self.marker}):
                self.assertEqual(github.lookup(SLUG, True), REPO)
                self.assertEqual(client.call_args.args[0], "api.github.com")
                self.assertIn("Authorization", connection.request.call_args.kwargs["headers"])
        for failure in (TimeoutError(self.marker), ValueError(self.marker), OSError(self.marker)):
            output, _ = self.invoke("push", "origin", "main", lookup=failure)
            self.assertIn("target-unverified", output)

    def test_wrong_route_never_queries_provider(self):
        for remote, branch in (("origin", "feature"), ("missing", "main"), ("--all", "lab")):
            _, call = self.invoke("push", remote, branch)
            call.assert_not_called()
        for url in ("https://" + self.marker + "@github.com/" + SLUG, URL + "?access=" + self.marker,
                    URL + ".other", "git@github.com:" + SLUG, "https://github.com.invalid/" + SLUG):
            self.repo.git("remote", "set-url", "--push", "origin", url)
            _, call = self.invoke("push", "origin", "main")
            call.assert_not_called()

    def test_multiple_targets_and_rewrites(self):
        self.repo.git("remote", "set-url", "--add", "--push", "origin", URL)
        self.repo.git("remote", "set-url", "--add", "--push", "origin", URL + ".second")
        _, call = self.invoke("push", "origin", "main")
        call.assert_not_called()
        self.repo.git("config", "--unset-all", "remote.origin.pushurl")
        self.repo.git("config", "url.https://example.invalid/.pushInsteadOf", "https://github.com/")
        _, call = self.invoke("push", "origin", "main")
        call.assert_not_called()

    def test_hook_requires_the_exact_single_destination_and_tip(self):
        head = self.repo.git("rev-parse", "HEAD")
        line = f"refs/heads/main {head} refs/heads/main {'0' * len(head)}\n".encode()
        args = ("push", "origin", "main", "--hook-url")
        self.invoke(*args, URL, hook_data=line, ok=True)
        self.invoke(*args, URL + ".other", hook_data=line)
        for bad in (line * 2, b"", line.replace(b"heads", b"tags"),
                    line.replace(head.encode(), b"0" * len(head))):
            self.invoke(*args, URL, hook_data=bad)

    def test_merged_side_history_includes_removed_content(self):
        self.repo.git("switch", "-q", "-c", "side")
        self.repo.commit(self.marker, "first")
        self.repo.commit("clean", "second")
        self.repo.git("switch", "-q", "main")
        self.repo.git("merge", "-q", "--no-ff", "side", "-m", "merged")
        self.invoke("staged", self.msg, ok=True)
        output, _ = self.invoke("push", "origin", "main")
        self.assertIn("restricted-term", output)
        self.assertIn("commit=", output)

    def test_commit_message_and_replacement(self):
        self.repo.commit("clean", self.marker)
        bad = self.repo.git("rev-parse", "HEAD")
        self.repo.commit("next", "later")
        self.repo.git("replace", bad, "remote-copy")
        self.invoke("push", "origin", "main")

    def test_binary_review_is_exact(self):
        file = self.top / "chart.png"
        file.write_bytes(b"\x89PNG\0sample")
        output, _ = self.invoke("release", file)
        self.assertIn("manual-review", output)
        self.pin["reviewed_sha256"] = [hashlib.sha256(file.read_bytes()).hexdigest()]
        self.write_policy()
        self.invoke("release", file, ok=True)
        file.write_bytes(file.read_bytes() + b".")
        self.invoke("release", file)
        self.invoke("release", self.msg, file)
        self.invoke("release", self.top)

    def test_approved_digest_cannot_hide_restricted_bytes(self):
        file = self.top / "report.png"
        file.write_bytes(b"\x89PNG\0" + self.marker.encode())
        self.pin["reviewed_sha256"] = [hashlib.sha256(file.read_bytes()).hexdigest()]
        self.write_policy()
        self.assertIn("restricted-term", self.invoke("release", file)[0])

    def test_incomplete_history_is_not_clean(self):
        self.repo.commit("safe", "tip")
        shallow = self.repo.root / ".git" / "shallow"
        shallow.write_text(self.repo.git("rev-parse", "HEAD") + "\n")
        self.assertIn("incomplete-history", self.invoke("push", "origin", "main")[0])

    def test_branch_disclosure_and_lfs_pointer(self):
        self.repo.git("switch", "-q", "-c", self.marker)
        self.invoke("staged", self.msg)
        self.invoke("push", "origin", "main")
        self.repo.git("switch", "-q", "main")
        self.repo.commit("version https://git-lfs.github.com/spec/v1\n", "pointer")
        self.assertIn("external-object", self.invoke("push", "origin", "main")[0])

    def test_routing_change_during_check(self):
        def reconfigure(*_):
            self.repo.git("remote", "set-url", "--push", "origin", URL + ".other")
            return REPO
        output, _ = self.invoke("push", "origin", "main", lookup=reconfigure)
        self.assertIn("candidate-changed", output)

    def test_reviewed_media_and_sensitive_names(self):
        file = self.top / "notes.pdf"
        file.write_text("example")
        self.invoke("release", file)
        key = self.top / ".env"
        key.write_text("not a secret")
        self.assertIn("sensitive-path", self.invoke("release", key)[0])
        self.msg.write_text(str(ipaddress.ip_address((253 << 120) + 1)))
        self.assertIn("internal-address", self.invoke("release", self.msg)[0])

    def test_redaction_from_cli(self):
        for text in (self.marker, "ghp_" + "X" * 30,
                     "https://" + self.marker + "@example.invalid/", "api_key=" + "Z" * 32,
                     str(ipaddress.ip_address(bytes([10, 15, 3, 4])))):
            self.msg.write_text(text)
            result = subprocess.run(
                [sys.executable, "-B", "-m", "ori_kata.publication", "--policy", str(self.path),
                 "release", str(self.msg)], env={**self.repo.env, "PYTHONPATH": str(BASE)},
                cwd=self.repo.root, text=True, capture_output=True, timeout=15)
            self.assertEqual(result.returncode, 1)
            self.assertNotIn(text, result.stdout + result.stderr)
            self.assertNotIn(self.marker, result.stdout + result.stderr)
