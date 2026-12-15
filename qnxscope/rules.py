"""Rule definitions: QNX 8.0 real-time anti-patterns.

Each rule maps a regex over C/C++ source to a finding with a concrete fix.
Rules encode QNX-specific knowledge: Neutrino IPC (MsgSend/MsgReceivePulse),
pulse handling, priority inheritance, slog2 logging, and blocking calls that
break determinism on a real-time OS.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Rule:
    id: str
    severity: str  # critical | warning | info
    title: str
    pattern: str
    why: str
    fix: str


RULES = [
    Rule("QNX001", "critical", "Blocking MsgSend without timeout",
         r"\bMsgSend\s*\(",
         "MsgSend blocks until the server replies. If the server dies or "
         "stalls, the client thread blocks forever and misses its deadline.",
         "Arm TimerTimeout(CLOCK_MONOTONIC, _NTO_TIMEOUT_SEND|_NTO_TIMEOUT_REPLY, ...) "
         "before MsgSend, or use MsgSendPulse for fire-and-forget notifications."),
    Rule("QNX002", "critical", "Dynamic allocation in a real-time path",
         r"\b(malloc|calloc|realloc|free|new)\b",
         "Heap allocation takes a lock and has unbounded latency; in a "
         "periodic control loop or ISR-adjacent thread it destroys jitter budgets.",
         "Pre-allocate pools at startup (e.g. a fixed-block pool) and reuse buffers."),
    Rule("QNX003", "warning", "printf-family logging in target code",
         r"\b(printf|fprintf|puts)\s*\(",
         "printf blocks on the console/pty and serializes threads; on QNX it "
         "also bypasses the system logger, so logs vanish on target reboot.",
         "Use slog2 (slog2f) with a registered buffer set, or write to a "
         "lock-free ring drained by a low-priority logger thread."),
    Rule("QNX004", "warning", "sleep()/usleep() used for periodic timing",
         r"\b(sleep|usleep)\s*\(",
         "sleep is relative: loop period = work + sleep, so the period drifts "
         "with execution time. Periodic RT threads need absolute wakeups.",
         "Use clock_nanosleep(CLOCK_MONOTONIC, TIMER_ABSTIME, &next, NULL) and "
         "advance `next` by the fixed period each iteration."),
    Rule("QNX005", "critical", "Mutex without priority inheritance",
         r"PTHREAD_MUTEX_INITIALIZER|pthread_mutex_init\s*\(\s*&?\w+\s*,\s*NULL\s*\)",
         "A default mutex allows unbounded priority inversion: a low-priority "
         "holder can block a high-priority thread while medium threads run.",
         "Set PTHREAD_PRIO_INHERIT via pthread_mutexattr_setprotocol() before "
         "pthread_mutex_init(). QNX supports priority inheritance natively."),
    Rule("QNX006", "warning", "Busy-wait loop burns a core",
         r"while\s*\(\s*1\s*\)\s*\{\s*\}|for\s*\(\s*;;\s*\)\s*\{\s*\}",
         "An empty spin loop starves lower-priority threads and wastes power; "
         "on QNX, blocking on a pulse/channel is nearly free.",
         "Block in MsgReceivePulse() / pthread_cond_wait() / sem_wait() instead of spinning."),
    Rule("QNX007", "warning", "No SCHED_FIFO priority for a control thread",
         r"pthread_create\s*\(",
         "Threads created with default attributes inherit SCHED_OTHER-like "
         "behaviour; a control thread must declare its real-time priority.",
         "Set sched_param + PTHREAD_EXPLICIT_SCHED and SCHED_FIFO via "
         "pthread_attr_setschedpolicy()/setschedparam() before pthread_create()."),
    Rule("QNX008", "info", "system()/popen() spawns a shell on target",
         r"\b(system|popen)\s*\(",
         "Spawning /bin/sh on a QNX target is slow, non-deterministic, and "
         "usually impossible in a minimal IFS image without a shell.",
         "Use posix_spawn() with an explicit path, or do the work in-process."),
    Rule("QNX009", "warning", "Pulse code in reserved range",
         r"MsgSendPulse\s*\([^,]+,[^,]+,[^,]+,\s*(-?\d+)",
         "Pulse codes below _PULSE_CODE_MINAVAIL (0) are reserved by QNX; "
         "using them collides with kernel pulses (timer, disconnect, etc.).",
         "Use pulse codes >= _PULSE_CODE_MINAVAIL for application pulses."),
    Rule("QNX010", "info", "TODO/FIXME left in shipped code",
         r"\b(TODO|FIXME|XXX)\b",
         "Unfinished work markers in a safety-relevant codebase need tracking.",
         "Resolve it or link a ticket before release."),
]

# Patterns that, when present, show good QNX practice (reported as positives).
GOOD_PATTERNS = [
    ("TimerTimeout armed before blocking IPC", r"TimerTimeout\s*\("),
    ("Priority inheritance configured", r"PTHREAD_PRIO_INHERIT"),
    ("Absolute-time periodic wakeup", r"TIMER_ABSTIME"),
    ("slog2 structured logging", r"slog2f?\s*\("),
    ("Neutrino channel/pulse IPC", r"ChannelCreate|MsgReceivePulse|ConnectAttach"),
    ("SCHED_FIFO real-time scheduling", r"SCHED_FIFO"),
]
