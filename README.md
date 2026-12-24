# Newline Drift Check

Check whether a formatter, package updater, or generator changed a UTF-8 text file's line-ending style or dropped its final newline even though the content change was expected.

    python newline_drift_check.py before.json after.json
    python newline_drift_check.py --leading-blank-lines before.json after.json
    python -m unittest -v

Save the before copy as raw bytes, then run the tool being tested on a separate copy. This checker reads both snapshots as bytes, so Git checkout settings and Python's universal-newline translation cannot mask differences. It reports LF, CRLF, lone CR, and the final newline separately. Mixed files are reported, but individual line endings and the number of trailing blank lines are not compared. It neither rewrites files nor verifies JSON semantics.

The optional flag also compares the number of leading blank lines (empty or containing spaces/tabs). For formatter APIs that promise to preserve line positions, compare the whole-document result with the full-range result: both can share the same newline style and final newline while starting on different lines. This is not a comparison of all token positions.

Exit 0 means the selected checks agree, 1 means they differ, and 2 means the inputs could not be compared. No dependencies beyond Python 3.

A synthetic regression test models the LF-to-CRLF rewrite and final newline loss reported in [Buildvana #451](https://github.com/Tenacom/Buildvana/issues/451). The test does not run Buildvana or install a .NET tool.
