# -*- coding: utf-8 -*-
"""Runnable standalone example: 3-model symbiotic round with streamlining tie-break."""

from __future__ import annotations

import json
from pathlib import Path
import sys
import tempfile

PKG_DIR = Path(__file__).resolve().parent.parent
if str(PKG_DIR) not in sys.path:
    sys.path.insert(0, str(PKG_DIR))

from evosymbex import EvolutionProposal, EvosymbexLoop


def main() -> int:
    with tempfile.TemporaryDirectory() as tmpd:
        root = Path(tmpd)
        repo = root / "demo_repo"
        repo.mkdir(parents=True)
        target = repo / "solver.txt"
        target.write_text("BASELINE_SOLVER\n", encoding="utf-8")

        def measure(rp: Path) -> dict[str, float]:
            txt = (rp / "solver.txt").read_text(encoding="utf-8")
            if "LEAN_OK" in txt or "VERBOSE_OK" in txt:
                return {"quality_score": 96.0, "tests_pass_pct": 100.0}
            if "BROKEN" in txt:
                return {"quality_score": 25.0, "tests_pass_pct": 40.0}
            return {"quality_score": 70.0, "tests_pass_pct": 100.0}

        loop = EvosymbexLoop(repo, state_dir=root / "state")
        result = loop.run_symbiotic_round(
            [
                EvolutionProposal(
                    problem_class="demo_round",
                    title="Verbose valid candidate",
                    rationale="Reaches quality 96 with extra boilerplate",
                    predicted_outcome="quality 96",
                    proposer_id="model_alpha",
                    mutations={"solver.txt": "VERBOSE_OK\n" + ("# boilerplate\n" * 24)},
                    invariant_floors={"tests_pass_pct": 100.0},
                ),
                EvolutionProposal(
                    problem_class="demo_round",
                    title="Lean streamlined candidate",
                    rationale="Reaches the same quality 96 with minimal footprint",
                    predicted_outcome="quality 96, fewer bytes",
                    proposer_id="model_beta",
                    mutations={"solver.txt": "LEAN_OK\n"},
                    invariant_floors={"tests_pass_pct": 100.0},
                ),
                EvolutionProposal(
                    problem_class="demo_round",
                    title="Broken shortcut",
                    rationale="Drops invariant below 100%",
                    predicted_outcome="Must be rolled back and recorded as dead-end",
                    proposer_id="model_gamma",
                    mutations={"solver.txt": "BROKEN\n"},
                    invariant_floors={"tests_pass_pct": 100.0},
                ),
            ],
            measure_fn=measure,
        )
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result["decision"] == "ROUND_WINNER_COMMITTED" else 2


if __name__ == "__main__":
    raise SystemExit(main())
