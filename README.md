# QNXScope

**A host-side real-time readiness analyzer for QNX 8.0 projects.**
Point it at a QNX codebase and it finds the anti-patterns that break
determinism on a real-time OS — before they become missed deadlines on target.

Built for the QNX Global Hackathon (Developer Tooling & Host Tools category).
QNXScope is a host tool (Windows/macOS/Linux, Python 3.10+, zero dependencies)
that analyzes software targeting **QNX 8.0 (QNX Everywhere / SDP 8.0)**.

## Why

QNX guarantees not just that code runs, but exactly when. Yet the most common
ways newcomers break that guarantee are invisible to a normal compiler:

- `MsgSend()` with no `TimerTimeout` — one dead server hangs the client forever
- `malloc()`/`free()` inside a periodic control loop — unbounded heap latency
- a default mutex with no priority inheritance — unbounded priority inversion
- `usleep()` for period timing — the period drifts with execution time
- `printf()` on target — blocks on the console, bypasses `slog2`
- control threads created with no `SCHED_FIFO` priority
- application pulses in the kernel-reserved code range

QNXScope encodes these QNX-specific rules, scores the project 0–100, and for
every finding explains *why* it hurts determinism and *how* to fix it with the
idiomatic QNX API.

## Quick start

```bash
git clone <this-repo> && cd qnxscope
python3 -m qnxscope examples/vulnerable-robot   # flawed demo project
python3 -m qnxscope examples/fixed-robot        # same controller, fixed
python3 -m qnxscope path/to/your-qnx-project --html report.html
python3 -m qnxscope path/to/your-qnx-project --fail-under 80   # CI gate
python3 -m qnxscope path/to/your-qnx-project --json
```

Example output (abridged):

```
QNXScope — real-time readiness for QNX 8.0
Scanned : 2 source/build files
Score   : 19/100  (grade F)
QNX evidence found: Neutrino headers, qcc compiler invocation

✘ [CRITICAL] QNX001 Blocking MsgSend without timeout
    robot.c:16  MsgSend(coid, sample, sizeof(double) * 64, NULL, 0);
    Why: MsgSend blocks until the server replies...
    Fix: Arm TimerTimeout(CLOCK_MONOTONIC, _NTO_TIMEOUT_SEND|_NTO_TIMEOUT_REPLY, ...)
```

The bundled `examples/fixed-robot` is the same controller rewritten with
`TimerTimeout`, a pre-allocated pool, `slog2f`, `TIMER_ABSTIME` periodic
wakeups, `PTHREAD_PRIO_INHERIT`, and an explicit `SCHED_FIFO` priority —
it scores 100/100.

## How it connects to QNX 8.0

- Rules are QNX-specific: Neutrino IPC (`MsgSend`, `MsgReceivePulse`,
  `ChannelCreate`, `ConnectAttach`), `TimerTimeout`, pulse-code ranges,
  `slog2`, and QNX priority inheritance.
- It detects QNX project evidence in the tree: `qcc` invocations, `mkifs`,
  Neutrino headers, `nto-aarch64le`/`nto-x86_64` target triplets,
  `QNX_HOST`/`QNX_TARGET`, and IFS buildfiles.
- The example target code builds with QNX SDP 8.0:
  `qcc -Vgcc_ntoaarch64le -O2 -Wall -o robot robot.c`
  (aarch64le — Raspberry Pi 5 or QEMU; see each example's Makefile).
  QNX version: **8.0 (QNX Everywhere)**. Target: **QEMU / Raspberry Pi 5
  (aarch64le)**. Toolchain: **QNX SDP 8.0 `qcc`** for target code;
  **Python 3.10+ (stdlib only)** for the host tool.

## Rules

| ID | Severity | Check |
|----|----------|-------|
| QNX001 | critical | `MsgSend` without a preceding `TimerTimeout` |
| QNX002 | critical | heap allocation/free in target code |
| QNX003 | warning | `printf`-family logging instead of `slog2` |
| QNX004 | warning | `sleep`/`usleep` periodic timing (drift) |
| QNX005 | critical | mutex without `PTHREAD_PRIO_INHERIT` |
| QNX006 | warning | empty busy-wait loop |
| QNX007 | warning | `pthread_create` with no `SCHED_FIFO` anywhere |
| QNX008 | info | `system()`/`popen()` shell spawn on target |
| QNX009 | warning | pulse code in kernel-reserved range |
| QNX010 | info | TODO/FIXME markers |

It also reports good practice it finds (armed timeouts, priority inheritance,
absolute-time wakeups, slog2, channel/pulse IPC, SCHED_FIFO).

## Tests

```bash
python3 tests/test_qnxscope.py
```

## Roadmap

- Parse `.kev`/tracelogger captures and correlate findings with measured jitter
- `pidin`/`sloginfo` output ingestion from a live QEMU target over serial
- SARIF output for GitHub code scanning; VS Code extension

## AI disclosure

This project was built with AI assistance (code generation and drafting)
under the author's direction; all code was reviewed and tested by the author
before submission. The tool itself makes no network calls and uses no AI at
runtime.

## License

MIT — see [LICENSE](LICENSE).
