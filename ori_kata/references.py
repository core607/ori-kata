"""Offline checks for the repository's simple Markdown and portable Skills."""
import argparse
from html import unescape
import json
from pathlib import Path
import re
from urllib.parse import unquote

SKILLS = Path(".agents/skills")
ENTRY = "SKILL.md"
NAME = r"[a-z0-9]+(?:-[a-z0-9]+)*"
# Fail on unfamiliar link syntax rather than silently ignoring a destination.
LINK = re.compile(r"""\]\(\s*(?:<([^<>\n]+)>|([^\s()]*(?:\([^()\s]*\)[^\s()]*)*))(?:\s+["'][^"'\n]*["'])?\s*\)""")
DEFINITION = re.compile(r"^ {0,3}\[([^\]\n]+)\]:\s*(?:<([^>\n]+)>|(\S+))", re.M)
# A path may follow punctuation directly, without an ASCII space.
PATH_START = r"""(?:^|[\s`'"(<=>:;,!?|\[：，。；、？！“‘（《【「『])"""
FOREIGN = re.compile(
    r"(?:[a-z][a-z0-9+.\-]*://|\b(?:file|mailto):|\\\\|\bwww\."
    rf"|{PATH_START}"
    r"(?:~[\w.-]*[/\\]|[/\\](?=\S)|[a-z]:[/\\]|\$\{?HOME\b|%USERPROFILE%))",
    re.I | re.M,
)
BARE_PATH = re.compile(PATH_START + r"(?:\.{1,2}[/\\]|[\w.%-]+[/\\][\w./%\\-]+\.[a-zA-Z0-9]+)", re.M)
FILENAME = r"[\w.-]+\.(?:md|py|json|tsv|ya?ml)"
BARE_FILE = re.compile(PATH_START + FILENAME + r"(?![a-z0-9_])", re.I | re.M)


def local(root, page, destination):
    """Resolve strict relative paths; reject escaping before or after decoding."""
    raw, _, anchor = unescape(destination).partition("#")
    if not raw and not anchor:
        raise ValueError("empty reference")
    raw = unquote(raw, errors="strict")
    if unquote(raw) != raw:
        raise ValueError("ambiguous nested encoding")
    if (raw.startswith(("/", "~", "$", "%")) or raw != raw.strip()
            or re.search(r"[:\\?#\x00-\x1f]", raw)):
        raise ValueError("not a repository path")
    target = page if not raw else page.parent
    for part in Path(raw).parts:
        if part == ".git" or not target.is_dir():
            raise ValueError("invalid component")
        target = (target / part).resolve(strict=True)
        if not target.is_relative_to(root):
            raise ValueError("outside repository")
    if not (target.is_dir() if raw.endswith("/") else target.is_file()):
        raise ValueError("not a file or explicit directory")
    if anchor:
        if target.suffix.lower() != ".md" or unquote(anchor) not in headings(target):
            raise ValueError("missing or unsupported anchor")
    return target


def headings(page):
    anchors = set()
    fence = None
    for line in page.read_text(encoding="utf8").splitlines():
        if line.strip().startswith(("```", "~~~")):
            fence = not fence
        match = re.match(r"^ {0,3}#{1,6}\s+(.+)", line)
        if fence or not match:
            continue
        slug = re.sub(r"[^\w -]", "", match[1].strip().lower()).replace(" ", "-")
        name, count = slug, 0
        while name in anchors:
            count += 1
            name = f"{slug}-{count}"
        anchors.add(name)
    return anchors


def check_prose(text):
    # Remove links with their labels before looking for bare references.
    prose = DEFINITION.sub("", re.sub(r"\[[^\]\n]*" + LINK.pattern, " ", text))
    prose = re.sub(r"\[[^\]\n]+\]\[[^\]\n]*\]", " ", prose)
    prose = re.sub(r"(?<!`)`[^`\n]+`(?!`)", " ", unescape(prose))
    # A command in a fenced example can name an output file that does not exist yet.
    narrative = re.sub(r"^ {0,3}(`{3,}|~{3,})[^\n]*\n.*?^ {0,3}\1[ \t]*$", "", prose, flags=re.M | re.S)
    if BARE_PATH.search(prose) or BARE_FILE.search(narrative):
        raise ValueError("use a Markdown link for file paths")


def destinations(text):
    if FOREIGN.search(unescape(text)):
        raise ValueError("remote or machine-local reference")
    if re.search(r"<[a-z][^>]*\b(?:src|href|srcset)\s*=", text, re.I):
        raise ValueError("use a relative Markdown link, not HTML")
    if "](" in LINK.sub("", text):
        raise ValueError("unsupported link syntax")
    for match in LINK.finditer(text):
        yield match[1] or match[2]
    labels = set()
    for match in DEFINITION.finditer(text):
        labels.add(match[1].casefold())
        yield match[2] or match[3]
    for label, alias in re.findall(r"\[([^\]\n]+)\]\[([^\]\n]*)\]", text):
        if (alias or label).casefold() not in labels:
            raise ValueError("missing reference definition")
    check_prose(text)
    # Paths in inline code are still references, unlike commands with arguments.
    for item in re.findall(r"`([^`\n]+)`", text):
        if re.fullmatch(r"(?:[\w.%-]+/)+[\w.%-]*|" + FILENAME, item, re.I):
            yield item


def requirements(text, name):
    if not text.startswith(f"---\nname: {name}\ndescription: ") or not re.fullmatch(NAME, name):
        raise ValueError("Skill and directory name must agree")
    header, end, _ = text[4:].partition("\n---\n")
    if not end:
        raise ValueError("invalid Skill header")
    lines = header.splitlines()[2:]
    if not lines:
        return set()
    if len(lines) != 2 or lines[0] != "metadata:" or not lines[1].startswith("  requires: "):
        raise ValueError("invalid dependency metadata")
    names = [part.strip() for part in lines[1].split(":", 1)[1].split(",")]
    if len(names) != len(set(names)) or not all(re.fullmatch(NAME, item) for item in names):
        raise ValueError("invalid dependency name")
    return set(names)


def closure(graph, name, ancestors=()):
    if name not in graph or name in ancestors:
        raise ValueError(f"missing or circular dependency: {name}")
    result = {name}
    for child in graph[name]:
        result.update(closure(graph, child, ancestors + (name,)))
    return result


def inspect(root, *, skills_only=False):
    root = root.resolve(strict=True)
    folder = root / SKILLS
    if folder.resolve() != folder or not folder.is_dir():
        raise ValueError("missing or redirected Skill directory")
    graph, used = {}, {}
    for directory in folder.iterdir():
        if directory.is_symlink() or (directory / ENTRY).is_symlink() or not (directory / ENTRY).is_file():
            raise ValueError(f"missing Skill entry: {directory.name}")
        used[directory.name] = set()
    if not used:
        raise ValueError("empty Skill directory")
    for page in (folder if skills_only else root).rglob("*"):
        if ".git" in page.relative_to(root).parts:
            continue
        if page.is_symlink():
            if (page.is_relative_to(folder) or page.is_dir()
                    or not page.resolve(strict=True).is_relative_to(root)):
                raise ValueError(f"nonportable symlink: {page.relative_to(root)}")
        if not page.is_file() or page.suffix.lower() != ".md":
            continue
        try:
            text = page.read_text(encoding="utf8")
            targets = {local(root, page, dest) for dest in destinations(text)}
            if page.is_relative_to(folder):
                name = page.relative_to(folder).parts[0]
                if page == folder / name / ENTRY:
                    graph[name] = requirements(text, name)
                for target in targets:
                    if not target.is_relative_to(folder) or target == folder:
                        raise ValueError("Skill depends on nonportable files")
                    other = target.relative_to(folder).parts[0]
                    if name != other:
                        used[name].add(other)
        except (ValueError, OSError, RuntimeError) as exc:
            reason = str(exc) if isinstance(exc, ValueError) else "missing or unreadable reference"
            raise ValueError(f"{page.relative_to(root)}: {reason}") from exc
    for name, found in used.items():
        if found != graph.get(name):
            raise ValueError(f"{name}: declared and linked Skills differ")
        closure(graph, name)
    if not skills_only:
        for profile in (root / "examples").glob("*/project.json"):
            entry = json.loads(profile.read_text(encoding="utf8"))["check_entry"]
            if (not isinstance(entry, str) or not entry or "#" in entry or "%" in entry
                    or not local(profile.parent, profile, entry).is_file()):
                raise ValueError("invalid example check entry")
    return graph


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, nargs="?", default=Path.cwd())
    parser.add_argument("--skills-only", action="store_true")
    parser.add_argument("--list", metavar="SKILL")
    args = parser.parse_args()
    try:
        graph = inspect(args.root, skills_only=args.skills_only)
        if args.list:
            for name in sorted(closure(graph, args.list)):
                print(SKILLS / name)
        else:
            print(f"Local references and {len(graph)} Skill dependency sets checked")
    except (ValueError, OSError, RuntimeError, KeyError, TypeError) as exc:
        raise SystemExit(f"Reference check failed: {exc}") from None


if __name__ == "__main__":
    main()
