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

    def test_appended_markdown_requires_blank_line_after_old_block(self):
        for nl in (b"\n", b"\r\n", b"\r"):
            with self.subTest(nl=nl):
                old = nl.join((b"# Criteria", b"", b"\x60\x60\x60gherkin", b"Given sample A", b"\x60\x60\x60"))
                block = b"## Test 2" + nl
                for gap, expected in ((b"", 1), (nl, 1), (nl * 2, 0), (nl + b" \t" + nl, 0)):
                    result = self.compare(old, old + gap + block, "--append-block")
                    self.assertEqual(result.returncode, expected, result.stdout)
                    if expected:
                        self.assertIn("No blank line", result.stdout)

    def test_existing_blank_line_counts_toward_append_separator(self):
        old = b"text\r\n\r\n"
        self.assertEqual(self.compare(old, old + b"# Heading", "--append-block").returncode, 0)

    def test_crlf_split_at_join_counts_as_one_break(self):
        old = b"text\r"
        self.assertEqual(self.compare(old, old + b"\n# Heading", "--append-block").returncode, 1)
        self.assertEqual(self.compare(old, old + b"\n\r\n# Heading", "--append-block").returncode, 0)

    def test_appended_block_does_not_allow_rewriting_old_bytes(self):
        result = self.compare(b"old", b"rewritten\n\n# Heading", "--append-block")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Original bytes were changed", result.stdout)

    def test_append_mode_rejects_whitespace_only_additions(self):
        result = self.compare(b"old", b"old\n\n \t", "--append-block")
        self.assertEqual(result.returncode, 1)
        self.assertIn("No new block content", result.stdout)

    def test_append_to_empty_bom_or_blank_file_needs_no_separator(self):
        for old in (b"", b"\xef\xbb\xbf", b"  \r\n"):
            with self.subTest(old=old):
                self.assertEqual(self.compare(old, old + b"# Start", "--append-block").returncode, 0)
        self.assertEqual(self.compare(b"", b"\xef\xbb\xbf", "--append-block").returncode, 1)

    def test_append_mode_validates_utf8_and_excludes_drift_flags(self):
        self.assertEqual(self.compare(b"old", b"old\n\n\xff", "--append-block").returncode, 2)
        result = self.compare(b"old", b"old\n\nfoo", "--append-block", "--sequence")
        self.assertEqual(result.returncode, 2)
        self.assertIn("cannot be combined", result.stderr)


if __name__ == "__main__":
    unittest.main()
