# Evosymbex (`evosymbex` / `esx`)

**Zero-dependency verifiable symbiotic evolution loop for any AI model, agent harness, or codebase.**

*Замкнутый контур верифицируемой симбиотической эволюции без внешних зависимостей, без Git в рантайме и без слепого доверия «самооценке» моделей.*

---

## Why Evosymbex Exists

Code generation and model iteration now move faster than human verification. Most self-improvement loops either trust the same model to grade itself or bloat the repository with unchecked patches. **Evosymbex** turns improvement into a small, auditable, model-agnostic contract built on **three engineering principles of cellular endosymbiosis**:

| Principle | Engineering Mechanism |
| :--- | :--- |
| **1. Specialized Organelles (not a monolith)** | External models, verifiers, membranes, and tools attach via `OrganelleSpec` over a strict JSON/CLI contract without swelling a central codebase. |
| **2. Genome Streamlining (less is better)** | When two valid proposals achieve equal verified quality, Pareto selection breaks ties in favor of the **smaller byte footprint** (`streamlining_tiebreaker_used = true`). |
| **3. Multi-Model Symbiotic Rounds** | Competing proposals run from the exact same untouched baseline with byte-exact rollback between trials. The winner commits, valid runner-ups are stored as **`ALTERNATIVE_OUTRANKED`** lessons, and failing candidates become **`REJECT_ROLLBACK`** dead-end cards so no future model repeats them. |

---

## Install & Dual CLI Aliases

Requires **Python 3.10+**. Zero third-party packages (`dependencies = []`).

```bash
pip install ./releases/evosymbex
```

Both commands invoke the exact same entry point (`evosymbex:main`):

- **`evosymbex`** — full canonical name for scripts, CI, and documentation.
- **`esx`** — short alias for interactive terminal work.

You can also run it directly without installing:

```bash
python -B evosymbex.py --version
```

---

## Quickstart Commands

| Task | Full command | Short alias |
| :--- | :--- | :--- |
| Check status & organelles | `evosymbex observe --repo .` | `esx observe --repo .` |
| Run one verify-or-rollback cycle | `evosymbex decide --repo . --proposal p.json --verifier-cmd "python -B verify.py"` | `esx decide --repo . --proposal p.json --verifier-cmd "python -B verify.py"` |
| Preview without touching disk | `evosymbex decide --repo . --proposal p.json --verifier-cmd "python -B verify.py" --dry-run` | `esx decide --repo . --proposal p.json --verifier-cmd "python -B verify.py" --dry-run` |
| Multi-model competitive round | `evosymbex round --repo . --proposals a.json b.json c.json --verifier-cmd "python -B verify.py"` | `esx round --repo . --proposals a.json b.json c.json --verifier-cmd "python -B verify.py"` |
| Built-in 5-trit T-MAC benchmark + proof | `evosymbex benchmark-tmac --rows 128 --cols 80 --repeats 3 --run-evolution-proof` | `esx benchmark-tmac --rows 128 --cols 80 --repeats 3 --run-evolution-proof` |

### Exit Codes

| Exit Code | Meaning |
| :--- | :--- |
| `0` | `ACCEPT_RETAIN`, `ROUND_WINNER_COMMITTED`, `DRY_RUN_PREVIEW`, `SKIPPED_KNOWN_DEAD_END`, `observe`, `benchmark-tmac` |
| `2` | `REJECT_ROLLBACK`, `ROUND_NO_WINNER_RETAINED_BASELINE`, `BLOCKED_BY_MEMBRANE`, `REJECTED_PATH_VIOLATION` |

---

## Proposal & Verifier Contract

A **proposal JSON** declares exact target mutations and invariant floors:

```json
{
  "problem_class": "compact_kernel",
  "title": "Streamline module output",
  "rationale": "Match verified quality with fewer bytes",
  "predicted_outcome": "Equal score, lower target bytes",
  "proposer_id": "model_b",
  "mutations": {
    "module.txt": "LEAN_OPTIMIZED\n"
  },
  "invariant_floors": {
    "tests_pass_pct": 100.0
  }
}
```

The **verifier command** (`--verifier-cmd`) runs inside `--repo` and prints a JSON metrics object on stdout (any metric containing `loss`, `err`, `latency`, `bytes`, `size`, `noise`, `leak`, `cost`, or `fail` is automatically treated as lower-is-better; override explicitly with `higher_is_better`). If the verifier exits non-zero or raises an error, Evosymbex automatically rolls back every modified and newly created file byte-for-byte.

---

## Built-In Edge Density Benchmark (`5-trit/byte + T-MAC`)

Evosymbex ships a pure-Python ternary packing benchmark (`Ternary5TritTMAC`) demonstrating verifiable optimization:

- Packs `{-1, 0, +1}` weights at **5 trits per byte** (`1.6 bits/trit`, base-3 row-aligned): **`-20.0%` vs 2-bit** and **`-80.0%` vs `int8`**.
- Uses **243-entry lookup tables (T-MAC)** with **zero multiplications** in the inner loop directly over packed bytes (`max_abs_err ~ 1e-16`).

---

## Краткий обзор (RU)

**Evosymbex** (`evosymbex` / `esx`) — полностью автономный инструмент без сторонних зависимостей для верифицируемой эволюции кода и многомодельных решений. Он не переписывает закрытые веса облачных моделей и не обещает магии: вместо этого он защищает любой репозиторий строгим циклом **гипотеза → снимок → проверка фактов → Парето-отбор с приоритетом компактности → фиксация либо мгновенный откат и запись тупика**.

---

## Verification & Runnable Example

```bash
python -B -m unittest discover -s tests -v
python -B examples/demo_round.py
```

---

## Honest Scope & Boundaries

- Evosymbex improves **code, configs, routing, and local kernels** through deterministic external verification — it does not modify proprietary model weights.
- `BoundaryMembrane` provides a lightweight static safety check against obvious destructive patterns; always treat `--verifier-cmd` as a trusted command configured by the operator (see [SECURITY.md](SECURITY.md)).
- Licensed under Apache-2.0 (see [LICENSE.md](LICENSE.md) and [NOTICE](NOTICE)).

---

*Origin: OMNISAVALON • Integrity Seal: `AGLS-432-Phi` • Full Spectrum*
