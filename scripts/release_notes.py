#!/usr/bin/env python3
"""Validate release metadata and extract GitHub Release notes from README.md.

Usage (from the repository root):

    python3 scripts/release_notes.py --tag v1.3.0 --notes-out notes.md
    python3 scripts/release_notes.py --version 1.3.0

Checks:
- The tag/version is ``vMAJOR.MINOR.PATCH`` (a tag must keep its leading ``v``).
- ``manifest.json`` version matches the tag without the leading ``v``.
- ``README.md`` has a non-empty ``## What's new in <version>`` section.

The extracted section, plus the install command, is written to ``--notes-out``
or stdout. Exits non-zero with a clear message when any check fails.
"""
import argparse
import json
import re
import sys

SEMVER_RE = re.compile(r"^v?(\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?)$")
INSTALL_COMMAND = (
    "omarchy plugin add "
    "https://github.com/lucasthalesmaxi-hub/omarchy-power-menu.git --enable"
)


class ReleaseError(Exception):
    pass


def normalize_version(value):
    text = (value or "").strip()
    match = SEMVER_RE.match(text)
    if not match:
        raise ReleaseError(
            "invalid release version/tag %r: expected vMAJOR.MINOR.PATCH" % (value,)
        )
    return match.group(1)


def manifest_version(path):
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, json.JSONDecodeError) as exc:
        raise ReleaseError("cannot read %s: %s" % (path, exc)) from exc
    version = data.get("version") if isinstance(data, dict) else None
    if not isinstance(version, str) or not version.strip():
        raise ReleaseError("%s has no version string" % path)
    return version.strip()


def readme_section(readme, version):
    lines = readme.splitlines()
    heading = "## What's new in %s" % version
    start = None
    for index, line in enumerate(lines):
        if line.rstrip() == heading:
            start = index + 1
            break
    if start is None:
        raise ReleaseError("README.md is missing a '%s' section" % heading)
    end = len(lines)
    for index in range(start, len(lines)):
        if lines[index].startswith("## "):
            end = index
            break
    body = "\n".join(lines[start:end]).strip()
    if not body:
        raise ReleaseError("README.md section '%s' is empty" % heading)
    return body


def release_notes(readme, version):
    return "%s\n\nInstall: `%s`\n" % (readme_section(readme, version), INSTALL_COMMAND)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Validate release metadata and extract README release notes."
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--tag", help="git tag to publish, e.g. v1.3.0")
    group.add_argument("--version", help="manifest version to check, e.g. 1.3.0")
    parser.add_argument("--manifest", default="manifest.json")
    parser.add_argument("--readme", default="README.md")
    parser.add_argument(
        "--notes-out", help="write release notes to this file instead of stdout"
    )
    args = parser.parse_args(argv)

    try:
        if args.tag is not None:
            if not args.tag.strip().startswith("v"):
                raise ReleaseError("release tag must start with 'v': %r" % args.tag)
            version = normalize_version(args.tag)
        else:
            version = normalize_version(args.version)
        current = manifest_version(args.manifest)
        if current != version:
            raise ReleaseError(
                "tag/version %s does not match manifest.json version %s"
                % (version, current)
            )
        try:
            with open(args.readme, encoding="utf-8") as handle:
                readme = handle.read()
        except OSError as exc:
            raise ReleaseError("cannot read %s: %s" % (args.readme, exc)) from exc
        notes = release_notes(readme, version)
    except ReleaseError as exc:
        print("release_notes: %s" % exc, file=sys.stderr)
        return 1

    if args.notes_out:
        with open(args.notes_out, "w", encoding="utf-8") as handle:
            handle.write(notes)
    else:
        sys.stdout.write(notes)
    return 0


if __name__ == "__main__":
    sys.exit(main())
