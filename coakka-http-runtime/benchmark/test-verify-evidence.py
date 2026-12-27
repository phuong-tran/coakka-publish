"""Regression checks for public admission, warm-up stability and table verification."""

import copy
import importlib.util
import json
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

    def test_separate_cpp_measurement(self):
        data = json.loads((ROOT / "release-confirmation-evidence-rpi5.json").read_bytes())
        row = evidence.verify_cpp_followup(data)
        self.assertEqual(evidence.format_summary("native-cpp", [row])[1:4],
                         ["155,001.0", "—", "0.647"])
        with self.assertRaisesRegex(ValueError, "three or five"):
            evidence.summary_row("native-cpp", [row])
        with self.assertRaisesRegex(ValueError, "expected fresh native measurement"):
            evidence.verify_run(row, "release-confirmation")

    def test_reject_reused_cpp_measurement(self):
        data = json.loads((ROOT / "release-confirmation-evidence-rpi5.json").read_bytes())
        prior = data["other_series"]["native-cpp"][0]
        data["latest_cpp_run"]["request_log_sha256"] = prior["request_log_sha256"]
        with self.assertRaisesRegex(ValueError, "reused or overlapping"):
            evidence.verify_cpp_followup(data)

    def test_reject_different_cpp_executable(self):
        data = json.loads((ROOT / "release-confirmation-evidence-rpi5.json").read_bytes())
        data["latest_cpp_run"]["loaded"]["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "different fixture"):
            evidence.verify_cpp_followup(data)

    def test_immediate_post_run_temperature(self):
        row = copy.deepcopy(self.row)
        post, = [item for item in row["thermal"] if item["phase"] == "timed-end"]
        post["temp_mC"] = row["thermal_window"]["post_run_mC"] = 50000
        evidence.verify_run(row, "release-confirmation")
        post["temp_mC"] = row["thermal_window"]["post_run_mC"] = 50001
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
        rows = copy.deepcopy(evidence.load_evidence("jvm"))
        control = next(r for r in rows if r["lane"] == "kotlin-coakka"
                       and r["admitted"] and r["warmup_seconds"] == 40)
        control["metrics"]["req_s"] = 1
        qualified, excluded = evidence.qualified_fixtures(rows, "jvm")
        self.assertNotIn("kotlin-coakka", qualified)
        self.assertIn("40 s check", excluded["kotlin-coakka"])

    def test_reject_hand_edited_table(self):
        page = Mock()
        page.name = "README.md"
        page.read_text.return_value = "| Fixture | Median req/s |\n| --- | --- |\n| Service | 2 |\n"
        with self.assertRaisesRegex(ValueError, "summary table drift"):
            evidence.verify_summary_tables(page, [["Service", "1"]])

    def test_mean_equal_windows_and_pooled_latency(self):
        rows = [copy.deepcopy(self.row) for _ in range(5)]
        for row, n in zip(rows, (500, 510, 530, 550, 1000), strict=True):
            row["metrics"].update(req_s=n / 10, requests=n,
                                  latency_us_counts=[[600, n - 12], [1100, 12]])
        self.assertEqual(evidence.pooled_p99(rows), 1.1)
        self.assertEqual(evidence.summary_row("native-c", rows)[1], "53.0")
        self.assertEqual(evidence.average_row("release-confirmation", "native-c", rows)[3], "61.80")

    def test_reject_four_round_comparison(self):
        rows = evidence.load_evidence("release-confirmation")
        incomplete = [r for r in rows if r["lane"] != "bun-coakka" or evidence.round_number(r) != 5]
        with self.assertRaisesRegex(ValueError, "incomplete qualified campaign"):
            evidence.qualified_fixtures(incomplete, "release-confirmation")

    def test_reject_mixed_fifth_image(self):
        rows = copy.deepcopy(evidence.load_evidence("release-confirmation"))
        last = next(r for r in rows if r["lane"] == "bun-coakka"
                    and r["admitted"] and evidence.round_number(r) == 5)
        last["loaded"]["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "mixed loaded identities"):
            evidence.qualified_fixtures(rows, "release-confirmation")

    def test_reject_extra_control(self):
        row = copy.deepcopy(self.row)
        row.update(lane="go-chi", cohort="more-go", attempt="04-go-chi-1", source_attempt="01-go-chi-1")
        with self.assertRaisesRegex(ValueError, "unscheduled extra measurement"):
            evidence.verify_run(row, "framework")

    def test_jvm_thermal_rejection_excludes_receiver_after_retry(self):
        rows = evidence.load_evidence("jvm")
        other = copy.deepcopy(next(r for r in rows if r["lane"] == "kotlin-coakka"))
        other.update(admitted=False, outcome="thermal-rejected",
                     thermal=[{"phase": "timed", "temp_mC": 50700}])
        qualified, excluded = evidence.qualified_fixtures(rows + [other], "jvm")
        self.assertNotIn("kotlin-coakka", qualified)
        self.assertIn("50.70°C", excluded["kotlin-coakka"])

    def test_require_five_new_native_rounds(self):
        rows = evidence.load_evidence("release-confirmation")
        for lane in ("native-c", "native-cpp"):
            with self.subTest(lane=lane):
                selected = [r for r in rows if r["lane"] == lane and r["admitted"]]
                self.assertEqual(sorted(evidence.round_number(r) for r in selected), [1, 2, 3, 4, 5])
                old = copy.deepcopy(next(r for r in selected if evidence.round_number(r) == 1))
                old["cohort"] = "native"
                with self.assertRaisesRegex(ValueError, "expected fresh native measurement"):
                    evidence.verify_run(old, "release-confirmation")
                missing = [r for r in rows if r["lane"] != lane or evidence.round_number(r) != 5]
                with self.assertRaisesRegex(ValueError, "incomplete qualified campaign"):
                    evidence.qualified_fixtures(missing, "release-confirmation")

    def test_median_throughput_selects_its_own_latency(self):
        results = evidence.load_evidence("release-confirmation")
        rows = [r for r in results if r["lane"] == "native-c" and r["admitted"]]
        report = evidence.summary_row("native-c", rows)
        self.assertEqual(report[1:4], ["155,325.3", "153,991.7–155,785.0", "0.655"])
        self.assertEqual(evidence.average_row("release-confirmation", "native-c", rows)[3], "155,018.18")
        with self.assertRaisesRegex(ValueError, "three or five"):
            evidence.summary_row("native-c", rows[:4])

    def test_cpu_profile_orders_by_efficiency(self):
        results = evidence.load_evidence("node-bun-cpu")
        rows = [r for r in results if r["lane"] == "node-coakka" and r["admitted"]]
        report = evidence.summary_row("node-coakka", rows, cpu_efficiency=True)
        middle = sorted(rows, key=lambda r: r["resource_use"]["server_cpu_s_per_million_responses"])[2]
        self.assertEqual(report[1], f"{middle['metrics']['req_s']:,.1f}")
        self.assertEqual(report[2], f"{1e6 / middle['resource_use']['server_cpu_s_per_million_responses']:,.1f}")
        self.assertEqual(report[3], f"{middle['metrics']['p99_ms']:.3f}")

    def test_recheck_keeps_one_whole_series(self):
        campaign = "release-confirmation"
        data = evidence.json.loads((ROOT / "release-confirmation-evidence-rpi5.json").read_bytes())
        lane = "native-cpp"
        data["selected_series"][lane] = "initial" if data["selected_series"][lane] == "recheck" else "recheck"
        with self.assertRaisesRegex(ValueError, "series membership"):
            evidence.check_selection(data, campaign)

    def test_recheck_rejects_missing_round(self):
        campaign = "framework"
        data = evidence.json.loads((ROOT / "framework-evidence-rpi5.json").read_bytes())
        data["other_series"]["bun-coakka"].pop()
        with self.assertRaisesRegex(ValueError, "incomplete"):
            evidence.check_selection(data, campaign)

    def test_recheck_rejects_duplicate_request_log(self):
        campaign = "release-confirmation"
        data = evidence.json.loads((ROOT / "release-confirmation-evidence-rpi5.json").read_bytes())
        alternate = data["other_series"]["go-coakka"]
        alternate[-1]["request_log_sha256"] = alternate[0]["request_log_sha256"]
        with self.assertRaisesRegex(ValueError, "duplicate load"):
            evidence.check_selection(data, campaign)

    def test_rust_auto_uses_the_three_measurements(self):
        rows = evidence.load_evidence("rust")
        qualified, excluded = evidence.qualified_fixtures(rows, "rust")
        self.assertEqual(set(qualified), {"rust-coakka", "rust-rocket"})
        self.assertEqual(set(excluded), {"rust-hyper", "rust-actix", "rust-axum"})
        self.assertIn("IncompleteMessage", excluded["rust-hyper"])
        self.assertIn("51.80°C", excluded["rust-actix"])
        self.assertIn("94.95%", excluded["rust-axum"])
        series = qualified["rust-coakka"]
        self.assertEqual(len(series), 3)
        self.assertEqual(evidence.summary_row("rust-coakka", series)[1:4],
                         ["140,125.9", "138,901.3–140,160.6", "0.819"])
        self.assertEqual(evidence.pooled_p99(series), 0.820)

    def test_rust_stability_and_identity(self):
        rows = evidence.load_evidence("rust")
        check, = [row for row in rows if row["lane"] == "rust-coakka" and row["cohort"] == "check"]
        for issue in ("missing", "unstable", "binary"):
            with self.subTest(issue=issue):
                replacement = copy.deepcopy(check)
                if issue == "unstable":
                    replacement["metrics"]["req_s"] *= 1.06
                if issue == "binary":
                    replacement["loaded"]["sha256"] = "0" * 64
                attempts = [row for row in rows if row is not check]
                if issue != "missing":
                    attempts.append(replacement)
                qualified, excluded = evidence.qualified_fixtures(attempts, "rust")
                self.assertNotIn("rust-coakka", qualified)
                self.assertIn("rust-coakka", excluded)

    def test_rust_requires_auto_and_matching_counters(self):
        data = json.loads((ROOT / "rust-evidence-rpi5.json").read_bytes())
        row = next(row for row in data["runs"] if row["lane"] == "rust-coakka")
        fixture = data["fixtures"]["rust-coakka"]
        for field, key, value in (("observed_configuration", "active_loops", 1),
                                  ("native_totals", "terminals", 0),
                                  ("http_counts", "status_200_log_rows", 0)):
            with self.subTest(key=key):
                changed = copy.deepcopy(row)
                changed[field][key] = value
                with self.assertRaises(ValueError):
                    evidence.verify_rust_attempt(changed, fixture)

    def test_rust_rejection_needs_measured_evidence(self):
        data = json.loads((ROOT / "rust-evidence-rpi5.json").read_bytes())
        rejected = next(row for row in data["runs"] if row["lane"] == "rust-hyper")
        rejected["resource_use"]["generator_cpu_peak_percent"] = 89.9
        with self.assertRaisesRegex(ValueError, "Rust exclusion"):
            evidence.load_rust_evidence(data)

    def test_verify_public_report(self):
        self.assertGreater(evidence.verify(ROOT), 0)


if __name__ == "__main__":
    unittest.main()
