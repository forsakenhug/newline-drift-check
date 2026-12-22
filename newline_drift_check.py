"""Compare line-ending style and final newline across text file revisions."""
import argparse
import re
import sys
from pathlib import Path

EOL = re.compile(rb"\r\n|\n|\r")
NAMES = {b"\r\n": "CRLF", b"\n": "LF", b"\r": "CR"}


def inspect(data):
    if b"\0" in data:
        raise ValueError("NUL byte found; expected a UTF-8 text file")
    data.decode("utf-8-sig")
    matches = list(EOL.finditer(data))
    return (
        sorted({NAMES[m.group()] for m in matches}),
        NAMES[matches[-1].group()] if matches and matches[-1].end() == len(data) else "none",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    args = parser.parse_args()
    try:
        before, after = (inspect(path.read_bytes()) for path in (args.before, args.after))
    except (OSError, ValueError) as exc:
        print(f"Cannot compare: {exc}", file=sys.stderr)
        return 2
    for label, (styles, final) in zip(("before", "after"), (before, after)):
        print(f"{label}: {', '.join(styles) or 'no line endings'}; final newline: {final}")
    if before != after:
        print("Line-ending style or final newline changed.")
        return 1
    if len(before[0]) > 1:
        print("Both files mix line endings; their order is not compared.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
