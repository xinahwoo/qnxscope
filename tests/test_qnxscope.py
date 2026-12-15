import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from qnxscope.analyzer import analyze

ROOT = os.path.join(os.path.dirname(__file__), "..", "examples")


def test_vulnerable_scores_low():
    r = analyze(os.path.join(ROOT, "vulnerable-robot"))
    ids = {f.rule for f in r.findings}
    assert {"QNX001", "QNX002", "QNX003", "QNX004", "QNX005", "QNX007"} <= ids
    assert r.score < 40
    assert r.qnx_evidence  # qcc / neutrino markers detected


def test_fixed_scores_high():
    r = analyze(os.path.join(ROOT, "fixed-robot"))
    assert r.findings == [], [f.rule for f in r.findings]
    assert r.score == 100
    assert len(r.positives) >= 4


if __name__ == "__main__":
    test_vulnerable_scores_low()
    test_fixed_scores_high()
    print("2 tests passed")
