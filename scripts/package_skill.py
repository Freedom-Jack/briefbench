"""Build and check a reproducible skill ZIP. Run uv run python scripts/package_skill.py [--out DIR]."""
from __future__ import annotations

import argparse, hashlib, json, os, re, sys, zipfile
from pathlib import Path, PurePosixPath

try:
    from briefbench.treatments import _SKIPPED, files_sha256, folder_sha256, manual_files
except ImportError as error:
    sys.exit(f"package_skill: can't import the bench's folder hash ({error}). "
             "Run this as `uv run python scripts/package_skill.py`.")

ROOT = Path(__file__).resolve().parent.parent
FIELDS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools",    # Agent Skills
          "disable-model-invocation"}                   # the project's one extra field (AGENTS.md)
NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")          # lower-case letters and digits, single inner hyphens
VERSION = re.compile(r"[0-9A-Za-z][0-9A-Za-z.+_-]*")    # fits in a file name
LINE = re.compile(r"(?P<indent> *)(?P<key>[A-Za-z0-9_.-]+):(?:[ \t]+(?P<value>.*?))?[ \t]*")
MAX_LINES, MAX_NAME, MAX_DESCRIPTION, MAX_COMPATIBILITY = 150, 64, 1024, 500
STAMP = (1980, 1, 1, 0, 0, 0)                           # the earliest time a zip can hold
MODE = 0o100644 << 16                                   # a regular file, rw-r--r--, as a zip made on Unix holds it
UNIX = 3                                                # the zip "made by" system that gives MODE its meaning

class Refused(Exception):
    """A check failed. Each argument is one problem, worded for the person running the script."""

def scalar(raw: str | None, where: str) -> str | None:
    """A one-line YAML value as text, or None when it is empty."""
    raw = raw or ""
    if raw[:1] in ("'", '"'):
        found = re.fullmatch(r"""(?:'((?:[^']|'')*)'|"((?:[^"\\]|\\.)*)")(?:[ \t]+#.*)?""", raw)
        if not found:
            raise Refused(f"{where}: close the quoted value on the same line")
        if found[1] is not None:
            return found[1].replace("''", "'")
        try:
            return json.loads(f'"{found[2]}"', strict=False)        # JSON's escapes are a subset of YAML's
        except ValueError:
            raise Refused(f"{where}: in double quotes, use only the escapes \\\" \\\\ \\/ \\b \\f \\n \\r \\t "
                          "and \\uXXXX") from None
    value = re.split(r"[ \t]#", raw, maxsplit=1)[0].rstrip()         # " #" starts a comment
    if not value or value[0] == "#":
        return None
    if value[0] in "[]{},&*!|>%@`" or value[:2] in ("- ", "? ") or ": " in value or value.endswith(":"):
        raise Refused(f"{where}: write this value on one line, in quotes if it holds ': ' or starts with a symbol")
    return value

def front_matter(text: str) -> dict:
    """Accept only single-line scalars and one level of nested fields."""
    lines = text.splitlines()
    if not lines or lines[0].rstrip() != "---":
        raise Refused("SKILL.md must start with a '---' line that opens its front matter")
    end = next((i for i, line in enumerate(lines[1:], 1) if line.rstrip() == "---"), None)
    if end is None:
        raise Refused("SKILL.md's front matter has no closing '---' line")
    fields: dict = {}
    parent = depth = None
    for number, line in enumerate(lines[1:end], 2):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        where = f"SKILL.md line {number}"
        found = LINE.fullmatch(line)
        if not found:
            raise Refused(f"{where}: write each field as one 'key: value' line, indented with spaces if nested")
        key, value = found["key"], scalar(found["value"], where)
        if not found["indent"]:                     # a top-level field; a bare "key:" opens a nested map
            into, parent, depth = fields, (key if value is None else None), None
            value = {} if value is None else value
        elif parent and value is not None and depth in (None, len(found["indent"])):
            into, depth = fields[parent], len(found["indent"])
        else:
            raise Refused(f"{where}: only one level of nested keys is read, each with a value on its own line")
        if key in into:
            raise Refused(f"{where}: {key} is set twice")
        into[key] = value
    return fields

def check(folder: Path, text: str) -> tuple[str, str]:
    """The skill's name and version. Refused lists every problem found."""
    problems = []
    if len(text.splitlines()) > MAX_LINES:
        problems.append(f"SKILL.md is {len(text.splitlines())} lines; the project's limit is {MAX_LINES}")
    try:
        fields = front_matter(text)
    except Refused as error:
        raise Refused(*problems, *error.args) from None
    unknown = sorted(set(fields) - FIELDS)
    if unknown:
        problems.append(f"unknown front-matter field {', '.join(unknown)}: the skill uses only the Agent Skills "
                        "fields and disable-model-invocation (AGENTS.md). To allow another, add it to FIELDS here")
    name, description = fields.get("name"), fields.get("description")
    if not isinstance(name, str):
        problems.append("name is missing")
    elif len(name) > MAX_NAME or not NAME.fullmatch(name):
        problems.append(f"name {name!r} must be at most {MAX_NAME} lower-case letters, digits and single hyphens, "
                        "with no hyphen at either end")
    elif name != folder.name:
        problems.append(f"name {name!r} must match the skill's folder name, {folder.name!r}")
    if not isinstance(description, str) or not description.strip():
        problems.append("description is missing or empty")
    elif len(description) > MAX_DESCRIPTION:
        problems.append(f"description is {len(description)} characters; the limit is {MAX_DESCRIPTION}")
    compatibility = fields.get("compatibility")
    if isinstance(compatibility, str) and len(compatibility) > MAX_COMPATIBILITY:
        problems.append(f"compatibility is {len(compatibility)} characters; the limit is {MAX_COMPATIBILITY}")
    metadata = fields.get("metadata")
    version = metadata.get("version") if isinstance(metadata, dict) else None
    if not version:
        problems.append("metadata.version is missing")
    elif not VERSION.fullmatch(version):
        problems.append(f"metadata.version {version!r} must be letters, digits and . + _ - only, to name the zip")
    if problems:
        raise Refused(*problems)
    return name, version

def members(folder: Path) -> list[PurePosixPath]:
    """Use the same relative paths as the bench in ZIP order."""
    found, problems = [], []
    for path in sorted(folder.rglob("*")):
        rel = PurePosixPath(path.relative_to(folder).as_posix())
        if _SKIPPED.intersection(rel.parts):
            continue
        if path.is_symlink():
            problems.append(f"{rel} is a symlink; replace it with the file itself")
        elif rel.name.startswith("."):
            problems.append(f"{rel} is hidden; remove it, or it ships in the zip and counts in the bench hash")
        elif path.is_file():
            found.append(rel)
    if problems:
        raise Refused(*problems)
    return sorted(found)

def build(target: Path, name: str, sources: dict[PurePosixPath, bytes]) -> None:
    """Write the zip so that its bytes depend on the source alone."""
    with zipfile.ZipFile(target, "w") as archive:
        for rel in sorted(sources):
            info = zipfile.ZipInfo(f"{name}/{rel}", date_time=STAMP)
            info.compress_type, info.create_system, info.external_attr = zipfile.ZIP_STORED, UNIX, MODE
            archive.writestr(info, sources[rel])

def verify(target: Path, name: str, folder: Path, files: list[PurePosixPath], bench: str, *, standard=False) -> None:
    """Verify uncompressed paths and bytes with the same digest as a frozen treatment."""
    with zipfile.ZipFile(target) as archive:
        if archive.namelist() != [f"{name}/{rel}" for rel in files]:
            raise Refused("the zip does not hold exactly the skill's files in order")
        contents = {}
        for info, rel in zip(archive.infolist(), files):
            contents[str(rel)] = archive.read(info)
            expected = standard_skill(folder) if standard else (folder / rel).read_bytes()
            if contents[str(rel)] != expected:
                raise Refused(f"{info.filename} in the zip differs from {rel} in the skill folder")
            if (info.date_time, info.external_attr, info.create_system, info.compress_type) != (
                    STAMP, MODE, UNIX, zipfile.ZIP_STORED):
                raise Refused(f"{info.filename} lacks the fixed time, mode or storage that make the zip reproducible")
        if files_sha256(contents) != bench:
            raise Refused("the uncompressed files differ from the skill folder's bench hash")

def standard_skill(folder: Path) -> bytes:
    """Export only a deliberately portable Brief. Never strip controls from the reference."""
    files = manual_files(folder)
    if "scripts/personal.py" in files:
        raise Refused("Use the complete Brief package. A Markdown-only export would omit private choices.")
    source = files.get("SKILL.md", b"")
    header, end, body = source.partition(b"\n---\n")
    extension = b"\ndisable-model-invocation: true\n"
    if (not end or extension not in header or
            front_matter(source.decode())["metadata"].get("invocation") != "explicit"):
        raise Refused("--standard needs a portable Brief with an explicit invocation policy")
    return header.replace(extension, b"\n", 1) + end + body

def shown(path: Path) -> str:
    path, cwd = path.resolve(), Path.cwd().resolve()
    return str(path.relative_to(cwd) if path.is_relative_to(cwd) else path)

def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="package_skill", allow_abbrev=False, description="Build a reproducible skill ZIP.")
    parser.add_argument("--out", type=Path, default=ROOT/"dist", help="output directory (default: repo dist/)")
    parser.add_argument("--skill", type=Path, default=ROOT/"skills/brief", help="source (default: repo skills/brief)")
    parser.add_argument("--standard", action="store_true", help="portable candidate for explicit-invocation hosts that accept only standard fields")
    args = parser.parse_args(argv)
    folder, out = args.skill.expanduser().resolve(), args.out.expanduser().resolve()
    try:
        if not (folder / "SKILL.md").is_file():
            raise Refused(f"there is no SKILL.md in {shown(folder)}")
        if out.is_relative_to(folder):
            raise Refused(f"--out {shown(out)} is inside the skill folder, so the zip would ship in the next zip")
        files = members(folder)
        sources = {rel: (folder / rel).read_bytes() for rel in files}
        try:
            text = sources[PurePosixPath("SKILL.md")].decode("utf-8")
        except UnicodeDecodeError:
            raise Refused("SKILL.md is not valid UTF-8") from None
        name, version = check(folder, text)
        bench = folder_sha256(folder)
        if args.standard:
            raw = standard_skill(folder)
            check(folder, raw.decode())
            files = [PurePosixPath("SKILL.md")]
            sources = {files[0]: raw}
            bench = files_sha256({"SKILL.md": raw})
        out.mkdir(parents=True, exist_ok=True)
        suffix = "-standard" if args.standard else ""
        target = out / f"{name}-{version}{suffix}.zip"
        part = target.with_name(target.name + ".part")
        try:
            build(part, name, sources)
            verify(part, name, folder, files, bench, standard=args.standard)
            before = sha256(target) if target.is_file() else None
            os.replace(part, target)
        finally:
            part.unlink(missing_ok=True)
    except Refused as refusal:
        print(f"package_skill: can't package {shown(folder)}:", *(f"  - {p}" for p in refusal.args),
              sep="\n", file=sys.stderr)
        return 1
    except OSError as error:
        print(f"package_skill: {error}", file=sys.stderr)
        return 1
    digest = sha256(target)
    if before and before != digest:
        print(f"package_skill: note: replaced an earlier {target.name} that had different bytes. If that one was "
              "released, bump metadata.version: one version should name one set of files.", file=sys.stderr)
    print(f"version: {version}", f"files: {', '.join(f'{name}/{rel}' for rel in files)}",
          f"zip: {shown(target)}", f"zip sha256: {digest}", sep="\n")
    identity = "extracted standard folder" if args.standard else f"skill:{shown(folder)}"
    print(f"bench skill hash (matches experiments' sha256 for {identity}): {bench}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
