"""Print a licensed corpus's layout without its content (specs/writing/step-2.13.md, T1).

Run it on the machine that holds the corpus, then paste its output into the chat. It prints, for
each file: its path, size and line count; for a CSV or TSV file, the header row; for a JSON or
JSONL file, the key names and value types of the first record. It never prints a value, a
sentence or an essay: pasting corpus text into a chat sends it to a model provider, which the
corpus licence does not allow.

    python3 scripts/corpus_layout.py /path/to/the/corpus

Python 3.9 or newer, standard library only.
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path
from typing import Any


def _shape(value: Any, depth: int = 0) -> Any:
    """The type of a JSON value, with the keys of an object kept and every value dropped."""
    if isinstance(value, dict):
        if depth >= 3:
            return "object"
        return {str(k): _shape(v, depth + 1) for k, v in value.items()}
    if isinstance(value, list):
        return [_shape(value[0], depth + 1)] if value else []
    if isinstance(value, bool):
        return "bool"
    if isinstance(value, (int, float)):
        return "number"
    if value is None:
        return "null"
    return "string"


def _lines(path: Path) -> int:
    with path.open("rb") as handle:
        return sum(1 for _ in handle)


def describe(path: Path) -> list[str]:
    out = [f"{path.stat().st_size:>12}  {_lines(path):>8} lines"]
    suffix = path.suffix.lower()
    try:
        if suffix in {".csv", ".tsv"}:
            with path.open(encoding="utf-8", newline="") as handle:
                header = next(csv.reader(handle, delimiter="\t" if suffix == ".tsv" else ","), [])
            # A file without a header row starts with data: show only names that look like names.
            if all(len(h) <= 40 and h.count(" ") <= 3 for h in header):
                out.append("    header: " + " | ".join(header))
            else:
                out.append(f"    {len(header)} columns; the first row looks like data, not shown")
        elif suffix in {".jsonl", ".ndjson"}:
            with path.open(encoding="utf-8") as handle:
                first = next((line for line in handle if line.strip()), "")
            if first:
                out.append("    first record shape: " + json.dumps(_shape(json.loads(first))))
        elif suffix == ".json":
            with path.open(encoding="utf-8") as handle:
                data = json.load(handle)
            if isinstance(data, list):
                shape = [_shape(data[0])] if data else []
                out.append(f"    a list of {len(data)}; first item shape: " + json.dumps(shape))
            else:
                out.append("    shape: " + json.dumps(_shape(data)))
    except (UnicodeDecodeError, json.JSONDecodeError, csv.Error) as exc:
        out.append(f"    (not read: {type(exc).__name__})")
    return out


def main(argv: list[str]) -> int:
    if len(argv) != 2 or not Path(argv[1]).is_dir():
        print(__doc__)
        return 2
    root = Path(argv[1])
    files = sorted(p for p in root.rglob("*") if p.is_file())
    print(f"{len(files)} files under {root.name}/  (size in bytes, line count)")
    for path in files:
        rows = describe(path)
        print(f"{rows[0]}  {path.relative_to(root)}")
        for row in rows[1:]:
            print(row)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
