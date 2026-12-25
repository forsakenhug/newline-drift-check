"""Verify EnvDoctor's CLI against synthetic file-ending variants."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

NAMES = (".env.example", ".env", "envdoctor.toml")
TEMPLATE = b"PORT=8000\nDEBUG=false\n"
ENV = b"PORT=8000\nDEBUG=false\n"
CONFIG = b'[types]\nPORT="port"\nDEBUG="boolean"\n'
OK = {"PORT": "OK", "DEBUG": "OK"}
CASES = (
    ("valid", (TEMPLATE, ENV, CONFIG), 0, OK, None),
    ("invalid-port", (TEMPLATE, b"PORT=invalid\nDEBUG=false\n", CONFIG),
     1, {"PORT": "expected a port from 1 to 65535", "DEBUG": "OK"}, None),
    ("unknown-type", (TEMPLATE, ENV, CONFIG.replace(b'"port"', b'"madeup"')),
     2, None, b"configuration: PORT requires"),
)


def variants(files):
    yield "LF", files
    yield "CRLF", tuple(data.replace(b"\n", b"\r\n") for data in files)
    yield "no-final-LF", tuple(data.removesuffix(b"\n") for data in files)

    def crlf_no_final(data):
        return data.removesuffix(b"\n").replace(b"\n", b"\r\n")

    yield "CRLF-no-final", tuple(map(crlf_no_final, files))
    for index, name in enumerate(NAMES):
        changed = list(files)
        changed[index] = crlf_no_final(changed[index])
        yield f"{name}-only", tuple(changed)


def check(command, root):
    # Keep real settings and credentials out of this synthetic parser test.
    env = {key: os.environ[key] for key in ("SYSTEMROOT", "WINDIR") if key in os.environ}
    env.update({"HOME": str(root), "TMP": str(root), "TEMP": str(root)})
    count = 0
    for case, files, expected_code, expected_json, expected_error in CASES:
        for style, contents in variants(files):
            for name, data in zip(NAMES, contents):
                (root / name).write_bytes(data)
            p = subprocess.run([*command, "check", "--json"], cwd=root, env=env,
                               capture_output=True, stdin=subprocess.DEVNULL, timeout=15)
            label = f"{case}/{style}"
            if p.returncode != expected_code:
                raise ValueError(f"{label}: expected exit {expected_code}, got {p.returncode}")
            if expected_error is not None:
                if p.stdout or expected_error not in p.stderr:
                    raise ValueError(f"{label}: expected configuration error on stderr")
            elif p.stderr or json.loads(p.stdout) != expected_json:
                raise ValueError(f"{label}: unexpected JSON report or stderr")
            count += 1
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("envdoctor_source", type=Path, help="path to trusted envdoctor.py")
    parser.add_argument("--scratch", type=Path, default=Path.cwd(),
                        help="existing directory to hold temporary sample files")
    args = parser.parse_args()
    try:
        with TemporaryDirectory(prefix="envdoctor-newlines-", dir=args.scratch.resolve()) as tmp:
            count = check([sys.executable, "-I", "-B", str(args.envdoctor_source.resolve())],
                          Path(tmp))
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    print(f"PASS: {count} EnvDoctor CLI cases")
    return 0


if __name__ == "__main__":
    sys.exit(main())
