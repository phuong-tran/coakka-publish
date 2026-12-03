"""Regression checks for public admission, warm-up stability and table verification."""

import copy
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import Mock


ROOT = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("benchmark_evidence", ROOT / "verify-evidence.py")
evidence = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(evidence)


class EvidenceChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.row = next(row for row in evidence.load_evidence("release-confirmation") if row["admitted"])

    def test_reject_run_at_protective_temperature_limit(self):
        row = copy.deepcopy(self.row)
        row["thermal"].append({"phase": "timed", "temp_mC": 49600,
                               "throttled": "throttled=0x0", "fan_state": 4})
        with self.assertRaisesRegex(ValueError, "thermal admission"):
            evidence.verify_run(row, "release-confirmation")

    def test_reject_wrong_native_image(self):
        row = copy.deepcopy(self.row)
        name, = row["loaded"]["native"]
        row["loaded"]["native"][name] = "0" * 64
        with self.assertRaisesRegex(ValueError, "mapped Core image"):
            evidence.verify_run(row, "release-confirmation")

    def test_reject_disagreement_with_counted_http_responses(self):
        row = copy.deepcopy(self.row)
        row["http_200_total"] -= 1
        with self.assertRaisesRegex(ValueError, "HTTP 200 accounting"):
            evidence.verify_run(row, "release-confirmation")

    def test_reject_latency_drift(self):
        row = copy.deepcopy(self.row)
        row["metrics"]["p99_ms"] += 0.1
        with self.assertRaisesRegex(ValueError, "p99 drift"):
            evidence.verify_run(row, "release-confirmation")

    def test_reject_fabricated_generator_headroom(self):
        row = copy.deepcopy(self.row)
        row["resource_use"]["generator_busy_intervals"][0]["cpu2"] = 90
        with self.assertRaisesRegex(ValueError, "generator headroom"):
            evidence.verify_run(row, "release-confirmation")

    def test_keep_jvm_warmup_failure_excluded(self):
        rows = evidence.load_evidence("jvm")
        qualified, excluded = evidence.qualified_fixtures(rows, "jvm")
        self.assertIn("kotlin-coakka", qualified)
        self.assertEqual({
            "kotlin-jetty", "kotlin-webflux", "kotlin-undertow", "kotlin-vertx",
        }, set(excluded))
        self.assertIn("-28.24%", excluded["kotlin-webflux"])

    def test_reject_hand_edited_table(self):
        page = Mock()
        page.name = "README.md"
        page.read_text.return_value = "| Fixture | Median req/s |\n| --- | --- |\n| Service | 2 |\n"
        with self.assertRaisesRegex(ValueError, "summary table drift"):
            evidence.verify_summary_tables(page, [["Service", "1"]])

    def test_verify_public_report(self):
        self.assertGreater(evidence.verify(ROOT), 0)


if __name__ == "__main__":
    unittest.main()
