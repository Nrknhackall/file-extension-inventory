"""Summarize file counts and byte totals by extension without reading contents."""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path


def extension_for(name: str) -> str:
    suffix = Path(name).suffix.lower()
    return suffix if suffix else "[no extension]"


def inventory(root: Path) -> tuple[dict[str, dict[str, int]], list[str]]:
    totals: dict[str, dict[str, int]] = {}
    errors: list[str] = []
    if root.is_symlink():
        return {}, [f"path is a symbolic link: {root}"]
    if not root.exists():
        return {}, [f"path does not exist: {root}"]
    if not root.is_dir():
        return {}, [f"path is not a directory: {root}"]

    def record_walk_error(exc: OSError) -> None:
        location = exc.filename or root
        errors.append(f"cannot scan directory {location}: {exc.strerror or exc}")

    for current, dirs, files in os.walk(root, followlinks=False, onerror=record_walk_error):
        dirs[:] = sorted(d for d in dirs if not (Path(current) / d).is_symlink())
        for filename in sorted(files):
            path = Path(current) / filename
            try:
                if path.is_symlink() or not path.is_file():
                    continue
                size = path.stat().st_size
            except OSError as exc:
                errors.append(f"cannot stat {path}: {exc}")
                continue
            key = extension_for(filename)
            group = totals.setdefault(key, {"count": 0, "bytes": 0})
            group["count"] += 1
            group["bytes"] += size
    return totals, errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Count files and total bytes by extension; file contents are never read.")
    parser.add_argument("directory", type=Path)
    parser.add_argument("--json", action="store_true", help="print JSON")
    parser.add_argument("--top", type=int, metavar="N", help="show only the N largest groups by bytes")
    args = parser.parse_args(argv)
    if args.top is not None and args.top < 1:
        parser.error("--top must be at least 1")
    groups, errors = inventory(args.directory)
    if args.directory.is_symlink() or not args.directory.exists() or not args.directory.is_dir():
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 2
    ordered = sorted(groups.items(), key=lambda item: (-item[1]["bytes"], item[0]))
    if args.top is not None:
        ordered = ordered[:args.top]
    if args.json:
        print(json.dumps({"directory": str(args.directory), "extensions": dict(ordered), "errors": errors}, ensure_ascii=False, indent=2))
    else:
        print(f"Extension{'':<18} Files     Bytes")
        for ext, values in ordered:
            print(f"{ext:<26} {values['count']:>5} {values['bytes']:>9}")
        print(f"Groups: {len(ordered)}")
        for error in errors:
            print(f"WARNING: {error}", file=sys.stderr)
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
