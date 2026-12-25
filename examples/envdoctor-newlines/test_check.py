# Self-check against the actual CLI entry point, without EnvDoctor dependencies.
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

CHECK = Path(__file__).with_name("check.py")
DOUBLE = """
import json
from pathlib import Path
import sys
style = Path(".env.example").read_bytes()
if {mutation}:
    sys.exit(0)
if b"madeup" in Path("envdoctor.toml").read_bytes():
    print("configuration: PORT requires a known type", file=sys.stderr)
    sys.exit(2)
bad = b"invalid" in Path(".env").read_bytes()
print(json.dumps(dict(PORT="expected a port from 1 to 65535" if bad else "OK", DEBUG="OK")))
sys.exit(int(bad))
"""


class TestHarness(unittest.TestCase):
    def check(self, mutation):
        with TemporaryDirectory(dir=Path.cwd()) as tmp:
            fake = Path(tmp) / "fake.py"
            fake.write_text(DOUBLE.format(mutation=mutation), encoding="utf-8")
            return subprocess.run([sys.executable, str(CHECK), str(fake), "--scratch", tmp],
                                  capture_output=True, text=True)

    def test_pass(self):
        result = self.check("False")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("21 EnvDoctor CLI cases", result.stdout)

    def test_lf_only_is_not_a_pass(self):
        result = self.check(r'b"\r\n" in style')
        self.assertEqual(result.returncode, 1)
        self.assertIn("FAIL", result.stderr)

    def test_missing_final_line_break_is_not_a_pass(self):
        result = self.check(r'not style.endswith(b"\n")')
        self.assertEqual(result.returncode, 1)
        self.assertIn("FAIL", result.stderr)

    def test_identical_but_wrong_status_is_not_a_pass(self):
        result = self.check("True")
        self.assertEqual(result.returncode, 1)
        self.assertIn("FAIL", result.stderr)


if __name__ == "__main__":
    unittest.main()
