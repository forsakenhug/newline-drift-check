# KIM-1 line-ending capture under sim65

This example exercises the read and write routines discussed in [cc65 #3093](https://github.com/cc65/cc65/issues/3093). It runs the upstream assembly under sim65 with in-memory stubs for the ROM's character input and output. It does not emulate the ROM, UART, parity, timing, or the whole terminal. The expected CRLF-on-write and LF-on-read fixtures are one possible contract, not a statement that the KIM-1 runtime should choose it.

Tested with the cc65 Windows snapshot at [568b49d](https://github.com/cc65/cc65/tree/568b49d4794efd9e65b376452a2ea2883dde4363). In a scratch directory, copy the harness files from here plus the unmodified upstream [read.s](https://github.com/cc65/cc65/blob/568b49d4794efd9e65b376452a2ea2883dde4363/libsrc/kim1/read.s) and [write.s](https://github.com/cc65/cc65/blob/568b49d4794efd9e65b376452a2ea2883dde4363/libsrc/kim1/write.s). The harness uses local include symbols for the stubs and renames the two entry points so the simulator's own stdout continues to work. With the cc65 toolchain available:

    cl65 -t sim6502 --asm-include-dir . -o tty_probe.bin tty_probe.c kim_read.s kim_write.s rom_stubs.s
    python verify_capture.py sim65 tty_probe.bin /path/to/newline_drift_check.py

The captured input conversion is `48 65 6c 6c 6f 0a 0a` for `Hello\r\n`. The output for `Hello\n` is `48 65 6c 6c 6f 0a 0d`. The checker rejects both against the above contract (extra LF #2 on read; LF in place of CRLF on write) and accepts matching controls. No physical KIM-1 was used.
