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
            self.assertEqual(len(loop.list_organelles()), 6)
            loop.register_organelle(OrganelleSpec("custom_verifier", "verifier", "ext.py", "Custom check"))
            self.assertEqual(len(loop.list_organelles()), 7)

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
        from evosymbex import AdaptiveRecipeSynthesizer

        self.assertEqual(evosymbex.__version__, "1.2.0")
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


if __name__ == "__main__":
    unittest.main(verbosity=2)
