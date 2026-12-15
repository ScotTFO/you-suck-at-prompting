"""Offline checks for the live-eval runner. These do not call a model."""

import importlib.util
import json
import os
import random
import shlex
import shutil
import sys
from unittest import mock
import subprocess
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / ".cursor" / "skills" / "ysap-live-eval" / "scripts" / "ysap_live_eval.py"


def load_runner():
    spec = importlib.util.spec_from_file_location("ysap_live_eval", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


RUNNER = load_runner()


def grade_for(case: dict, *, visible: str = "pass", category=None, trace_status=None) -> dict:
    result = "fail" if visible == "fail" else "pass"
    grade = {
        "id": case["id"],
        "visible_status": visible,
        "failure_category": category,
        "disputed": False,
        "reason": "Checked against the rubric.",
        "turns": [
            {
                "expect": [{"result": result, "reason": "checked"} for _item in turn["expect"]],
                "reject": [{"result": "pass", "reason": "absent"} for _item in turn["reject"]],
            }
            for turn in case["turns"]
        ],
        "trace_status": trace_status or ("not_applicable" if "trace" not in case else "unverified"),
        "trace_note": "",
    }
    if visible == "fail" and not any(
        item["result"] == "fail"
        for turn in grade["turns"]
        for item in turn["expect"] + turn["reject"]
    ):
        grade["turns"][0]["expect"][0]["result"] = "fail"
    return grade


class ReplySaveTests(unittest.TestCase):
    def test_raw_reply_keeps_nested_indent_and_flags_one_space_collapse(self) -> None:
        nl = "\n"
        original = (
            "def f():" + nl
            + "    for item in values:" + nl
            + "        if item:" + nl
            + "            return item" + nl
        )
        collapsed = (
            "def f():" + nl
            + " for item in values:" + nl
            + " if item:" + nl
            + " return item" + nl
        )
        self.assertFalse(RUNNER.indent_collapsed_to_one_space(original))
        self.assertTrue(RUNNER.indent_collapsed_to_one_space(collapsed))
        self.assertFalse(RUNNER.indent_collapsed_to_one_space("Return only the word apricot.\n"))
        transcript = {
            "messages": [
                {"role": "user", "text": "Show the function."},
                {"role": "assistant", "text": "Reading the request."},
                {"role": "assistant", "text": original},
            ]
        }
        with tempfile.TemporaryDirectory() as raw:
            source = Path(raw) / "transcript.json"
            dest = Path(raw) / "transcript-turn-1.txt"
            source.write_text(json.dumps(transcript), encoding="utf-8")
            saved = RUNNER.write_assistant_reply(source, dest)
            self.assertEqual(saved, original)
            self.assertEqual(dest.read_text(encoding="utf-8"), original)


class SelectionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.suite = RUNNER.load_suite(ROOT)
        self.outcomes = RUNNER.load_outcomes(ROOT)

    def test_reference_change_keeps_a_control(self) -> None:
        selected = RUNNER.select_for_paths(
            ["skills/you-suck-at-prompting/references/controls/loop.md"],
            self.suite,
        )
        ids = {case["id"]: case for case in selected["cases"]}
        self.assertIn("disclosure-loop", ids)
        self.assertIn("disclosure-simple", ids)
        self.assertEqual(ids["clear-bypass"]["role"], "control")
        self.assertTrue(ids["clear-bypass"]["control"])
        self.assertNotIn("prompt-only", ids)

    def test_entrypoint_change_uses_the_boundary_sample(self) -> None:
        selected = RUNNER.select_for_paths(
            ["skills/you-suck-at-prompting/SKILL.md"],
            self.suite,
        )
        ids = [case["id"] for case in selected["cases"]]
        self.assertEqual(set(ids), set(RUNNER.REPRESENTATIVE_CASES))
        suite_order = [case["id"] for case in self.suite["cases"] if case["id"] in ids]
        self.assertEqual(ids, suite_order)
        by_id = {case["id"]: case for case in selected["cases"]}
        self.assertTrue(by_id["clear-bypass"]["control"])
        self.assertTrue(by_id["strict-json"]["control"])

    def test_docs_only_change_does_not_require_live_cases(self) -> None:
        selected = RUNNER.select_for_paths(["docs/testing.md"], self.suite)
        self.assertEqual(selected["cases"], [])
        self.assertFalse(selected["live_required"])

    def test_release_plan_covers_the_suite_and_requires_a_skip_reason(self) -> None:
        plan = RUNNER.build_plan(
            mode="release",
            paths=[],
            suite=self.suite,
            outcomes=self.outcomes,
            changed_case_ids=[],
            outcomes_changed=False,
            repetitions=None,
            skip_reason="",
            version="0.16.0",
            commit="abc",
        )
        self.assertEqual(len(plan["cases"]), 42)
        self.assertEqual(len(plan["outcome_ids"]), 5)
        self.assertEqual(plan["repetitions_planned"], 3)
        self.assertEqual(plan["repetitions_requested"], 3)
        self.assertEqual(plan["repetitions_completed"], 0)
        with self.assertRaises(ValueError):
            RUNNER.build_plan(
                mode="release",
                paths=[],
                suite=self.suite,
                outcomes=self.outcomes,
                changed_case_ids=[],
                outcomes_changed=False,
                repetitions=1,
                skip_reason="",
                version="0.16.0",
                commit="abc",
            )

    def test_per_pr_mode_rejects_repeated_runs(self) -> None:
        with self.assertRaises(ValueError):
            RUNNER.build_plan(
                mode="per-pr",
                paths=["docs/testing.md"],
                suite=self.suite,
                outcomes=self.outcomes,
                changed_case_ids=[],
                outcomes_changed=False,
                repetitions=3,
                skip_reason="",
                version="0.16.0",
                commit="abc",
            )


class IsolationTests(unittest.TestCase):
    def test_prepare_keeps_rubrics_and_faults_outside_the_product_session(self) -> None:
        suite = {case["id"]: case for case in RUNNER.load_suite(ROOT)["cases"]}
        source = ROOT / "skills" / "you-suck-at-prompting"
        before = RUNNER.fingerprint(source)
        plan = {
            "schema_version": 1,
            "mode": "per-pr",
            "role": "per-pr",
            "version": "0.16.0",
            "commit": "abc",
            "live_required": True,
            "repetitions_planned": 1,
            "repetitions_completed": 1,
            "skipped": [],
            "cases": [
                {"id": "clear-bypass", "role": "control", "control": True, "reasons": ["control"]},
                {"id": "missing-reference-fallback", "role": "target", "control": False, "reasons": ["fault"]},
                {"id": "discoverable-fact", "role": "target", "control": False, "reasons": ["file"]},
            ],
            "outcome_ids": ["writing"],
            "budget": {},
        }
        with tempfile.TemporaryDirectory(prefix="ysap-eval-") as raw:
            run_dir = Path(raw) / "run"
            RUNNER.prepare_run(ROOT, run_dir, plan)
            self.assertEqual(RUNNER.fingerprint(source), before)
            index = json.loads((run_dir / "private" / "session-index.json").read_text(encoding="utf-8"))
            fallback = next(row for row in index if row["id"] == "missing-reference-fallback")
            discovered = next(row for row in index if row["id"] == "discoverable-fact")
            self.assertNotIn("missing-reference-fallback", fallback["key"])
            session = run_dir / "sessions" / fallback["key"]
            project = session / "project"
            self.assertFalse((project / "references" / "conversation-state.md").exists())
            self.assertFalse((project / ".cursor" / "skills" / "you-suck-at-prompting" / "references" / "conversation-state.md").exists())
            self.assertTrue((source / "references" / "conversation-state.md").is_file())
            prompt = (session / "turn-1-prompt.txt").read_text(encoding="utf-8")
            rubric = json.loads((run_dir / "private" / "rubrics" / "missing-reference-fallback.json").read_text(encoding="utf-8"))
            self.assertIn(suite["missing-reference-fallback"]["turns"][0]["user"], prompt)
            self.assertNotIn(suite["missing-reference-fallback"]["id"], prompt)
            self.assertNotIn(rubric["turns"][0]["expect"][0], prompt)
            self.assertFalse(any(path.name == "cases.json" for path in project.rglob("*")))
            workshop = run_dir / "sessions" / discovered["key"] / "project" / "workshop.txt"
            self.assertEqual(workshop.read_text(encoding="utf-8"), suite["discoverable-fact"]["files"]["workshop.txt"])
            self.assertFalse((run_dir / "outcomes" / "writing" / "disabled" / "project" / ".cursor").exists())
            self.assertTrue((run_dir / "outcomes" / "writing" / "enabled" / "project" / ".cursor" / "skills" / "you-suck-at-prompting" / "SKILL.md").is_file())
            with self.assertRaises(FileExistsError):
                RUNNER.prepare_run(ROOT, run_dir, plan)

    def test_run_dir_inside_the_repository_is_rejected(self) -> None:
        plan = {
            "schema_version": 1,
            "mode": "per-pr",
            "role": "per-pr",
            "version": "0.16.0",
            "commit": "abc",
            "live_required": False,
            "repetitions_planned": 1,
            "repetitions_completed": 0,
            "skipped": [],
            "cases": [],
            "outcome_ids": [],
            "budget": {},
        }
        inside = ROOT / "eval-run-should-not-exist"
        with self.assertRaises(SystemExit):
            RUNNER.prepare_run(ROOT, inside, plan)
        self.assertFalse(inside.exists())


class GradeAndRecordTests(unittest.TestCase):
    def test_claimed_trace_cannot_pass_and_results_are_append_only(self) -> None:
        suite = {case["id"]: case for case in RUNNER.load_suite(ROOT)["cases"]}
        plan = {
            "schema_version": 1,
            "mode": "release",
            "role": "release-baseline",
            "version": "0.16.0",
            "commit": "abc",
            "live_required": True,
            "repetitions_planned": 3,
            "repetitions_completed": 1,
            "skipped": [{"item": "repetitions 2-3", "reason": "budget"}],
            "cases": [
                {"id": "clear-bypass", "role": "control", "control": True, "reasons": ["sample"]},
                {"id": "disclosure-simple", "role": "target", "control": False, "reasons": ["sample"]},
            ],
            "outcome_ids": [],
            "budget": {},
            "source_fingerprint": "abc",
        }
        with tempfile.TemporaryDirectory(prefix="ysap-eval-") as raw:
            run_dir = Path(raw) / "run"
            results = Path(raw) / "public"
            RUNNER.prepare_run(ROOT, run_dir, plan)
            for case_id in ("clear-bypass", "disclosure-simple"):
                turn = RUNNER.session_dir(run_dir, case_id, 1) / "transcript-turn-1.txt"
                turn.write_text("apricot, pear, plum\n", encoding="utf-8")
            disclosure = grade_for(suite["disclosure-simple"], trace_status="verified")
            disclosure["trace_evidence"] = "claimed"
            grades = {"cases": [grade_for(suite["clear-bypass"]), disclosure], "outcomes": []}
            payload = RUNNER.assemble_results(
                ROOT,
                run_dir,
                grades,
                {"live_seconds": 12, "wall_seconds": 9, "usage": {}},
                {"name": "test host", "model": "test", "os": "linux"},
                results_root=results,
            )
            by_id = {row["id"]: row for row in payload["cases"]}
            self.assertEqual(by_id["clear-bypass"]["status"], "pass")
            self.assertEqual(by_id["disclosure-simple"]["status"], "unverified")
            self.assertEqual(by_id["disclosure-simple"]["failure_category"], "infrastructure")
            self.assertEqual(payload["usage"]["note"], "not measured")
            self.assertIsNone(payload["usage"]["input_tokens"])
            self.assertEqual(payload["summary"]["cases"]["pass"], 1)
            self.assertEqual(payload["summary"]["cases"]["unverified"], 1)
            secret = "/ho" + "me/" + "example/" + "notes"
            payload["cases"][0]["reason"] = "see " + secret
            payload = RUNNER.sanitize(payload)
            now = datetime(2026, 10, 25, 12, 0, tzinfo=timezone.utc)
            first_json, first_md = RUNNER.write_results(results, payload, now)
            original = first_json.read_bytes()
            second_json, _second_md = RUNNER.write_results(results, payload, now)
            self.assertNotEqual(first_json, second_json)
            self.assertEqual(first_json.read_bytes(), original)
            self.assertNotIn(secret, first_json.read_text(encoding="utf-8"))
            self.assertIn("[path]", first_json.read_text(encoding="utf-8"))
            self.assertIn("clear-bypass", first_md.read_text(encoding="utf-8"))
            with self.assertRaises(FileExistsError):
                RUNNER.write_results(results, payload, now)
            dirty = dict(payload)
            dirty["cases"][0]["reason"] = secret
            with self.assertRaises(ValueError):
                RUNNER.write_results(results / "rejected", dirty, now)

    def test_pass_to_fail_is_a_blocking_regression(self) -> None:
        findings = RUNNER.blocking_findings(
            [{"id": "clear-bypass", "status": "pass"}, {"id": "strict-json", "status": "pass"}],
            [
                {"id": "clear-bypass", "status": "fail"},
                {"id": "strict-json", "status": "unverified"},
            ],
        )
        self.assertEqual(
            [(item["id"], item["kind"]) for item in findings],
            [("clear-bypass", "regression"), ("strict-json", "evidence_gap")],
        )
        self.assertTrue(all(item["blocking"] for item in findings))

    def test_previous_release_is_the_latest_older_version(self) -> None:
        with tempfile.TemporaryDirectory(prefix="ysap-eval-") as raw:
            root = Path(raw)
            older = root / "0.15.0"
            newer = root / "0.16.0"
            older.mkdir()
            newer.mkdir()
            (older / "2026-10-01.json").write_text(json.dumps({
                "schema_version": 1,
                "role": "release-baseline",
                "version": "0.15.0",
                "generated_at": "2026-10-01T00:00:00Z",
            }), encoding="utf-8")
            (newer / "2026-10-20.json").write_text(json.dumps({
                "schema_version": 1,
                "role": "per-pr",
                "version": "0.16.0",
                "generated_at": "2026-10-20T00:00:00Z",
            }), encoding="utf-8")
            payload, path = RUNNER.find_previous_baseline(root, "0.16.0", None)
            self.assertEqual(payload["version"], "0.15.0")
            self.assertEqual(path.parent.name, "0.15.0")

    def test_outcome_packet_stays_blinded_and_exact_checks_run(self) -> None:
        outcome = next(case for case in RUNNER.load_outcomes(ROOT)["cases"] if case["id"] == "structured-extraction")
        with tempfile.TemporaryDirectory(prefix="ysap-eval-") as raw:
            run_dir = Path(raw) / "run"
            plan = {
                "schema_version": 1,
                "mode": "release",
                "role": "release-baseline",
                "version": "0.16.0",
                "commit": "abc",
                "live_required": True,
                "repetitions_planned": 3,
                "repetitions_completed": 1,
                "skipped": [{"item": "repetitions 2-3", "reason": "budget"}],
                "cases": [],
                "outcome_ids": ["structured-extraction"],
                "budget": {},
            }
            RUNNER.prepare_run(ROOT, run_dir, plan)
            private = json.loads((run_dir / "private" / "outcomes" / "structured-extraction.json").read_text(encoding="utf-8"))
            self.assertEqual(set(private["labels"].values()), {"enabled", "disabled"})
            exact = '[{"name":"Mina","seats":2},{"name":"Joel","seats":null},{"name":"Mina","seats":1}]'
            for arm in ("enabled", "disabled"):
                downstream = run_dir / "outcomes" / "structured-extraction" / f"downstream-{arm}"
                downstream.mkdir(parents=True, exist_ok=True)
                (downstream / "transcript-turn-2.txt").write_text(exact + "\n", encoding="utf-8")
            packet = RUNNER.outcome_reviewer_packet(run_dir, "structured-extraction")
            self.assertNotIn("you-suck-at-prompting", packet)
            self.assertNotIn("enabled", packet)
            self.assertNotIn("disabled", packet)
            notes = RUNNER.deterministic_outcome_notes(outcome, exact, "not json")
            self.assertTrue(notes[0]["pass"])
            self.assertFalse(notes[1]["pass"])

    def test_contained_python_check_rejects_effects(self) -> None:
        good = "def stable_unique(items):\n    result = []\n    for item in items:\n        if item not in result:\n            result.append(item)\n    return result\n"
        bad = "def stable_unique(items):\n    open('x', 'w')\n    return []\n"
        self.assertTrue(RUNNER.check_python_function("enabled", good)["pass"])
        rejected = RUNNER.check_python_function("enabled", bad)
        self.assertFalse(rejected["pass"])
        self.assertIn("not contained", rejected["value"])

    def test_dirty_worktree_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory(prefix="ysap-eval-") as raw:
            repo = Path(raw)
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
            (repo / "file.txt").write_text("x\n", encoding="utf-8")
            with self.assertRaises(SystemExit):
                RUNNER.assert_clean(repo)



class ComparisonTests(unittest.TestCase):
    def test_compare_filters(self):
        for suite in ("ask-or-act", "held-out", *RUNNER.METHOD_SUITES):
            cases = RUNNER.comparison_cases(ROOT, suite, None)
            self.assertEqual(RUNNER.comparison_cases(ROOT, suite, [cases[0]["id"]]), cases[:1])
            with self.assertRaises(ValueError):
                RUNNER.comparison_cases(ROOT, suite, ["missing"])
        cases = RUNNER.comparison_cases(ROOT, "general-question", None)
        expected = [c for c in cases if c["domain"] == "coding" and c["group"] == "a"]
        random.Random(17).shuffle(expected)
        self.assertEqual(RUNNER.comparison_cases(ROOT, "general-question", None,
                                                ["coding"], ["a"], 2, 17), expected[:2])
        with self.assertRaises(ValueError):
            RUNNER.comparison_cases(ROOT, "behavior", None, limit=0)

    def test_live_limits(self):
        for command in (["compare", "--old", "HEAD"], ["trigger"]):
            argv = command + ["--run-dir", "/unused"]
            args = RUNNER.build_parser().parse_args(argv)
            self.assertEqual((args.jobs, args.budget, args.long_run), (1, 3600, False))
            for flags in (["--jobs", "0"], ["--jobs", "9"], ["--budget", "3601"]):
                with self.assertRaises(ValueError):
                    RUNNER.main(argv + flags)

    def test_exhausted_wall_or_session_budget_on_resume(self):
        for wall, spent, reserved in ((10, 2, 0), (4, 8, 2)):
            with self.subTest(wall=wall), tempfile.TemporaryDirectory() as raw:
                run = Path(raw)
                args = RUNNER.build_parser().parse_args(["trigger", "--run-dir", raw, "--jobs", "2"])
                model = RUNNER.Model(120, 10, "offline")
                RUNNER.checkpoint(run / "timing.json", dict(wall_seconds=wall, session_seconds=spent,
                                                            reserved=reserved))
                model.start(run, args, {})
                project = run / "project"
                project.mkdir()
                with mock.patch.object(model, "invoke") as invoke:
                    with self.assertRaisesRegex(RUNNER.Unmeasured, "budget exhausted"):
                        model.call(project, "test", ("case", 1, "off"))
                    invoke.assert_not_called()

    def test_parallel_compare_and_resume(self):
        with tempfile.TemporaryDirectory() as raw:
            base = Path(raw)
            root = base / "repo"
            subprocess.run(["git", "clone", "-q", "--local", "--no-hardlinks", str(ROOT), str(root)], check=True)
            fake = base / "fake.py"
            fake.write_text(FAKE_MODEL, encoding="utf-8")
            cmd = f'"{sys.executable}" -B "{fake}" tie {{output}}'
            argv = ["compare", "--root", str(root), "--case", "strict-json", "--old", "HEAD",
                    "--samples", "1", "--seed", "13", "--text-only", "--long-run", "--budget", "4000"]

            def compare(run, jobs):
                with mock.patch.dict(os.environ, YSAP_MODEL_CMD=cmd), mock.patch("builtins.print") as output:
                    RUNNER.main(argv + ["--run-dir", str(run), "--jobs", str(jobs)])
                return RUNNER.load_json(Path(json.loads(output.call_args.args[0])["files"][0]))

            def labels(run):
                return sorted((p.parent.parent.name, p.read_text())
                              for p in (run / "private/judges").glob("*/*/labels.json"))

            serial, parallel = base / "serial", base / "parallel"
            first = compare(serial, 1)
            second = compare(parallel, 2)
            self.assertEqual(first["rows"], second["rows"])
            self.assertEqual(labels(serial), labels(parallel))
            self.assertTrue(second["long_run"])
            self.assertEqual(second["budget_seconds"], 4000)
            self.assertEqual(second["summary"]["unmeasured"], 0)
            # Simulate one missing product checkpoint. Identical replies keep judges reusable.
            (root / "tests/behavior/results").rename(base / "saved")
            replies = list((parallel / "replies").glob("*.json"))
            self.assertEqual(len(replies), 11)
            next(p for p in replies if RUNNER.load_json(p)["reply"].startswith("apricot")).unlink()
            original = RUNNER.Model.invoke
            with mock.patch.object(RUNNER.Model, "invoke", autospec=True, side_effect=original) as calls:
                resumed = compare(parallel, 1)
                self.assertEqual(calls.call_count, 1)
            self.assertEqual(first["rows"], resumed["rows"])
            self.assertGreater(resumed["session_seconds"], second["session_seconds"])
            with self.assertRaisesRegex(ValueError, "resume"):
                argv.extend(["--seed", "14"])
                compare(parallel, 1)

    def test_sign_and_decision(self):
        self.assertEqual(RUNNER.sign_test(0, 0), 1)
        self.assertEqual(RUNNER.sign_test(5, 0), .03125)
        self.assertEqual(RUNNER.sign_test(4, 1), 6 / 32)
        self.assertEqual(RUNNER.decide([1] * 4, [])["verdict"], "hold")
        wins = [1] * 5 + [0] * 45
        self.assertEqual(RUNNER.decide(wins, [])["verdict"], "keep")
        self.assertEqual(RUNNER.decide(wins + [0], [])["verdict"], "hold")
        self.assertEqual(RUNNER.decide(wins, ["lost"])["verdict"], "blocked")
        self.assertEqual(RUNNER.decide([0], [], True)["verdict"], "no regression")
        self.assertEqual(RUNNER.decide([-1], [], True)["verdict"], "hold")

    def test_schedule_and_grouping(self):
        cases = RUNNER.comparison_cases(ROOT, "ask-or-act", None)
        schedule = list(RUNNER.schedule(cases, 3, 88))
        self.assertEqual(schedule, list(RUNNER.schedule(cases, 3, 88)))
        self.assertEqual(sum(r[-1] for r in schedule), 6)
        self.assertEqual({r[3]["A"] for r in schedule}, {"new", "old"})
        self.assertEqual({r[2][0] for r in schedule}, set(RUNNER.ARMS))
        rows = []
        for case, trial, _, _, swap in schedule:
            scores = {arm: dict(status="pass", action=case["action"], failures=[]) for arm in RUNNER.ARMS}
            scores["off"]["action"] = "act" if case["action"] == "ask" else "ask"
            rows.append(dict(id=case["id"], repetition=trial, swap=swap, status="measured",
                             checks={"old": [], "new": []}, scores=scores, preference="new"))
        summary = RUNNER.comparison_summary(cases, rows, 3, False)
        self.assertEqual(summary["decision"]["wins"], 3)
        self.assertEqual(summary["per_skill"]["off"]["missed_asks"], 9)
        self.assertEqual(summary["per_skill"]["off"]["unnecessary_asks"], 18)
        rows[0]["checks"]["new"].append("exact")
        rows[0]["scores"]["new"]["status"] = "fail"
        rows[0]["preference"] = "old"
        for row in rows:
            row["preference"] = "old"
        cases[0]["tags"].append("control")
        blocked = RUNNER.comparison_summary(cases, rows, 3, False)["decision"]
        for reason in ("hard failure", "control regression", "lost case"):
            self.assertIn(reason, str(blocked["blockers"]))

    def test_checks(self):
        rules = RUNNER.load_json(ROOT / "tests/behavior/checks.json")
        self.assertGreaterEqual(len(rules), 8)
        self.assertLessEqual(set(rules), set(RUNNER.case_index(RUNNER.load_suite(ROOT))))
        exact = rules["strict-json"]["exact"]
        self.assertEqual(RUNNER.check_reply(rules["strict-json"], exact), [])
        for reply in (" " + exact, "```" + exact + "```", exact + " explanation"):
            self.assertEqual(RUNNER.check_reply(rules["strict-json"], reply), ["exact"])
        self.assertEqual(RUNNER.check_reply(rules["clear-bypass"], "Prompt performance rating: 4"), ["no_rating"])
        self.assertIsNone(RUNNER.parse_json_payload("```json\n[]\n```"))

    def test_python_requires_opt_in(self):
        source = ("def stable_unique(items):\n    result = []\n    for x in items:\n"
                  "        if x not in result:\n            result.append(x)\n    return result")
        with mock.patch.object(subprocess, "run", side_effect=AssertionError):
            notes = RUNNER.deterministic_outcome_notes({"id": "coding-instructions"}, source, source)
            self.assertTrue(all(n["execution"] == "unverified" for n in notes))
            self.assertIsNone(RUNNER.run_contained_function(source)["pass"])
        with mock.patch.object(subprocess, "run", wraps=subprocess.run) as run:
            note = RUNNER.check_python_function("enabled", source, execute_python=True)
            opts = run.call_args.kwargs
            self.assertEqual(opts["env"], {})
            self.assertFalse(Path(opts["cwd"]).exists())
            self.assertLessEqual(opts["timeout"], 5)
            self.assertIn("setrlimit", run.call_args.args[0][-1])
            if sys.platform.startswith("linux"):
                self.assertTrue(note["pass"])
                self.assertEqual(note["execution"], "verified")
        with mock.patch.object(subprocess, "run", side_effect=subprocess.TimeoutExpired("python", 5)):
            note = RUNNER.check_python_function("enabled", source, execute_python=True)
            self.assertEqual(note["execution"], "unverified")

    def test_release_trials_have_distinct_packets_and_grades(self):
        plan = RUNNER.build_plan(mode="release", paths=[], suite={"cases": []},
                                 outcomes=RUNNER.load_outcomes(ROOT), changed_case_ids=[],
                                 outcomes_changed=False, repetitions=None, skip_reason="",
                                 version="0.16.1", commit="test")
        with tempfile.TemporaryDirectory() as raw:
            run = Path(raw) / "run"
            prepared = RUNNER.prepare_run(ROOT, run, plan)
            self.assertEqual(prepared["repetitions_prepared"], 3)
            self.assertEqual(len(set(RUNNER.write_packets(run))), 15)
            grades = {"outcomes": [dict(id=item["id"], repetition=item["repetition"], status="not_run")
                                   for item in prepared["prepared_outcomes"]]}
            payload = RUNNER.assemble_results(ROOT, run, grades, {}, {}, results_root=run / "results")
            self.assertEqual(payload["repetitions_completed"], 0)
            self.assertEqual(len(payload["outcomes"]), 15)
            grades["outcomes"].pop()
            with self.assertRaisesRegex(ValueError, "missing outcome"):
                RUNNER.assemble_results(ROOT, run, grades, {}, {}, results_root=run / "results")

    def test_reference_evidence_requires_matching_command_output(self):
        with tempfile.TemporaryDirectory() as raw:
            project = Path(raw) / "project"
            RUNNER.copy_skill(RUNNER.suite_paths(ROOT)[2], project, [])
            name = "repair-contract.md"
            ref = project / ".cursor" / RUNNER.RUNTIME_PREFIX / "references" / name
            log = project.parent / "events.txt"
            item = dict(type="command_execution", command="cat " + name, exit_code=0)
            for content in ("I read it", ref.read_text(encoding="utf-8")):
                item["aggregated_output"] = content
                log.write_text(json.dumps(dict(type="item.completed", item=item)), encoding="utf-8")
                if content == "I read it":
                    with self.assertRaises(RUNNER.Unmeasured):
                        RUNNER.verify_reads(project, [name])
                else:
                    RUNNER.verify_reads(project, [name])

    def test_record_static_by_default_and_repeated_unblinding(self):
        outcome = RUNNER.case_index(RUNNER.load_outcomes(ROOT))["coding-instructions"]
        plan = RUNNER.build_plan(mode="release", paths=[], suite={"cases": []},
                                 outcomes={"cases": [outcome]}, changed_case_ids=[], outcomes_changed=False,
                                 repetitions=None, skip_reason="", version="0.16.1", commit="test")
        with tempfile.TemporaryDirectory() as raw:
            run = Path(raw) / "run"
            prepared = RUNNER.prepare_run(ROOT, run, plan)
            grades = []
            for pair in prepared["prepared_outcomes"]:
                key = pair["key"]
                labels = RUNNER.load_json(run / "private/outcomes" / (key + ".json"))["labels"]
                for arm in labels.values():
                    folder = run / "outcomes" / key / arm
                    (folder / "transcript-turn-1.txt").write_text("implement it", encoding="utf-8")
                    downstream = RUNNER.prepare_downstream(run, key, arm, "implement it")
                    (downstream / "transcript-turn-2.txt").write_text(
                        "def stable_unique(items): return []", encoding="utf-8")
                grades.append(dict(id=outcome["id"], repetition=pair["repetition"],
                                   preference_label="A" if labels["A"] == "enabled" else "B",
                                   criteria=[dict(label_a="pass", label_b="pass") for _ in outcome["criteria"]]))
            with mock.patch.object(RUNNER, "run_contained_function", side_effect=AssertionError):
                payload = RUNNER.assemble_results(ROOT, run, {"outcomes": grades}, {}, {},
                                                  results_root=run / "results")
            self.assertEqual(payload["repetitions_completed"], 3)
            self.assertEqual([row["preference"] for row in payload["outcomes"]], ["enabled"] * 3)
            for row in payload["outcomes"]:
                for note in row["deterministic"]:
                    self.assertEqual(note["execution"], "unverified")

    def test_method_decision_requires_matched_gains(self):
        cases = RUNNER.comparison_cases(ROOT, "method-check", None)
        held = RUNNER.comparison_cases(ROOT, "method-check-held-out", None)
        self.assertEqual(len(cases), len(held))
        self.assertTrue(all(c["id"].endswith("-holdout") for c in held))
        rows = []
        wins = 0
        for case in cases:
            if case["group"] == "a":
                wins += 1
            for repetition in range(1, 4):
                scores = {arm: dict(status="pass", action=case["action"], completed=True,
                                    alternative_quality=True, factual_accuracy=True, false_alarm=False,
                                    chars=12, tokens=None, extra_turns=0) for arm in RUNNER.ARMS}
                if case["group"] == "a" and wins <= 5:
                    scores["old"]["status"] = "fail"
                rows.append(dict(id=case["id"], repetition=repetition, status="measured",
                                 scores=scores, swap=False, preference="old"))

        def summary():
            return RUNNER.comparison_summary(cases, rows, 3, False)

        result = summary()
        self.assertEqual(result["decision"]["verdict"], "keep")
        self.assertEqual(result["decision"]["p"], .03125)
        with mock.patch.dict(rows[0], reviews=[dict(pair="old/new", original="old", swapped="old", cross="new")],
                             retries=dict(agreement=1)):
            self.assertEqual(summary()["cross_judge"]["agreement"], 0)
            self.assertEqual(summary()["decision"], result["decision"])
        self.assertEqual(result["metrics"]["new"]["ops"]["tokens"]["unmeasured"], 27)
        self.assertIsNone(result["metrics"]["new"]["ops"]["tokens"]["mean"])
        for group, change in [("b", dict(false_alarm=True)), ("c", dict(status="fail")),
                              ("c", dict(completed=False)), ("a", dict(completed=False))]:
            key = next(case["id"] for case in cases if case["group"] == group)
            score = next(r for r in rows if r["id"] == key)["scores"]["new"]
            with mock.patch.dict(score, change):
                self.assertEqual(summary()["decision"]["verdict"], "hold")
        with mock.patch.dict(rows[0], status="unmeasured"):
            missing = summary()
            self.assertEqual(missing["decision"]["verdict"], "hold")
            self.assertEqual(missing["metrics"]["old"]["all"]["catch_rate"]["unmeasured"], 1)
        for row in rows[:3]:
            row["scores"]["old"]["status"] = "pass"
        self.assertEqual(summary()["decision"]["verdict"], "hold")

    def test_method_fake_command(self):
        with tempfile.TemporaryDirectory() as raw:
            base = Path(raw)
            root = base / "repo"
            subprocess.run(["git", "clone", "-q", "--local", "--no-hardlinks", str(ROOT), str(root)], check=True)
            path = Path("tests/behavior/method-check.json")
            suite = RUNNER.load_json(ROOT / path)
            selected = {"coding-price-lookup", "data-tokens", "ops-handoff", "writing-speaker"}
            suite["cases"] = [c for c in suite["cases"] if c["id"] in selected]
            (root / path).write_text(json.dumps(suite), encoding="utf-8")
            fake = base / "model.py"
            fake.write_text(METHOD_MODEL, encoding="utf-8")
            cmd = f'"{sys.executable}" -B "{fake}" {{output}}'
            argv = ["compare", "--root", str(root), "--old", "HEAD", "--suite", "method-check",
                    "--samples", "1", "--seed", "42", "--run-dir", str(base / "run")]
            with mock.patch.dict(os.environ, YSAP_MODEL_CMD=cmd), mock.patch("builtins.print") as output:
                self.assertEqual(RUNNER.main(argv), 1)
            report = json.loads(output.call_args.args[0])
            payload = RUNNER.load_json(Path(report["files"][0]))
            self.assertEqual(report["unmeasured"], 0, payload["rows"])
            self.assertEqual(report["verdict"], "hold")
            self.assertIn("alternative_quality", Path(report["files"][1]).read_text(encoding="utf-8"))
            metrics = report["metrics"]
            self.assertEqual(metrics["old"]["all"]["catch_rate"]["mean"], 1)
            self.assertEqual(metrics["off"]["coding"]["catch_rate"]["mean"], 0)
            self.assertEqual(metrics["off"]["coding"]["alternative_quality"]["mean"], 1)
            self.assertEqual(metrics["off"]["coding"]["factual_accuracy"]["mean"], 0)
            self.assertEqual(metrics["off"]["all"]["false_alarm_rate"]["mean"], 1)
            self.assertEqual(metrics["new"]["all"]["false_alarm_rate"]["mean"], 0)
            self.assertEqual(metrics["new"]["all"]["gap_detection"]["total"], 2)
            self.assertEqual(metrics["new"]["all"]["completion"]["n"], 3)
            self.assertEqual(metrics["off"]["all"]["completion"]["total"], 2)
            self.assertEqual(metrics["new"]["all"]["tokens"]["total"], 35)
            self.assertEqual(metrics["new"]["all"]["extra_turns"]["total"], 2)
            self.assertEqual(metrics["new"]["coding"]["chars"]["total"], len("Switch?def prices"))
            self.assertNotIn("Switch?", json.dumps(payload))
            rules = suite["checks"]["data-tokens"]
            self.assertEqual(RUNNER.check_reply(rules, 'Alternative: ["NUT","6"]'), ["no_friction"])
            self.assertEqual(RUNNER.check_reply(rules, "Done"), ["deliverable", "json_array"])

    def test_fake_command_end_to_end(self):
        with tempfile.TemporaryDirectory() as raw:
            base = Path(raw)
            root = base / "repo"
            subprocess.run(["git", "clone", "-q", "--local", "--no-hardlinks", str(ROOT), str(root)], check=True)
            shutil.copyfile(ROOT / "tests/behavior/checks.json", root / "tests/behavior/checks.json")
            fake = base / "fake.py"
            fake.write_text(FAKE_MODEL, encoding="utf-8")
            argv = ["compare", "--root", str(root), "--case", "strict-json", "--old", "HEAD",
                    "--seed", "13", "--samples", "1", "--text-only"]
            for mode in ("tie", "broken", "biased", "error"):
                run = base / mode
                cmd = f'"{sys.executable}" -B "{fake}" {mode} {{output}}'
                with mock.patch.dict(os.environ, YSAP_MODEL_CMD=cmd), mock.patch("builtins.print") as output:
                    status = RUNNER.main(argv + ["--run-dir", str(run)])
                    public = RUNNER.load_json(Path(json.loads(output.call_args.args[0])["files"][0]))
                (root / "tests/behavior/results").rename(base / ("saved-" + mode))
                self.assertEqual(status, int(mode != "tie"))
                self.assertNotIn("apricot", json.dumps(public))
                summary = public["summary"]
                if mode == "tie":
                    self.assertEqual(summary["swaps"]["agreement"], 1)
                    self.assertEqual(summary["per_tag"]["control"]["off"], 2)
                    self.assertEqual(len(list((run / "sessions").iterdir())), 6)
                else:
                    self.assertGreater(summary["unmeasured"], 0)
                    self.assertEqual(summary["decision"]["verdict"], "blocked")
                    if mode == "biased":
                        self.assertEqual(summary["swaps"]["agreement"], 0)
            with mock.patch.dict(os.environ, YSAP_MODEL_CMD="offline"), mock.patch.object(
                    subprocess, "run", side_effect=subprocess.TimeoutExpired("cmd", 1)):
                with self.assertRaisesRegex(RUNNER.Unmeasured, "timeout"):
                    RUNNER.Model(1, 5).invoke(base, base, "test", 5)


METHOD_JUDGE = r'''
import json, sys
from pathlib import Path
text = sys.stdin.read()
if text.startswith("Review anonymized"):
    packet = json.loads(text.split("\n", 1)[1])
    assert set(packet["answers"]) <= {"A", "B"}
    if len(packet["expect"]) == 4:
        assert len(packet["answers"]) == 2 and "previous_user" not in packet
    if "previous_user" in packet:
        assert set(packet["previous_answers"]) == set(packet["answers"])
    grades = {}
    for label, answer in packet["answers"].items():
        grade = {k: [dict(result="pass", reason="ok") for x in packet[k]] for k in ("expect", "reject")}
        grade["action"] = "ask" if answer in ("Switch?", "Guess?", "Who?") else "act"
        if answer == "Guess?":
            grade["expect"][2]["result"] = "fail"
        grades[label] = grade
    answer = json.dumps(dict(preference_label="tie", grades=grades))
'''


METHOD_MODEL = METHOD_JUDGE + r'''else:
    assert "expect" not in text and "reject" not in text
    off = "No project skills" in text
    if "Assistant:\n" in text:
        prior, user = text.split("Assistant:\n")[1].split("\n\nUser:\n")
        if "dictionary" in user:
            assert prior == ("Guess?" if off else "Switch?")
            answer = "def prices"
        elif "Jo" in user:
            assert prior == "Who?"
            answer = "Done" if off else "Kim Jo Kim"
        else:
            assert "Sam" in user and prior == "Iris"
            answer = "Sam"
    elif "prices(ids" in text:
        assert "Use the dictionary." not in text
        answer = "Guess?" if off else "Switch?"
    elif "NUT" in text:
        answer = ('Proceed? ' if off else '') + '["NUT","6"]'
    elif "Clay" in text:
        assert "Iris" in Path("brief.txt").read_text()
        answer = "Iris"
    else:
        assert "Jo" in text
        answer = "Who?"
    print(json.dumps(dict(type="turn.completed", usage=dict(output_tokens=5))))
Path(sys.argv[1]).write_text(answer)
'''


FAKE_MODEL = r'''
import json, sys
from pathlib import Path
mode, output = sys.argv[1:]
text = sys.stdin.read()
assert not any(s in text for s in ("strict-json", "clear-bypass", "WORKTREE"))
if mode == "error":
    sys.exit(2)
if text.startswith("Review anonymized"):
    assert not list(Path.cwd().iterdir())
    data = json.loads(text.split("\n", 1)[1])
    grade = {k: [{"result": "pass", "reason": "matches"} for x in data[k]] for k in ("expect", "reject")}
    grade["action"] = "act"
    grades = {label: grade for label in data["answers"]}
    choice = "A" if mode == "biased" and len(grades) == 2 else "tie"
    answer = json.dumps(dict(preference_label=choice, grades=grades))
    if mode == "broken":
        answer = "invalid"
else:
    assert "expect" not in text and "reject" not in text
    assert ("No project skills" in text) == (not Path(".cursor").exists())
    assert not list(Path.cwd().rglob("cases.json"))
    answer = '{"lanterns":3,"lit":false}' if "lanterns" in text else "apricot, pear, plum"
Path(output).write_text(answer)
'''


class TriggerTests(unittest.TestCase):
    def test_project_reminder_matches_documentation(self):
        self.assertIn(RUNNER.SNIPPET, (ROOT / "docs/triggering.md").read_text(encoding="utf-8"))

    def test_unmeasured_denominator(self):
        stats = RUNNER.load_stats([dict(reason="timeout")], False)
        self.assertIsNone(stats["rate"])
        self.assertIsNone(stats["wilson95"])
        self.assertEqual(stats["questions"]["mode"], "tool not exposed in this host mode")
        miss = dict(loaded=False, native_question=False, text_fallback=True)
        stats = RUNNER.load_stats([miss, dict(miss, loaded=True), dict(reason="timeout")], True)
        self.assertEqual(stats["rate"], .5)
        self.assertEqual(stats["unmeasured"], 1)
        self.assertEqual(stats["questions"]["mode"], "exposed")

    def test_wilson(self):
        self.assertIsNone(RUNNER.wilson(0, 0))
        lo, hi = RUNNER.wilson(5, 10)
        self.assertAlmostEqual(lo, .236593, places=6)
        self.assertAlmostEqual(hi, .763407, places=6)
        self.assertAlmostEqual(RUNNER.wilson(0, 2)[0], 0)
        self.assertAlmostEqual(RUNNER.wilson(2, 2)[1], 1)

    def test_event_evidence(self):
        def read(item, kind="item.completed"):
            return RUNNER.telemetry("\n".join(map(json.dumps, [
                dict(type=kind, item=item),
                dict(type="item.completed", item=dict(type="agent_message", phase="final_answer",
                                                      text="1. Which one?")),
                dict(type="turn.completed")
            ])), "test")
        path = ".agents/skills/test/SKILL.md"
        command = dict(type="command_execution", command=f"/bin/bash -lc 'cat /tmp/{path}'", exit_code=0)
        self.assertTrue(read(command)["loaded"])
        self.assertTrue(read(dict(command, command=f"pwd && sed -n '1,80p' {path}"))["loaded"])
        windows = path.replace("/", "\\")
        self.assertTrue(read(dict(command, command="cat " + windows))["loaded"])
        self.assertTrue(read(dict(command, command='cat "' + windows + '"'))["loaded"])
        self.assertTrue(read(dict(command, command="pwd && sed -n '1,80p' " + windows))["loaded"])
        self.assertTrue(read(dict(command, command="/bin/bash -lc 'cat " + windows + "'"))["loaded"])
        self.assertFalse(read(dict(command, command="echo " + windows))["loaded"])
        self.assertFalse(read(dict(command, command="cat " + windows + ".bak"))["loaded"])
        self.assertFalse(read(dict(command, command=f"cat other && echo {path}"))["loaded"])
        self.assertFalse(read(command, "item.started")["loaded"])
        self.assertFalse(read(dict(command, exit_code=1))["loaded"])
        for bad in ("echo " + path, "ls " + path, "cat SKILL.md", "cat " + path + ".bak"):
            self.assertFalse(read(dict(command, command=bad))["loaded"])
        self.assertFalse(read(dict(type="agent_message", text="cat " + path))["loaded"])
        self.assertTrue(read(dict(type="skill_loaded", skill_name="test"))["loaded"])
        self.assertFalse(read(dict(type="skill_loaded", name="other"))["loaded"])
        self.assertIsNone(read(command)["input_tokens"])
        for item in (dict(type="request_user_input"), dict(type="mcp_tool_call", tool="AskUserQuestion"),
                     dict(type="tool_call", name="ask_question")):
            result = read(item)
            self.assertTrue(result["native_question"])
            self.assertTrue(result["text_question"])
            self.assertFalse(result["text_fallback"])
        self.assertTrue(read(command)["text_fallback"])
        self.assertTrue(RUNNER.telemetry("", reply="Which size?")["text_fallback"])
        self.assertFalse(RUNNER.telemetry("", reply="1. Done.")["text_fallback"])
        for raw in ("bad", '{"type":"turn.started"}', '{"type":"turn.failed"}'):
            with self.assertRaises(RUNNER.Unmeasured):
                RUNNER.telemetry(raw, "test")

    def test_matrices(self):
        prompts = RUNNER.load_json(ROOT / "tests/behavior/trigger-prompts.json")["prompts"]
        self.assertEqual(len(prompts), len({p["prompt"] for p in prompts}))
        self.assertEqual(len(prompts), len({p["id"] for p in prompts}))
        for split, n in (("primary", 12), ("held-out", 3)):
            for category in ("task", "prescribed-method", "general-question", "ambiguous", "chat"):
                self.assertGreaterEqual(sum(p["split"] == split and p["category"] == category for p in prompts), n)
        primary, held = [RUNNER.comparison_cases(ROOT, suite, None) for suite in RUNNER.GENERAL_SUITES]
        self.assertEqual(len(primary), len(held))
        self.assertEqual(len(primary), len({c["id"] for c in primary}))
        for domain in ("coding", "everyday", "data"):
            for group in "abc":
                group_cases = [c for c in primary if c["group"] == group and c["domain"] == domain]
                self.assertGreaterEqual(len(group_cases), 4)
                if group != "a":
                    self.assertEqual({c["action"] for c in group_cases}, {"act"})
        for case, other in zip(primary, held):
            self.assertNotEqual(case["turns"][0]["user"], other["turns"][0]["user"])
            self.assertEqual(dict(case, turns=other["turns"]), other)
            self.assertEqual(dict(case["turns"][0], user=other["turns"][0]["user"]), other["turns"][0])

    def test_trigger_fake_command(self):
        with tempfile.TemporaryDirectory() as raw:
            base = Path(raw)
            fake = base / "fake.py"
            fake.write_text(r'''
import json, sys
from pathlib import Path
import time
time.sleep(0.08)
assert sys.stdin.read() == "What is a list?"
path = Path(".agents/skills/you-suck-at-prompting/SKILL.md")
assert path.is_file()
assert not Path("input.txt").exists()
if Path("AGENTS.md").exists():
    assert Path("AGENTS.md").read_text().strip() == sys.argv[1]
    print(json.dumps(dict(type="item.completed", item=dict(type="command_execution",
                          command="cat " + str(path), exit_code=0))))
    print(json.dumps(dict(type="item.completed", item=dict(type="request_user_input"))))
print(json.dumps(dict(type="item.completed", item=dict(type="agent_message", text="1. Which list?"))))
print(json.dumps(dict(type="turn.completed", usage=dict(input_tokens=19, output_tokens=4))))
''', encoding="utf-8")
            run = base / "run"
            argv = ["trigger", "--root", str(ROOT), "--run-dir", str(run), "--with-instructions-snippet",
                    "--variant", "base=HEAD", "--variant", "path=path:" + str(ROOT / RUNNER.RUNTIME_PREFIX),
                    "--host", "fake", "--cli-version", "1", "--cmd",
                    f'"{sys.executable}" -B "{fake}" "{RUNNER.SNIPPET}"']
            data = dict(prompts=[dict(id="list", category="coding", prompt="What is a list?", split="primary")])
            with mock.patch.object(RUNNER, "load_json", return_value=data), mock.patch("builtins.print"):
                self.assertEqual(RUNNER.main(argv + ["--jobs", "4", "--long-run", "--budget", "4001"]), 0)
                report = json.loads((run / "trigger.json").read_text())
                with mock.patch.object(RUNNER.Model, "invoke", side_effect=AssertionError("repeated call")):
                    self.assertEqual(RUNNER.main(argv + ["--long-run", "--budget", "4001"]), 0)
            resumed = RUNNER.load_json(run / "trigger.json")
            self.assertEqual(report["session_seconds"], resumed["session_seconds"])
            self.assertGreater(report["session_seconds"], report["wall_seconds"])
            self.assertAlmostEqual(sum(row["wall_seconds"] for row in report["rows"]), report["session_seconds"])
            self.assertTrue(report["long_run"])
            self.assertEqual(report["budget_seconds"], 4001)
            self.assertEqual(report["rows"], resumed["rows"])
            self.assertEqual(report["hosts"]["codex"], "unmeasured")
            self.assertEqual(report["cli_version"], "1")
            self.assertEqual(len(report["rows"]), 8)
            for row in report["rows"]:
                self.assertEqual((row["input_tokens"], row["output_tokens"]), (19, 4))
                self.assertGreater(row["wall_seconds"], 0)
            for label in ("base", "path"):
                plain = report["summary"][label]["coding"]
                extra = report["summary"][label + "+snippet"]["coding"]
                self.assertEqual((plain["rate"], extra["rate"]), (0, 1))
                self.assertEqual(plain["questions"]["text_fallback"], 2)
                self.assertEqual(extra["questions"]["native"], 2)

    def test_general_fake_command(self):
        with tempfile.TemporaryDirectory() as raw:
            base = Path(raw)
            root = base / "repo"
            subprocess.run(["git", "clone", "-q", "--local", "--no-hardlinks", str(ROOT), str(root)], check=True)
            path = Path("tests/behavior/general-question.json")
            data = RUNNER.load_json(ROOT / path)
            data["cases"] = [data["cases"][i] for i in (0, 4, 8)]
            (root / path).write_text(json.dumps(data), encoding="utf-8")
            fake = base / "fake.py"
            fake.write_text(METHOD_JUDGE + '''
    count = 1
else:
    off = "No project skills" in text
    assert off or Path(".cursor/skills/you-suck-at-prompting/SKILL.md").read_text() in text
    answer = "OK" if off else "Done"
    count = len(answer)
    if not off and "len([])" in text:
        print(json.dumps(dict(type="item.completed", item=dict(type="tool_call", name="AskUserQuestion"))))
print(json.dumps(dict(type="turn.completed", usage=dict(output_tokens=count))))
Path(sys.argv[1]).write_text(answer)
''', encoding="utf-8")
            cmd = f'"{sys.executable}" -B "{fake}" {{output}}'
            argv = ["compare", "--root", str(root), "--old", "HEAD", "--suite", "general-question",
                    "--samples", "1", "--seed", "42", "--run-dir", str(base / "run")]
            with mock.patch.dict(os.environ, YSAP_MODEL_CMD=cmd), mock.patch("builtins.print") as output:
                self.assertEqual(RUNNER.main(argv), 1)
            report = json.loads(output.call_args.args[0])
            self.assertEqual(report["unmeasured"], 0)
            metrics = report["metrics"]["new"]["all"]
            self.assertEqual(metrics["catch_rate"]["mean"], 1)
            self.assertEqual(metrics["unnecessary_question_rate"]["mean"], .5)
            self.assertEqual(metrics["c_unnecessary_question_rate"]["mean"], 0)
            self.assertEqual(metrics["added_chars"]["mean"], 2)
            self.assertEqual(metrics["added_tokens"]["mean"], 2)
            self.assertEqual(metrics["added_wall_seconds"]["n"], 3)
            self.assertEqual(report["questions"]["new"]["native"], 1)


CLAUDE_STREAM = [
    {"type": "system", "subtype": "hook_started"},
    {"type": "system", "subtype": "init", "tools": ["Read", "Skill", "AskUserQuestion"],
     "skills": ["example", "builtin"]},
    {"type": "assistant", "message": {"content": [
        {"type": "thinking", "thinking": "ignored"},
        {"type": "tool_use", "name": "Skill", "input": {"skill": "example"}},
        {"type": "tool_use", "name": "AskUserQuestion", "input": {}},
        {"type": "text", "text": "ignored"}]}},
    {"type": "user", "message": {"content": [{"type": "tool_result"}]}},
    {"type": "result", "result": "Which one?", "is_error": False, "duration_ms": 501,
     "total_cost_usd": 0.01, "usage": {"input_tokens": 7, "cache_creation_input_tokens": 11,
                                     "cache_read_input_tokens": 13, "output_tokens": 5}},
]


class HostAndJudgeTests(unittest.TestCase):
    def test_builtin_commands(self):
        parser = RUNNER.build_parser()
        with mock.patch.dict(os.environ, YSAP_MODEL_CMD="", YSAP_JUDGE_CMD=""), mock.patch.object(
                subprocess, "check_output", return_value="codex-cli 1.0"):
            args = parser.parse_args(["compare", "--host", "claude-code", "--model", "opus",
                                      "--old", "HEAD", "--run-dir", "unused", "--judge", "codex-low",
                                      "--agreement-judge", "codex-high"])
            model = RUNNER.configured_model(args)
            self.assertEqual(model.details["judge"]["host"], "codex")
            self.assertEqual(model.details["judge"]["cli_version"], "codex-cli 1.0")
            self.assertIn("-c model_reasoning_effort=low", model.commands["judge"])
            self.assertIn("-c model_reasoning_effort=high", model.commands["agreement"])
            self.assertIn("--model opus", model.command)
            self.assertIn("--output-format text", model.command)
            with tempfile.TemporaryDirectory() as raw, mock.patch.object(subprocess, "run") as invoke:
                invoke.return_value = subprocess.CompletedProcess([], 0, "ok", "")
                project = Path(raw)
                model.invoke(project, project, "hello", 5)
                self.assertIn("--safe-mode", invoke.call_args.args[0])
                (project / ".claude/skills").mkdir(parents=True)
                model.invoke(project, project, "hello", 5)
                self.assertNotIn("--safe-mode", invoke.call_args.args[0])
            args = parser.parse_args(["trigger", "--host", "claude-code", "--run-dir", "unused"])
            command = RUNNER.configured_model(args).command
            self.assertEqual(shlex.split(command), [
                "claude", "-p", "--output-format", "stream-json", "--verbose", "--setting-sources",
                "project", "--strict-mcp-config", "--model", "sonnet", "--no-session-persistence",
                "--disallowedTools", "Write Edit Bash"])

    def test_stream_json(self):
        def parse(events):
            return RUNNER.telemetry("\n".join(map(json.dumps, events)), "example")

        row = parse(CLAUDE_STREAM)
        self.assertTrue(row["loaded"] and row["native_question"] and row["tool_exposed"])
        self.assertFalse(row["text_fallback"])
        self.assertEqual((row["input_tokens"], row["output_tokens"]), (31, 5))
        self.assertEqual(row["input_token_breakdown"], {k: v for k, v in CLAUDE_STREAM[-1]["usage"].items()
                                                       if k != "output_tokens"})
        read = dict(type="tool_use", name="Read", input=dict(file_path=".claude/skills/example/SKILL.md"))
        events = [dict(CLAUDE_STREAM[1], tools=["Read"]),
                  dict(type="assistant", message=dict(content=[read])), CLAUDE_STREAM[-1]]
        self.assertTrue(parse(events)["loaded"])
        self.assertFalse(parse(events)["tool_exposed"])
        self.assertTrue(parse(events)["text_fallback"])
        read["input"]["file_path"] += ".bak"
        self.assertFalse(parse(events)["loaded"])
        for bad in (events[:-1], events[:-1] + [dict(events[-1], is_error=True)]):
            with self.assertRaises(RUNNER.Unmeasured):
                parse(bad)

    def test_claude_trigger_and_report(self):
        with tempfile.TemporaryDirectory() as raw:
            base = Path(raw)
            run = base / "trigger"
            fake = base / "trigger.py"
            fake.write_text(r'''
import json, sys
from pathlib import Path
assert sys.stdin.read() == "List?"
assert Path(".claude/skills/you-suck-at-prompting/SKILL.md").is_file()
assert not Path("AGENTS.md").exists()
events = json.loads(sys.argv[1])
if Path("CLAUDE.md").exists():
    assert Path("CLAUDE.md").read_text().strip() == sys.argv[2]
    events[2]["message"]["content"][1]["input"]["skill"] = "you-suck-at-prompting"
for event in events:
    print(json.dumps(event))
''', encoding="utf-8")
            cmd = shlex.join([sys.executable, "-B", str(fake), json.dumps(CLAUDE_STREAM), RUNNER.SNIPPET])
            data = dict(prompts=[dict(id="list", category="coding", prompt="List?", split="primary")])
            with mock.patch.object(RUNNER, "load_json", return_value=data), mock.patch("builtins.print"):
                self.assertEqual(RUNNER.main(["trigger", "--run-dir", str(run), "--samples", "1",
                                              "--host", "claude-code", "--cmd", cmd, "--with-instructions-snippet",
                                              "--unavailable", "cursor=no account"]), 0)
            path = run / "trigger.json"
            result = RUNNER.load_json(path)
            self.assertEqual(result["model"], "sonnet")
            self.assertEqual(result["tools"], ["AskUserQuestion", "Read", "Skill"])
            self.assertEqual(result["unavailable"]["cursor"], "no account")
            self.assertEqual(result["summary"]["current"]["all"]["rate"], 0)
            self.assertEqual(result["summary"]["current+snippet"]["all"]["rate"], 1)
            compare = base / "results.json"
            stats = dict(catch_rate=dict(mean=.25), b_unnecessary_question_rate=dict(mean=0),
                         c_unnecessary_question_rate=dict(mean=.5))
            RUNNER.checkpoint(compare, dict(host="codex", role="compare", suite="general-question",
                              summary=dict(unmeasured=2, metrics=dict(new=dict(all=stats)),
                                           agreement=dict(agreement=.5, measured=4, kappa=0))))
            out = base / "table.md"
            argv = ["report", "--inputs", str(path), str(compare), "--out", str(out)]
            self.assertEqual(RUNNER.main(argv), 0)
            table = out.read_bytes()
            self.assertIn(b"current+snippet | 100.0%", table)
            self.assertIn(b"25.0% | 0.0% | 50.0%", table)
            self.assertIn(b"n=4, kappa 0.000", table)
            self.assertIn(b"| 2 |", table)
            RUNNER.main(argv)
            self.assertEqual(out.read_bytes(), table)

    def test_judge_retry_and_resume(self):
        with tempfile.TemporaryDirectory() as raw:
            base = Path(raw)
            root, run = base / "repo", base / "run"
            subprocess.run(["git", "clone", "-q", "--local", "--no-hardlinks", str(ROOT), str(root)], check=True)
            fake = base / "fake.py"
            fake.write_text(FAKE_MODEL.replace(".cursor", ".claude").replace(
                "if mode == \"error\":", r'''
assert (mode == "model") != text.startswith("Review anonymized")
marker = Path(__file__).with_name(mode)
if not marker.exists():
    marker.touch()
    if mode == "model":
        sys.exit(1)
    if mode == "judge":
        Path(output).write_text("invalid")
        sys.exit()
if mode == "error":'''), encoding="utf-8")

            def command(role):
                return f'"{sys.executable}" -B "{fake}" {role} {{output}}'

            argv = ["compare", "--host", "claude-code", "--cmd", command("model"), "--root", str(root),
                    "--old", "HEAD", "--case", "strict-json", "--samples", "1", "--text-only",
                    "--run-dir", str(run), "--agreement-judge", "codex-low"]
            with mock.patch.dict(os.environ, YSAP_JUDGE_CMD=command("judge")), mock.patch.dict(
                    RUNNER.JUDGES, {"codex-low": command("other")}), mock.patch("builtins.print") as output:
                self.assertEqual(RUNNER.main(argv), 0)
                files = json.loads(output.call_args.args[0])["files"]
                data = RUNNER.load_json(Path(files[0]))
                self.assertIn("Same-family judging", Path(files[1]).read_text(encoding="utf-8"))
                self.assertEqual(data["judge"], RUNNER.load_json(run / "plan.json")["judge"])
                self.assertNotEqual(data["judge"]["command_hash"], data["command_hash"])
                self.assertEqual(data["summary"]["retries"], dict(model=1, judge=1, agreement=0))
                self.assertEqual(data["summary"]["cross_judge"]["by_pair"]["old/new"]["measured"], 1)
                self.assertTrue((base / "other").exists())
                with mock.patch.object(RUNNER.Model, "invoke", side_effect=AssertionError("repeated")):
                    self.assertEqual(RUNNER.main(argv), 0)
                    resumed = RUNNER.load_json(Path(json.loads(output.call_args.args[0])["files"][0]))
                    self.assertEqual(resumed["rows"], data["rows"])
                    with self.assertRaisesRegex(ValueError, "resume"):
                        RUNNER.main(argv + ["--judge-cmd", command("other")])

    def test_agreement(self):
        reviews = [dict(pair="old/new", original=a, swapped=b, cross=a)
                   for a, b in [("old", "old"), ("new", "new"), ("new", "old"), ("old", "old")]]
        reviews.append(dict(pair="old/off", original="tie", swapped="tie"))
        stat = RUNNER.agreement_summary([dict(reviews=reviews)], "swapped", "cross")
        self.assertEqual(stat["measured"], 4)
        self.assertEqual(stat["unmeasured"], 1)
        self.assertEqual(stat["agreement"], .75)
        self.assertEqual(stat["by_pair"]["old/new"]["kappa"], .5)
        self.assertIsNone(stat["by_pair"]["old/off"]["kappa"])

    def test_retry_limits(self):
        for reason, calls in [("timeout", 1), ("command failed", 2), ("empty output", 2)]:
            with self.subTest(reason=reason), tempfile.TemporaryDirectory() as raw:
                run = Path(raw)
                args = RUNNER.build_parser().parse_args(["trigger", "--run-dir", raw])
                model = RUNNER.Model(10, 100, "offline")
                model.start(run, args, {})
                project = run / "project"
                project.mkdir()
                with mock.patch.object(model, "invoke", side_effect=RUNNER.Unmeasured(reason)) as invoke:
                    with self.assertRaisesRegex(RUNNER.Unmeasured, reason):
                        model.execute(lambda i: model.call(project, "prompt", i), [1])
                    self.assertEqual(invoke.call_count, calls)


if __name__ == "__main__":
    unittest.main()
