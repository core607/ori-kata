"""Compare a proposed workflow ledger to a trusted source snapshot."""
import argparse
import csv
from pathlib import Path


def read(root):
    mapping, rules = {}, {}
    with (root / "sources.tsv").open(encoding="utf-8") as stream:
        rows = csv.reader(stream, delimiter="\t")
        if next(rows, []) != ["source", "path", "behavior", "trigger"]:
            raise ValueError("bad sources header")
        for repo, path, rule, trigger in rows:
            key = repo, path
            if key in mapping or not all(key) or not trigger:
                raise ValueError(f"bad or duplicate entry: {key}")
            mapping[key] = rule, trigger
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
    for key, old in source.items():
        if key not in mapping:
            yield f"missing source {key}"
        elif mapping[key] != old:
            yield f"review changed assignment {key}: {old} -> {mapping[key]}"
    for key, (rule, _) in mapping.items():
        if rule not in rules:
            yield f"unmapped {key}: {rule}"
    for rule in previous:
        if rule not in rules:
            yield f"missing rule {rule}"
        elif previous[rule] != rules[rule]:
            yield f"review changed rule {rule}"
    for rule, details in rules.items():
        if details[4] not in {"保留", "适配", "不适用"}:
            yield f"unresolved {rule}"
        if not any(tag == rule for tag, _ in mapping.values()):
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
