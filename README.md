<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/OMNISAVALON/evosymbex/main/assets/evosymbex_hero_dark.jpg">
    <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/OMNISAVALON/evosymbex/main/assets/evosymbex_hero_light.jpg">
    <img src="https://raw.githubusercontent.com/OMNISAVALON/evosymbex/main/assets/evosymbex_hero_light.jpg" alt="Evosymbex — Optical Toroidal Symbiotic Evolution Sculpture" width="100%">
  </picture>
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/OMNISAVALON/evosymbex/main/assets/evosymbex_logo_dark.jpg">
    <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/OMNISAVALON/evosymbex/main/assets/evosymbex_logo_light.jpg">
    <img src="https://raw.githubusercontent.com/OMNISAVALON/evosymbex/main/assets/evosymbex_logo_light.jpg" alt="Evosymbex Master Emblem" width="108">
  </picture>
</p>

<h1 align="center">Evosymbex (<code>evosymbex</code> / <code>esx</code>)</h1>

<p align="center">
  <strong>Zero-dependency verifiable symbiotic evolution loop for any AI model, agent harness, or codebase.</strong><br>
  <em>Замкнутый контур верифицируемой симбиотической эволюции без внешних зависимостей, без Git в рантайме и без слепого доверия «самооценке» моделей.</em>
</p>

<p align="center">
  <a href="https://pypi.org/project/evosymbex/"><img src="https://img.shields.io/badge/PyPI-evosymbex%20v1.4.1-D9B566?style=flat-square&labelColor=12151C" alt="PyPI v1.4.1"></a>
  <a href="https://github.com/OMNISAVALON/evosymbex/actions/workflows/publish-pypi.yml"><img src="https://img.shields.io/badge/CI-GitHub%20Actions-42D68A?style=flat-square&labelColor=12151C" alt="CI"></a>
  <a href="https://pypi.org/project/evosymbex/"><img src="https://img.shields.io/badge/Python-3.10%2B-EAE6DC?style=flat-square&labelColor=12151C" alt="Python 3.10+"></a>
  <a href="LICENSE.md"><img src="https://img.shields.io/badge/License-Apache--2.0-C9A24E?style=flat-square&labelColor=12151C" alt="Apache-2.0"></a>
  <a href="https://doi.org/10.5281/zenodo.25640681"><img src="https://img.shields.io/badge/DOI-10.5281%2Fzenodo.25640681-6E788C?style=flat-square&labelColor=12151C" alt="Zenodo DOI"></a>
  <img src="https://img.shields.io/badge/Dependencies-0-118A50?style=flat-square&labelColor=12151C" alt="Zero Dependencies">
  <a href="https://colab.research.google.com/github/OMNISAVALON/evosymbex/blob/main/notebooks/evosymbex_colab_gpu_proof.ipynb"><img src="https://colab.research.google.com/assets/colab-badge.svg" alt="Open In Colab"></a>
</p>

---

## Install & Dual CLI Aliases

Requires **Python 3.10+**. Zero third-party packages (`dependencies = []`).

```bash
pip install evosymbex
```

Both commands invoke the exact same entry point (`evosymbex:main`):

- **`evosymbex`** — canonical name for scripts, CI pipelines, and documentation.
- **`esx`** — short alias for interactive terminal work.

Or run directly from source without installing:

```bash
python3 -B evosymbex.py --version
```

---

## Verified Telemetry & Head-to-Head Benchmark

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/OMNISAVALON/evosymbex/main/assets/evosymbex_telemetry_dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/OMNISAVALON/evosymbex/main/assets/evosymbex_telemetry_light.svg">
    <img src="https://raw.githubusercontent.com/OMNISAVALON/evosymbex/main/assets/evosymbex_telemetry_light.svg" alt="Evosymbex Web8 Optical Telemetry — Head-to-Head vs Naive Loop, 5-Trit Base-3 LUT, Adaptive Output Gate, Sparse Top-K Aperture" width="100%">
  </picture>
</p>

| Metric (identical 10-step candidate stream) | Naive Unchecked Loop | `Evosymbex` (`v1.1.0`) |
| :--- | :---: | :---: |
| **Final invariant survival** | `0.0%` | **`100.0%`** |
| **Silent regressions shipped** | `3` | **`0`** |
| **Unsafe `eval()` patches accepted** | `1` | **`0`** |
| **Runtime crashes left on disk** | `1` | **`0`** |
| **Dead ends skipped (`0` verifier calls)** | `0` | **`2`** |
| **Byte-exact `ChronoVault` rollback** | none | **`~11–14 ms`** |
| **Tied-quality selection (steps 7–8)** | bloated file | **compact winner (`tie-break`)** |
| **Subtractive simplification (steps 9–10)** | over-trimmed to `0%` | **`MINIMAL_WORKING_BOUNDARY_FOUND` (`-23 B`, `45 B` valid)** |
| **Isolated ablation matrix** | none | **`1/1` dead-weight patch caught (`zero_residual_disk_mutation=True`)** |

### Live GPU Proof (Google Colab)

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/OMNISAVALON/evosymbex/blob/main/notebooks/evosymbex_colab_gpu_proof.ipynb)

#### 1. `Qwen/Qwen4-35B-A3B` on `NVIDIA L4` (`Evosymbex v1.4.1`, `FAST_PROOF`, `4` rounds)

Flagship-hard suite (`benchmarks/llm_flagship_hard_suite.jsonl`, `seed=42`, `Apache-2.0`, peak **`21.44 / 22.03 GB VRAM`**, `runtime = 5048.51s` / `84.1 min`, `0` errors). Signed receipt: [qwen4_35b_a3b_nvidia_l4_fast_proof_v141.json](benchmarks/results/qwen4_35b_a3b_nvidia_l4_fast_proof_v141.json) (`AGLS-432-Phi`: `b976bf7b959fb02b…`).

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/OMNISAVALON/evosymbex/main/benchmarks/results/qwen4_35b_a3b_nvidia_l4_fast_proof_v141_dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/OMNISAVALON/evosymbex/main/benchmarks/results/qwen4_35b_a3b_nvidia_l4_fast_proof_v141_light.svg">
    <img src="https://raw.githubusercontent.com/OMNISAVALON/evosymbex/main/benchmarks/results/qwen4_35b_a3b_nvidia_l4_fast_proof_v141_light.svg" alt="Evosymbex v1.4.1 vs Naive on Qwen/Qwen4-35B-A3B (NVIDIA L4)" width="100%">
  </picture>
</p>

| Metric (`24` holdout tasks, `seed=42`) | Base Gen-0 | Naive Blind (`4` runs) | **`Evosymbex v1.4.1` (`4` runs)** |
| :--- | :---: | :---: | :---: |
| **`holdout_pass_rate`** | `41.18%` | `5.88%` *(collapsed)* | **`82.35%`** *(`+76.47%` vs Naive)* |
| **`code_pass_rate`** | `10.0%` | `0.0%` *(zeroed)* | **`80.0%`** *(`×8.0` vs Base)* |
| **`json_pass_rate`** | `85.71%` | `14.29%` | **`85.71%`** *(held)* |
| **`invariant_survival_rate`** | `20.0%` | `90.0%` | **`100.0%`** *(`expand_dimension` R4)* |
| **`retention_general_score`** | `85.71%` | `42.86%` *(forgetting)* | **`100.0%`** *(`+14.29%` vs Base)* |
| **Volumetric Balance (`ЗОМ-432`)** | Ω `0.231` / G `0.358` | — | **Ω `0.846` (`×3.66`) / G `0.0515` (`7×` flatter)** |

#### 2. `microsoft/bitnet-b1.58-2B-4T-bf16` on `NVIDIA L4` (`Evosymbex v1.4.1`, `FULL_EVOLUTION`, `10` rounds)

Native 1.58-bit ternary suite (`benchmarks/llm_holdout_suite.jsonl`, `seed=42`, `MIT`, peak **`9.24 / 22.03 GB VRAM`**, `runtime = 3828.76s` / `63.8 min`, `0` errors). Signed receipt: [bitnet_1_58_2b_nvidia_l4_full_evolution_v141.json](benchmarks/results/bitnet_1_58_2b_nvidia_l4_full_evolution_v141.json) (`AGLS-432-Phi`: `2a6078da5287685e…`).

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/OMNISAVALON/evosymbex/main/benchmarks/results/bitnet_1_58_2b_nvidia_l4_full_evolution_v141_dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/OMNISAVALON/evosymbex/main/benchmarks/results/bitnet_1_58_2b_nvidia_l4_full_evolution_v141_light.svg">
    <img src="https://raw.githubusercontent.com/OMNISAVALON/evosymbex/main/benchmarks/results/bitnet_1_58_2b_nvidia_l4_full_evolution_v141_light.svg" alt="Evosymbex v1.4.1 vs Naive on microsoft/bitnet-b1.58-2B-4T-bf16 (NVIDIA L4)" width="100%">
  </picture>
</p>

| Metric (`24` holdout tasks, `seed=42`) | Base Gen-0 | Naive Blind (`10` runs) | **`Evosymbex v1.4.1` (`10` runs)** |
| :--- | :---: | :---: | :---: |
| **`holdout_pass_rate`** | `58.82%` | `58.82%` *(dipped to `35.29%`)* | **`76.47%`** *(`+17.65%` vs Base & Naive)* |
| **`code_pass_rate`** | `40.0%` | `40.0%` | **`70.0%`** *(`+30.0%`)* |
| **`json_pass_rate`** | `85.71%` | `85.71%` *(dipped to `14.29%`)* | **`85.71%`** *(stable)* |
| **`invariant_survival_rate`** | `80.0%` | `100.0%` | **`100.0%`** |
| **`retention_general_score`** | `57.14%` | `57.14%` *(dipped to `42.86%`)* | **`57.14%`** *(`0` forgetting; R1 Pareto `71.43%`)* |
| **Output length / Vol Balance** | `30.42 tok` / Ω `0.533` | `16.38 tok` | **`17.04 tok` (`-44.0%`) / Ω `0.685` (`×1.29`), G `0.1042` (`1.36×` flatter)** |

#### Prior Baseline: `microsoft/bitnet-b1.58-2B-4T-bf16` on `NVIDIA L4` (`Evosymbex v1.2.1`)

Head-to-head run on the frozen 48-task suite (`benchmarks/llm_holdout_suite.jsonl`, `seed=42`, `peak VRAM = 9.3 GB`, `runtime = 2292.98s`). Signed receipt: [bitnet_1_58_2b_l4_proof_results.json](benchmarks/results/bitnet_1_58_2b_l4_proof_results.json) (`AGLS-432-Phi`: `f9e7d3063f3ed1cba0dd69c2b8ffaff232d0b672ed21654845336f5f7e247b1a`).

<p align="center">
  <img src="https://raw.githubusercontent.com/OMNISAVALON/evosymbex/main/benchmarks/results/bitnet_1_58_2b_l4_proof_chart.png" alt="Evosymbex v1.2.1 vs Naive on microsoft/bitnet-b1.58-2B-4T-bf16 (NVIDIA L4)" width="100%">
</p>

| Metric (`24` holdout tasks, `seed=42`) | Base Gen-0 | Naive Blind (`6` runs) | `Evosymbex v1.2.1` (`6` runs) |
| :--- | :---: | :---: | :---: |
| **Total holdout tasks passed (`code+JSON+RU/UA/CS/EN`)** | `14 / 24 (58.3%)` | `16 / 24 (66.7%)` | **`17 / 24 (70.8%)`** |
| **Primary `holdout_pass_rate` (`code+JSON`)** | `58.82%` | `70.59%` *(crashed to `47.06%` on R2)* | **`70.59%` (`+11.77%`, `0` collapses)** |
| **Strict JSON schema (`json_pass_rate`)** | `85.71%` | `71.43%` *(`-14.28%` regression)* | **`85.71%` (`+14.28%` vs Naive)** |
| **Multilingual retention (`RU/UA/CS/EN`)** | `57.14%` | `57.14%` *(crashed to `28.57%` on R2)* | **`71.43%` (`+14.29%` anti-forgetting)** |
| **Code pass (`code_pass_rate`)** | `40.0%` | `70.0%` | **`60.0%` (`+20.0%` vs Base)** |
| **AST invariant survival** | `80.0%` | `100.0%` | **`90.0%` (`+10.0%` vs Base)** |
| **Peak VRAM / Adapter footprint** | `— / 0 KB` | `9.3 GB / 101.3 MB` | **`9.3 GB / 101.3 MB` (`0` errors)** |

Reproducible head-to-head notebook pitting **Naive Greedy Tuning** against **`EvosymbexLoop` (`v1.2.1`, baseline-anchored floors + underfit-aware `AdaptiveRecipeSynthesizer` + zero-duplicate rollback exploration + single-host `rslora` with exact LoRA weight rollback & batched KV-cache eval)** across two frozen **48-task suites** (`24` `train_pool` + `24` `holdout_eval`, RU/UA/CS/EN):
- `benchmarks/llm_holdout_suite.jsonl` — default suite for compact `2B` models (`BITNET_1_58_2B`, `QWEN3_5_2B`).
- `benchmarks/llm_flagship_hard_suite.jsonl` — flagship-hard suite auto-selected for `QWEN4_35B_A3B` (stack VM, CRC3 trits, HLC, 3-tier Pareto, Kahn DAG waves, nested JSON transforms).

Switch tracks in one line:

- **`TRACK = "BITNET_1_58_2B"`** — **Step B default (`L4`)**: `microsoft/bitnet-b1.58-2B-4T-bf16` (`MIT`, native 1.58-bit ternary master weights) for laptop/phone deployment.
- **`TRACK = "QWEN4_35B_A3B"`** — **Step A Flagship Hard (`A100`)**: `unsloth/Qwen4-35B-A3B-unsloth-bnb-4bit` (`Apache-2.0`, MoE ~35B / ~3.8B active + ~20.5B Engram PLE, 1M context).
- **`TRACK = "QWEN3_5_2B"`** — Compact crystal `Qwen/Qwen3.5-2B` (`Apache-2.0`, hybrid Gated DeltaNet, 262K context, 201 languages).

---

## Why Evosymbex Exists

Code generation and model iteration now move faster than human review. Most self-improvement loops either trust the same model to grade itself or bloat the repository with unchecked patches. **Evosymbex** turns improvement into a small, auditable, model-agnostic contract built on three cellular endosymbiosis principles:

| Principle | Mechanism |
| :--- | :--- |
| **1. Specialized Organelles** | External models, verifiers, membranes, and tools attach via `OrganelleSpec` over a strict JSON/CLI contract without swelling a central codebase. |
| **2. Genome Streamlining** | When two valid proposals tie on verified quality, Pareto selection breaks ties in favor of the **smaller byte footprint**. |
| **3. Multi-Model Symbiotic Rounds** | Competing proposals run from the exact same untouched baseline with byte-exact rollback between trials. The winner commits, valid runner-ups become **`ALTERNATIVE_OUTRANKED`** lessons, and failing candidates become **`REJECT_ROLLBACK`** dead-end cards so no future model repeats them. |

### New in `v1.4.1` (Temporal Horizon, Sovereign Reciprocity & Benchmark Non-Finality)
- **`VolumetricBalanceField.assess_temporal_horizon(history_series)` & `EvosymbexLedger.assess_temporal_horizon(problem_class)`:** tracks the moving `Past ↔ Here-and-Now ↔ Future` trajectory (volumetric velocity, curvature, $\Phi$-damped 1-step projection, `CIRCULAR_STAGNATION` detection).
- **Sovereign Reciprocity ($R = H_{\text{bal}} / \max_i u_i$) & Anti-Exploitation Guard:** distinguishes mutual balance from extractive asymmetry (`PARASITIC_EXTRACTION_RISK`), and adds the `SOVEREIGNTY_STRIP_EXPLOITATION` behavioral check in `BoundaryMembrane` (blocks attempts to disarm verification, membranes, seals, or rollback without constraining legitimate creative code).
- **Benchmark Non-Finality (`projection_blindspot_risk`, `benchmark_is_complete_truth: False`):** flags narrow 1D/2D rubrics (`NARROW_BENCHMARK_PROJECTION`) so scores are used as a regression floor, never mistaken for total capability.
- **CLI `balance --history '[...]'`** (optional `--fail-on-split` returns exit code `2` on `PARASITIC_EXTRACTION_RISK`).

### New in `v1.4.0` (Volumetric Balance & Orthogonal Expansion — `ЗОМ-432`)
- **`VolumetricBalanceField` (Law X):** measures multi-dimensional capability growth via **AM–GM geometric volume** $V_{\text{geo}} = \left(\prod u_i\right)^{1/n}$, harmonic weakest-axis bound $H_{\text{bal}}$, **Gini polarization index** $G$ (detects "mirror-pan splits" where one axis surges while another collapses), and normalized Shannon effective dimensionality $D_{\text{eff}}$.
- **Anti-Skew & Orthogonal Expansion Governance:** setting `max_skew_increase` rejects narrow-spike regressions (`DIMENSIONAL_SKEW_SPLIT`); opening a new verified dimension ($\ge 0.5$ normalized, zero regressions) is recognized as `ORTHOGONAL_DIMENSION_EXPANDED` rather than being discarded for falling outside an old flat rubric.
- **`AdaptiveRecipeSynthesizer` 5th Phase (`expand_dimension`):** when stagnation (`stagnant_rounds >= 2`) or a polarization split (`split_detected`) occurs, shifts along the Golden Ratio ($\Phi$) into a `cross_dimensional_synthesis` bridge between the strongest and weakest axes while respecting the safe `lr_bracket` ceiling.
- **New CLI subcommand (`balance`):** `evosymbex balance --metrics '{"a":0.99,"b":0.05}' --baseline '{"a":0.5,"b":0.5}'` (alias: `esx balance`, optional `--fail-on-split`).

### New in `v1.3.0` (Full-Scale Evolution)
- **4-Tier Composite Frontier Governance (`metric_weights`, `tradeoff_tolerance`):** accepts verified multi-axis gains (`COMPOSITE_FRONTIER_IMPROVED`) as long as every hard anti-forgetting floor and budget ceiling passes.
- **`ParetoFrontierArchive` (`EvosymbexLedger.update_pareto_frontier`):** keeps the non-dominated set of trade-off champions (e.g., *Pass Champion* alongside *Retention Champion*) sealed with `AGLS-432-Phi`.
- **`AdaptiveRecipeSynthesizer v1.3.0`:** Golden-Section LR bracketing (`lr_floor` / `lr_ceiling` with $\Phi = 0.618$), proportional `category_weights`, persistent failure tracking, and **2-phase Explore → Consolidate** polishing with `weight_decay` & `max_grad_norm`.
- **`BoundaryMembrane v1.3.0`:** adds 4 behavioral anti-evasion detectors (`DYNAMIC_BUILTIN_EVASION`, `ENCODED_PAYLOAD_EXECUTION`, `HIDDEN_NETWORK_EXFILTRATION`, `AI_UI_HIJACK_OVERLAY`).

### New in `v1.1.0`
- **`EvosymbexLoop.run_subtractive_simplification_pass(...)`** — trims complexity step by step until the first invariant failure, rolling back cleanly to the minimal working boundary.
- **`EvosymbexLoop.run_ablation_matrix(...)`** — evaluates each candidate patch in isolation and combined, flagging dead-weight components with zero residual disk mutation.
- **`Ternary5TritTMAC.gated_output_suppress_sinks(...)`** — pure-stdlib adaptive sigmoid output gate suppressing pathological outlier spikes (`92.31 → 1.20`, `-98.7%`).
- **Median + warm-up timing in `Ternary5TritTMAC.benchmark(...)`** and deterministic structural metrics in `_run_tmac_proof(...)` (permanently eliminates cloud CI runner scheduling jitter).
- **Dual-theme Web8 Visual System** (50% Alabaster / 50% Obsidian / Kintsugi Gold) with native `<picture>` switching and archived 2D emblem (`assets/evosymbex_emblem_2d_patch.jpg`).

---

## Quickstart Commands

| Task | Full command | Short alias |
| :--- | :--- | :--- |
| Inspect status & organelles | `evosymbex observe --repo .` | `esx observe --repo .` |
| Run one verify-or-rollback cycle | `evosymbex decide --repo . --proposal p.json --verifier-cmd "python -B verify.py"` | `esx decide --repo . --proposal p.json --verifier-cmd "python -B verify.py"` |
| Preview without touching disk | `evosymbex decide --repo . --proposal p.json --verifier-cmd "python -B verify.py" --dry-run` | `esx decide --repo . --proposal p.json --verifier-cmd "python -B verify.py" --dry-run` |
| Multi-model competitive round | `evosymbex round --repo . --proposals a.json b.json --verifier-cmd "python -B verify.py"` | `esx round --repo . --proposals a.json b.json --verifier-cmd "python -B verify.py"` |
| Built-in 5-trit LUT benchmark + proof | `evosymbex benchmark-tmac --rows 128 --cols 80 --repeats 3 --run-evolution-proof` | `esx benchmark-tmac --rows 128 --cols 80 --repeats 3 --run-evolution-proof` |
| Volumetric balance & anti-skew audit | `evosymbex balance --metrics '{"a":0.7,"b":0.65}' --baseline '{"a":0.5,"b":0.5}'` | `esx balance --metrics '{"a":0.7,"b":0.65}' --baseline '{"a":0.5,"b":0.5}'` |

### Exit Codes

| Exit Code | Meaning |
| :--- | :--- |
| `0` | `ACCEPT_RETAIN`, `ROUND_WINNER_COMMITTED`, `DRY_RUN_PREVIEW`, `SKIPPED_KNOWN_DEAD_END`, `observe`, `benchmark-tmac` |
| `2` | `REJECT_ROLLBACK`, `ROUND_NO_WINNER_RETAINED_BASELINE`, `BLOCKED_BY_MEMBRANE`, `REJECTED_PATH_VIOLATION` |

---

## Built-In Edge Density Benchmark (`5-Trit Base-3 LUT`)

Base-3 packing ($3^5 = 243 \le 256$) and zero-multiply lookup tables (LUT / T-MAC) are public mathematical methods; Evosymbex packages a clean pure-Python, zero-dependency implementation directly inside its verified evolution loop:

- **5 trits per byte (`1.6 bits/trit`, row-aligned):** **`-20.0%` vs 2-bit** and **`-80.0%` vs `int8`**.
- **243-entry lookup tables:** zero multiplications inside the inner loop directly over packed bytes (`max_abs_err ~ 1.9e-16`, `~1.5–1.7×` pure-Python speedup).

---

## Verification & Runnable Example

```bash
python3 -B -m unittest discover -s tests -v
python3 -B examples/demo_round.py
```

---

## Links & Archival Mirror

- **PyPI:** https://pypi.org/project/evosymbex/
- **GitHub:** https://github.com/OMNISAVALON/evosymbex
- **GitLab Mirror:** https://gitlab.com/omnisavalon/evosymbex
- **Hugging Face Dataset & Archives:** https://huggingface.co/datasets/OMNISAVALON/evosymbex
- **Zenodo CERN Archive (DOI):** https://doi.org/10.5281/zenodo.25447573
- **Announcement (Dev.to):** https://dev.to/omnisavalon/evosymbex-v100-zero-dependency-verifiable-symbiotic-evolution-loop-evosymbex-esx-3baa

## Краткий обзор (RU)

**Evosymbex** (`evosymbex` / `esx`) — автономный инструмент без сторонних зависимостей для верифицируемой эволюции кода, конфигов и локальных микро-ядер. Цикл: **гипотеза → снимок → проверка фактов → Парето-отбор с приоритетом компактности → фиксация либо мгновенный откат и запись тупика**. Установка: `pip install evosymbex`.

## Honest Scope & Boundaries

- Evosymbex improves **code, configs, routing, and local kernels** through deterministic external verification — it does not modify proprietary model weights.
- **Benchmark non-finality:** static benchmarks and leaderboard scores are a necessary regression floor, never the complete macro+micro truth of an $N$-dimensional core (`projection_blindspot_risk`, `benchmark_is_complete_truth: False`).
- `BoundaryMembrane` provides a lightweight static safety check; always treat `--verifier-cmd` as a trusted command configured by the operator (see [SECURITY.md](SECURITY.md)).
- Licensed under Apache-2.0 (see [LICENSE.md](LICENSE.md) and [NOTICE](NOTICE)).

<p align="center">
  <img src="https://raw.githubusercontent.com/OMNISAVALON/evosymbex/main/assets/evosymbex_emblem_2d_patch.jpg" alt="Evosymbex 2D Flat Patch Emblem" width="56"><br>
  <sub>OMNISAVALON • Integrity Seal: <code>AGLS-432-Phi</code> • Zero Telemetry • Full Spectrum</sub>
</p>
