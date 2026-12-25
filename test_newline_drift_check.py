import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CLI = Path(__file__).with_name("newline_drift_check.py")


class Contract(unittest.TestCase):
    def compare(self, before, after, *options):
        with tempfile.TemporaryDirectory() as tmp:
            files = [Path(tmp) / name for name in ("before.json", "after.json")]
            files[0].write_bytes(before)
            files[1].write_bytes(after)
            return subprocess.run([sys.executable, str(CLI), *options, *map(str, files)],
                                  capture_output=True, text=True)

    def test_tool_manifest_rewrite(self):
        def manifest(version):
            return json.dumps({"version": 1, "tools": {"synthetic.tool": {
                "version": version, "commands": ["synthetic"]}}}, indent=2).encode()
        result = self.compare(manifest("1.0") + b"\n", manifest("1.1").replace(b"\n", b"\r\n"))
        self.assertEqual(result.returncode, 1)
        self.assertIn("before: LF; final newline: LF", result.stdout)
        self.assertIn("after: CRLF; final newline: none", result.stdout)
        self.assertEqual(self.compare(manifest("1.0") + b"\n",
                                      manifest("1.1") + b"\n").returncode, 0)

    def test_lost_final_lf(self):
        self.assertEqual(self.compare(b"{\n}\n", b"{\n}").returncode, 1)

    def test_stable_crlf(self):
        self.assertEqual(self.compare(b"a\r\nb\r\n", b"a\r\nc\r\n").returncode, 0)

    def test_no_final_newline(self):
        self.assertEqual(self.compare(b"{\n}", b"{\n  1\n}").returncode, 0)

    def test_mixed_to_uniform(self):
        self.assertEqual(self.compare(b"a\r\nb\n", b"a\nb\n").returncode, 1)

    def test_stable_mixed_warns(self):
        result = self.compare(b"a\r\nb\n", b"1\r\n2\n")
        self.assertEqual(result.returncode, 0)
        self.assertIn("order is not compared", result.stdout)

    def test_sequence_detects_reordered_mixed_endings_with_same_final_style(self):
        before, after = b"a\r\nb\rc\n", b"a\rb\r\nc\n"
        self.assertEqual(self.compare(before, after).returncode, 0)
        result = self.compare(before, after, "--sequence")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Line ending #1: CRLF -> CR", result.stdout)

    def test_sequence_detects_duplicated_lf(self):
        result = self.compare(b"hello\n", b"hello\n\n", "--sequence")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Line ending #2: none -> LF", result.stdout)
        reverse = self.compare(b"hello\n\n", b"hello\n", "--sequence")
        self.assertIn("Line ending #2: LF -> none", reverse.stdout)

    def test_sequence_distinguishes_crlf_from_lf_then_cr(self):
        result = self.compare(b"hello\r\n", b"hello\n\r", "--sequence")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Line ending #1: CRLF -> LF", result.stdout)

    def test_sequence_ignores_text_changes_and_removes_default_warning(self):
        result = self.compare(b"a\r\nb\r", b"text\r\nmore\r", "--sequence")
        self.assertEqual(result.returncode, 0)
        self.assertNotIn("order is not compared", result.stdout)

    def test_non_utf8(self):
        self.assertEqual(self.compare(b"\xff", b"a").returncode, 2)

    def test_no_line_endings(self):
        self.assertEqual(self.compare(b"a", b"b").returncode, 0)

    def test_leading_lines_removed_but_style_stays(self):
        for nl in (b"\n", b"\r\n", b"\r"):
            with self.subTest(nl=nl):
                before, after = nl * 2 + b"{" + nl + b"}", b"{" + nl + b"}"
                self.assertEqual(self.compare(before, after).returncode, 0)
                result = self.compare(before, after, "--leading-blank-lines")
                self.assertEqual(result.returncode, 1)
                self.assertIn("Leading blank lines: 2 -> 0", result.stdout)

    def test_bom_and_indentation_do_not_count_as_a_line(self):
        result = self.compare(b"\xef\xbb\xbf \t\r\n{\r\n}", b"\r\n  {\r\n}",
                              "--leading-blank-lines")
        self.assertEqual(result.returncode, 0)
        self.assertIn("Leading blank lines: 1 -> 1", result.stdout)

    def test_added_leading_blank_line(self):
        result = self.compare(b"a\nb", b"\na\nb", "--leading-blank-lines")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Leading blank lines: 0 -> 1", result.stdout)


if __name__ == "__main__":
    unittest.main()
