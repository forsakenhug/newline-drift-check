# EnvDoctor file-ending parity

A CLI regression harness for [EnvDoctor #58](https://github.com/Wareeday/envdoctor/issues/58). Pass a trusted EnvDoctor source file to the script, using a disposable Python environment with EnvDoctor's runtime dependency (`python-dotenv`) already available:

    python examples/envdoctor-newlines/check.py /path/to/envdoctor.py --scratch /path/to/workspace

The harness runs 21 synthetic CLI cases: exit 0 for valid settings, exit 1 for an invalid port, and exit 2 for a config error; each is checked under seven file-ending combinations. It checks JSON content and error placement, not just equal exit codes. It writes only generated sample files, runs the child with a minimal environment and does not read your project's existing `.env`. This is not a sandbox; run only source you trust.

Files are written as raw bytes, so text-mode translation in the test setup cannot hide which newline style reached the program. The variants change all three inputs together or vary the template, environment file, and TOML independently. The harness does not modify EnvDoctor.

Verified on Windows with EnvDoctor 5bab739408b1dc5c9ea50bf028d3ecab93f05623, Python 3.14.10 and python-dotenv 1.2.4. The four harness self-tests can be run with python examples/envdoctor-newlines/test_check.py.
