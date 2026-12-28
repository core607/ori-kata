"""Compare a proposed workflow ledger to a trusted source snapshot."""
import argparse
import csv
from pathlib import Path, PurePosixPath
import re


def research(root):
    # Accept either the current docs directory or an older, flat ledger snapshot.
    return root / "research" if (root / "research").is_dir() else root


def provenance(root):
    versions = {}
    for line in (research(root) / "preservation.md").read_text(encoding="utf-8").splitlines():
        match = re.fullmatch(r"- ([A-Z])：(.+?[ /])([0-9a-f]{40})\)?", line)
        if match:
            if match[1] in versions:
                raise ValueError("duplicate provenance")
            versions[match[1]] = match[2], match[3]
    return versions


def read(root):
    root = research(root)
    mapping, rules = {}, {}
    with (root / "sources.tsv").open(encoding="utf-8") as stream:
        rows = csv.reader(stream, delimiter="\t")
        if next(rows, []) != ["source", "path", "behavior", "trigger"]:
            raise ValueError("bad sources header")
        for repo, path, rule, trigger in rows:
            key = repo, path
            names = rule.split(",")
            if (key in mapping or not all(key) or not trigger.strip()
                    or len(set(names)) != len(names)
                    or not all(re.fullmatch(r"[a-z][a-z0-9-]*", name) for name in names)
                    or ":" in path or "\\" in path or path.startswith(("/", "~"))
                    or ".." in PurePosixPath(path).parts):
                raise ValueError(f"bad or duplicate entry: {key}")
            mapping[key] = tuple(sorted(names)), trigger
    if not mapping or {repo for repo, _ in mapping} != set(provenance(root)):
        raise ValueError("missing or unknown source version")
    for line in (root / "preservation.md").read_text(encoding="utf-8").splitlines():
        if not line.startswith("|") or line.startswith(("| 行为 ", "|---")):
            continue
        cells = tuple(item.strip() for item in line.strip("|").split("|"))
        if len(cells) != 8 or not all(cells) or cells[0] in rules:
            raise ValueError(f"bad rule: {line}")
        rules[cells[0]] = cells[1:]
    if not rules:
        raise ValueError("empty ledger")
    return mapping, rules


def compare(reference, candidate):
    source, previous = read(reference)
    mapping, rules = read(candidate)
    if provenance(reference) != provenance(candidate):
        yield "review changed source attribution or version"
    for key, old in source.items():
        if key not in mapping:
            yield f"missing source {key}"
        elif mapping[key] != old:
            yield f"review changed assignment {key}: {old} -> {mapping[key]}"
    covered = set()
    for key, (names, _) in mapping.items():
        if key not in source:
            yield f"review new source {key}"
        for rule in names:
            covered.add(rule)
            if rule not in rules:
                yield f"unmapped {key}: {rule}"
    for rule in previous:
        if rule not in rules:
            yield f"missing rule {rule}"
        elif previous[rule] != rules[rule]:
            yield f"review changed rule {rule}"
    for rule, details in rules.items():
        if rule not in previous:
            yield f"review new rule {rule}"
        if details[4] not in {"保留", "适配", "不适用"}:
            yield f"unresolved {rule}"
        if rule not in covered:
            yield f"missing evidence {rule}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("candidate", type=Path)
    args = parser.parse_args()
    errors = list(compare(args.reference, args.candidate))
    if errors:
        raise SystemExit("\n".join(errors))
    sources, rules = read(args.candidate)
    print(f"{len(sources)} entries / {len(rules)} behaviors: structural check passed")


if __name__ == "__main__":
    main()
