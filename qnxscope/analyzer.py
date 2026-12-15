"""Static analysis of a QNX 8.0 project tree (host-side, stdlib only)."""
import os
import re
from dataclasses import dataclass, field, asdict

from .rules import RULES, GOOD_PATTERNS

SOURCE_EXTS = {".c", ".cc", ".cpp", ".cxx", ".h", ".hh", ".hpp"}
BUILD_NAMES = {"Makefile", "makefile", "common.mk", "qnx.mk"}
SEVERITY_WEIGHT = {"critical": 15, "warning": 7, "info": 2}
QNX_MARKERS = [
    ("qcc compiler invocation", r"\bqcc\b"),
    ("mkifs image build", r"\bmkifs\b"),
    ("Neutrino headers", r"#include\s*<(sys/neutrino|sys/dispatch|sys/slog2|pthread)\.h>"),
    ("QNX target triplet", r"nto-(aarch64le|x86_64|armle-v7)"),
    ("QNX_HOST / QNX_TARGET env", r"QNX_(HOST|TARGET)"),
    ("IFS buildfile section", r"\[virtual=|buildfile|\.build\b"),
]


@dataclass
class Finding:
    rule: str
    severity: str
    title: str
    file: str
    line: int
    snippet: str
    why: str
    fix: str


@dataclass
class Report:
    root: str
    files_scanned: int = 0
    findings: list = field(default_factory=list)
    positives: list = field(default_factory=list)
    qnx_evidence: list = field(default_factory=list)

    @property
    def score(self) -> int:
        penalty = sum(SEVERITY_WEIGHT[f.severity] for f in self.findings)
        return max(0, 100 - penalty)

    @property
    def grade(self) -> str:
        s = self.score
        return "A" if s >= 90 else "B" if s >= 75 else "C" if s >= 55 else "D" if s >= 35 else "F"

    def to_dict(self):
        return {
            "root": self.root,
            "files_scanned": self.files_scanned,
            "score": self.score,
            "grade": self.grade,
            "qnx_evidence": self.qnx_evidence,
            "positives": self.positives,
            "findings": [asdict(f) for f in self.findings],
        }


def _iter_files(root):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in {".git", "__pycache__", "node_modules"}]
        for name in sorted(filenames):
            path = os.path.join(dirpath, name)
            ext = os.path.splitext(name)[1].lower()
            if ext in SOURCE_EXTS or name in BUILD_NAMES or name.endswith(".build"):
                yield path


def analyze(root: str) -> Report:
    report = Report(root=os.path.abspath(root))
    compiled = [(r, re.compile(r.pattern)) for r in RULES]
    good = [(label, re.compile(p)) for label, p in GOOD_PATTERNS]
    markers = [(label, re.compile(p)) for label, p in QNX_MARKERS]
    seen_good, seen_marker = set(), set()
    has_sched_fifo = False
    pthread_create_sites = []

    for path in _iter_files(root):
        rel = os.path.relpath(path, root)
        try:
            lines = open(path, encoding="utf-8", errors="replace").read().splitlines()
        except OSError:
            continue
        report.files_scanned += 1
        is_source = os.path.splitext(path)[1].lower() in SOURCE_EXTS
        for lineno, line in enumerate(lines, 1):
            code = line.split("//")[0]  # ignore trailing comments
            for label, rx in markers:
                if rx.search(line):
                    seen_marker.add(label)
            if not is_source:
                continue
            for label, rx in good:
                if rx.search(code):
                    seen_good.add(label)
            if "SCHED_FIFO" in code:
                has_sched_fifo = True
            for rule, rx in compiled:
                m = rx.search(code)
                if not m:
                    continue
                if rule.id == "QNX007":  # judged project-wide, below
                    pthread_create_sites.append((rel, lineno, line.strip()))
                    continue
                if rule.id == "QNX009" and int(m.group(1)) >= 0:
                    continue  # application pulse code, fine
                if rule.id == "QNX001" and "TimerTimeout" in "\n".join(lines[max(0, lineno - 6):lineno]):
                    continue  # timeout armed just above the send
                report.findings.append(Finding(
                    rule.id, rule.severity, rule.title, rel, lineno,
                    line.strip()[:120], rule.why, rule.fix))

    if pthread_create_sites and not has_sched_fifo:
        rel, lineno, snippet = pthread_create_sites[0]
        rule = next(r for r in RULES if r.id == "QNX007")
        report.findings.append(Finding(rule.id, rule.severity, rule.title,
                                       rel, lineno, snippet, rule.why, rule.fix))

    report.positives = sorted(seen_good)
    report.qnx_evidence = sorted(seen_marker)
    order = {"critical": 0, "warning": 1, "info": 2}
    report.findings.sort(key=lambda f: (order[f.severity], f.file, f.line))
    return report
