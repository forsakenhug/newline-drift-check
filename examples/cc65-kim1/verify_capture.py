from pathlib import Path
import subprocess
import sys

sim, program, cli = sys.argv[1:]
result = subprocess.run([sim, program], check=True, capture_output=True, text=True)
captures = list(map(bytes.fromhex, result.stdout.splitlines()))
assert captures == [b"Hello\n\n", b"Hello\n\r"], captures
qa = Path(__file__).parent
for name, expected, actual in zip(("read", "write"), (b"Hello\n", b"Hello\r\n"), captures):
    want = qa / f"{name}-expected.txt"
    got = qa / f"{name}-capture.txt"
    positive = qa / f"{name}-matching.txt"
    want.write_bytes(expected)
    got.write_bytes(actual)
    positive.write_bytes(expected)
    cmd = [sys.executable, cli, "--sequence", str(want)]
    failing = subprocess.run([*cmd, str(got)], capture_output=True, text=True)
    passing = subprocess.run([*cmd, str(positive)], capture_output=True, text=True)
    print(f"{name}: expected {expected.hex(' ')} vs simulated {actual.hex(' ')}")
    print(failing.stdout, end="")
    assert failing.returncode == 1, failing.stderr
    assert passing.returncode == 0, passing.stderr
print("KIM1_SOURCE_CAPTURE_OK")
