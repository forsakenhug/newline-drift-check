# Newline Drift Check

Check whether a formatter, package updater, or generator changed a UTF-8 text file's line-ending style or dropped its final newline even though the content change was expected.

    python newline_drift_check.py before.json after.json
    python newline_drift_check.py --leading-blank-lines before.json after.json
    python newline_drift_check.py --sequence expected.txt captured.txt
    python -m unittest -v

Save the before copy as raw bytes, then run the tool being tested on a separate copy. This checker reads both snapshots as bytes, so Git checkout settings and Python's universal-newline translation cannot mask differences. It reports LF, CRLF, lone CR, and the final newline separately. Mixed files are reported, but the default does not compare individual line endings. It neither rewrites files nor verifies JSON semantics.

The optional flag also compares the number of leading blank lines (empty or containing spaces/tabs). For formatter APIs that promise to preserve line positions, compare the whole-document result with the full-range result: both can share the same newline style and final newline while starting on different lines. This is not a comparison of all token positions.

Use `--sequence` when each record separator matters, such as captured serial output, a protocol transcript, or a formatter expected to keep every newline. The first mismatch reports the one-based separator number and the old and new kinds; `none` means the sequence ended. A CRLF pair counts as one separator; LF followed by CR counts as two. For example, `Hello\n` and `Hello\n\n` have the same style and final character, but the latter adds separator #2. This mode compares separator order and count, not text or byte offsets. Use a raw capture before any terminal or text-mode newline conversion.

Exit 0 means the selected checks agree, 1 means they differ, and 2 means the inputs could not be compared. No dependencies beyond Python 3.

A synthetic regression test models the LF-to-CRLF rewrite and final newline loss reported in [Buildvana #451](https://github.com/Tenacom/Buildvana/issues/451). The test does not run Buildvana or install a .NET tool.

See [the sim65 capture example](examples/cc65-kim1/) for a CC65 KIM-1 read/write regression and passing controls.
