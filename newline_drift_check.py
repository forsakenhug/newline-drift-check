"""Compare line-ending style and final newline across text file revisions."""
import argparse
import re
import sys
from itertools import zip_longest
from pathlib import Path

EOL = re.compile(rb"\r\n|\n|\r")
LEADING_BLANK = re.compile(rb"(?:[ \t]*(?:\r\n|\n|\r))*")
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


def leading_blank_lines(data):
    data = data.removeprefix(b"\xef\xbb\xbf")
    return len(EOL.findall(LEADING_BLANK.match(data).group()))


def first_sequence_difference(before, after):
    for index, (old, new) in enumerate(zip_longest(EOL.finditer(before), EOL.finditer(after)), 1):
        old_name = NAMES[old.group()] if old is not None else "none"
        new_name = NAMES[new.group()] if new is not None else "none"
        if old_name != new_name:
            return index, old_name, new_name
    return None


def appended_block_problem(before, after):
    # Treat a UTF-8 BOM as metadata, not as the first line of a block.
    bom = b"\xef\xbb\xbf"
    old = before.removeprefix(bom)
    old_content = old.rstrip(b" \t\r\n")
    if not after.startswith(before):
        return "Original bytes were changed; expected an append-only edit."
    tail = after[len(before):]
    if not before:
        tail = tail.removeprefix(bom)
    new_content = tail.lstrip(b" \t\r\n")
    if not new_content:
        return "No new block content was appended."
    if old_content:
        # Measure across the join so a CRLF split over the two inputs counts once.
        join_start = len(before) - (len(old) - len(old_content))
        separator = after[join_start:len(after) - len(new_content)]
        if len(EOL.findall(separator)) < 2:
            return "No blank line separates the original text and appended block."
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("--leading-blank-lines", action="store_true",
                        help="also compare the blank lines before the first content")
    parser.add_argument("--sequence", action="store_true",
                        help="also compare the order and count of individual line endings")
    parser.add_argument("--append-block", action="store_true",
                        help="check that a new block is separated by a blank line")
    args = parser.parse_args()
    if args.append_block and (args.leading_blank_lines or args.sequence):
        parser.error("--append-block cannot be combined with drift comparison flags")
    try:
        snapshots = [path.read_bytes() for path in (args.before, args.after)]
        before, after = map(inspect, snapshots)
    except (OSError, ValueError) as exc:
        print(f"Cannot compare: {exc}", file=sys.stderr)
        return 2
    if args.append_block:
        problem = appended_block_problem(*snapshots)
        print(problem or "Appended block is separated; original bytes preserved.")
        return int(problem is not None)
    for label, (styles, final) in zip(("before", "after"), (before, after)):
        print(f"{label}: {', '.join(styles) or 'no line endings'}; final newline: {final}")
    changed = before != after
    if changed:
        print("Line-ending style or final newline changed.")
    if args.leading_blank_lines:
        old, new = map(leading_blank_lines, snapshots)
        print(f"Leading blank lines: {old} -> {new}")
        changed |= old != new
    if args.sequence:
        difference = first_sequence_difference(*snapshots)
        if difference is not None:
            index, old, new = difference
            print(f"Line ending #{index}: {old} -> {new}")
            changed = True
    if changed:
        return 1
    if len(before[0]) > 1 and not args.sequence:
        print("Both files mix line endings; their order is not compared.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
