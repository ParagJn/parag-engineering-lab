"""pytest plugin: auto-generate acceptance_results.csv after each test run."""
import csv
from pathlib import Path


class _CSVReporter:
    def __init__(self):
        self._rows = []

    def pytest_runtest_logreport(self, report):
        if report.when == "call":
            status = "PASS" if report.passed else ("FAIL" if report.failed else "ERROR")
        elif report.when == "setup" and report.outcome == "skipped":
            status = "SKIP"
        else:
            return

        node = report.nodeid
        name = node.split("::")[-1] if "::" in node else node
        api  = _extract_api(name)

        self._rows.append({
            "test_id":    node,
            "test_name":  name,
            "api_rule":   api,
            "status":     status,
            "duration_s": f"{getattr(report, 'duration', 0):.3f}",
            "message":    _short_msg(report) if report.failed else "",
        })

    def pytest_sessionfinish(self, session, exitstatus):
        out = Path(__file__).parent / "acceptance_results.csv"
        fields = ["test_id", "test_name", "api_rule", "status", "duration_s", "message"]
        with open(out, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows(self._rows)
        print(f"\nAcceptance results → {out}")


def _extract_api(name: str) -> str:
    """Pull the API/RUL tag from the test name."""
    import re
    m = re.search(r"(API_\d+|RUL_\d+)", name)
    return m.group(0).replace("_", "-") if m else ""


def _short_msg(report) -> str:
    try:
        lines = str(report.longrepr).splitlines()
        return " | ".join(l.strip() for l in lines[-3:] if l.strip())[:200]
    except Exception:
        return ""


def pytest_configure(config):
    config.pluginmanager.register(_CSVReporter(), "csv_reporter")
