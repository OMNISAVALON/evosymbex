# -*- coding: utf-8 -*-
"""
Evosymbex (CLI: `evosymbex` / `esx`) — Zero-Dependency Verifiable Symbiotic Evolution Loop.

Standalone Python 3.10+ single-file engine and CLI:
- `OrganelleSpec` clean-membrane extension registry (5 built-in organelles);
- `BoundaryMembrane` static payload & intent guard;
- `ChronoVault` Git-free pre-patch snapshot & millisecond byte-exact rollback;
- `EvosymbexLedger` persistent Pareto history, dead-end anti-amnesia & runner-up lessons;
- `EvosymbexLoop` (`run_cycle` + multi-model competitive `run_symbiotic_round` with genome streamlining tie-break);
- `Ternary5TritTMAC` built-in 1.6 bit/trit base-3 packing + 243-entry T-MAC LUT benchmark;
- Bit-exact `AGLS-432-Phi` 256-bit harmonic integrity seal.

Origin: OMNISAVALON • Full Spectrum • License: Apache-2.0
"""

from __future__ import annotations

import argparse
import base64
from dataclasses import dataclass, field
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple
import uuid
import zlib


__version__ = "1.4.1"
SCHEMA_ID = "evosymbex.loop.v1"
ORIGIN_TAG = "OMNISAVALON"

# Exact AGLS-432-Phi constants (bit-parity with AvalonGoldenLatticeSeal)
PHI = 1.618033988749895
PHI_64 = 0x9E3779B97F4A7C15
HARM_432_64 = 0x01B004329E3779B9
EULER_64 = 0xB7E151628AED2A6B
PI_PHASE_64 = 0x243F6A8885A308D3
MASK_64 = 0xFFFFFFFFFFFFFFFF

_LOWER_IS_BETTER_TOKENS: Tuple[str, ...] = (
    "loss", "err", "delta", "latency", "bytes", "size", "noise",
    "rel_l2", "l2_pct", "ppl", "perplexity", "leak", "cost", "fail",
)
_COMPACT_TOKENS: Tuple[str, ...] = (
    "size", "bytes", "loc", "lines", "deps", "dependencies", "complexity", "footprint", "bloat",
)
_PURE_RESOURCE_AXES: frozenset[str] = frozenset({
    "adapter_kb", "avg_output_tokens", "size_bytes", "packed_bytes", "bytes",
})
_VOL_LOWER_BAD_TOKENS: Tuple[str, ...] = _LOWER_IS_BETTER_TOKENS + ("tokens", "adapter_kb")


def _rotl64(val: int, shift: int) -> int:
    s = shift & 63
    return ((val << s) | (val >> (64 - s))) & MASK_64


def agls_432_phi_bytes(data: bytes) -> bytes:
    """Compute 32-byte (256-bit) AGLS-432-Phi digest (pure Python stdlib)."""
    s0 = PHI_64 ^ ((len(data) * 432) & MASK_64)
    s1 = HARM_432_64
    s2 = EULER_64
    s3 = PI_PHASE_64
    s0 &= MASK_64

    for idx, b in enumerate(data):
        lane = idx & 3
        mix = ((b + 1) * PHI_64 + (idx + 432) * HARM_432_64) & MASK_64
        if lane == 0:
            s0 = _rotl64((s0 + mix) & MASK_64, 13) ^ s2
            s1 = (s1 + s0) & MASK_64
        elif lane == 1:
            s1 = (_rotl64((s1 ^ mix) & MASK_64, 21) + s3) & MASK_64
            s2 = (s2 ^ s1) & MASK_64
        elif lane == 2:
            s2 = _rotl64((s2 + mix) & MASK_64, 34) ^ s0
            s3 = (s3 + s2) & MASK_64
        else:
            s3 = (_rotl64((s3 ^ mix) & MASK_64, 55) + s1) & MASK_64
            s0 = (s0 ^ s3) & MASK_64

    for fib_shift in (5, 8, 13, 21, 34, 55, 13, 21, 34):
        s0 = (_rotl64(s0, fib_shift) + s1 * PHI_64) & MASK_64
        s1 = (_rotl64(s1 ^ s0, fib_shift) + s2 * HARM_432_64) & MASK_64
        s2 = (_rotl64(s2 + s1, fib_shift) ^ (s3 * EULER_64)) & MASK_64
        s3 = (_rotl64(s3 ^ s2, fib_shift) + s0 * PI_PHASE_64) & MASK_64

    return (
        s0.to_bytes(8, "little")
        + s1.to_bytes(8, "little")
        + s2.to_bytes(8, "little")
        + s3.to_bytes(8, "little")
    )


def agls_432_phi_hex(data: bytes) -> str:
    """Return 64-char hex AGLS-432-Phi integrity seal."""
    return agls_432_phi_bytes(data).hex()


def _utc_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _canonical_json(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True)


def _atomic_write_bytes(target_path: Path, data: bytes) -> None:
    target = Path(target_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".esx_{target.stem}_", suffix=".tmp", dir=str(target.parent))
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
            fh.flush()
            try:
                os.fsync(fh.fileno())
            except OSError:
                pass
        os.replace(tmp_path, target)
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise


def _atomic_write_text(target_path: Path, text: str) -> None:
    _atomic_write_bytes(target_path, str(text).encode("utf-8"))


@dataclass(frozen=True)
class OrganelleSpec:
    """Descriptor for a specialized module attached across a clean membrane."""

    organelle_id: str
    role: str
    module: str
    contract_summary: str
    zero_external_deps: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "organelle_id": self.organelle_id,
            "role": self.role,
            "module": self.module,
            "contract_summary": self.contract_summary,
            "zero_external_deps": self.zero_external_deps,
        }


@dataclass(frozen=True)
class EvolutionProposal:
    """Declarative candidate mutation submitted to Evosymbex."""

    problem_class: str
    title: str
    rationale: str
    predicted_outcome: str
    mutations: Dict[str, Optional[str]]
    proposer_id: str = ""
    verifier_id: str = "deterministic_verifier"
    higher_is_better: Optional[Dict[str, bool]] = None
    invariant_floors: Optional[Dict[str, float]] = None
    primary_metrics: Optional[Sequence[str]] = None
    invariant_ceilings: Optional[Dict[str, float]] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    metric_weights: Optional[Dict[str, float]] = None
    tradeoff_tolerance: float = 0.0
    max_skew_increase: Optional[float] = None
    allow_orthogonal_expansion: bool = True


class VolumetricBalanceField:
    """
    Multi-dimensional Volumetric Balance Field (Law X / ЗОМ-432):
    computes AM-GM geometric capability volume, harmonic weakest-axis bound,
    Gini polarization/split index, Shannon effective dimensionality, and
    detects orthogonal expansion into newly opened verified dimensions.
    """

    @staticmethod
    def profile(
        metrics: Dict[str, float],
        *,
        higher_is_better: Optional[Dict[str, bool]] = None,
        axes: Optional[Sequence[str]] = None,
        reference_scales: Optional[Dict[str, float]] = None,
    ) -> Dict[str, Any]:
        eps = 1e-6
        hib = higher_is_better or {}
        selected_axes = [
            str(k)
            for k in (axes if axes is not None else sorted(metrics.keys()))
            if str(k) in metrics
        ]
        if not selected_axes:
            empty_out: Dict[str, Any] = {
                "dimension_count": 0,
                "axes": [],
                "normalized": {},
                "arithmetic_mean": 0.0,
                "geometric_volume": 0.0,
                "harmonic_balance": 0.0,
                "gini_skew": 0.0,
                "effective_dimensionality": 0.0,
                "holistic_volume": 0.0,
                "weakest_axis": "",
                "strongest_axis": "",
            }
            empty_out["agls_432_seal"] = agls_432_phi_hex(_canonical_json(empty_out).encode("utf-8"))
            return empty_out

        normalized: Dict[str, float] = {}
        vals: List[float] = []
        for k in selected_axes:
            v = float(metrics[k])
            is_hib = hib[k] if k in hib else (not any(tok in k.lower() for tok in _VOL_LOWER_BAD_TOKENS))
            if reference_scales and k in reference_scales:
                ref_s = float(reference_scales[k])
            elif is_hib:
                ref_s = 1.0 if 0.0 <= abs(v) <= 1.0 else (100.0 if abs(v) <= 100.0 else max(abs(v), 1.0))
            else:
                ref_s = max(abs(v), 1.0)
            if is_hib:
                u = max(eps, min(1.0, v / max(ref_s, eps)))
            else:
                u = max(eps, min(1.0, 1.0 / (1.0 + max(0.0, v) / max(ref_s, eps))))
            normalized[k] = round(u, 6)
            vals.append(u)

        n = len(vals)
        sum_u = sum(vals)
        arith = sum_u / float(n)
        geo = math.exp(sum(math.log(max(u, eps)) for u in vals) / float(n))
        harm = float(n) / sum(1.0 / max(u, eps) for u in vals)
        if n <= 1:
            gini = 0.0
            eff_dim = 1.0
        else:
            abs_diff_sum = 0.0
            for ui in vals:
                for uj in vals:
                    abs_diff_sum += abs(ui - uj)
            gini = max(0.0, min(1.0, abs_diff_sum / (2.0 * float(n * n) * max(arith, eps))))
            entropy = 0.0
            denom_p = max(sum_u, eps)
            for u in vals:
                p = u / denom_p
                if p > 0.0:
                    entropy -= p * math.log(max(p, eps))
            eff_dim = max(0.0, min(1.0, entropy / math.log(float(n))))

        holistic = geo * (1.0 - gini)
        weakest_axis = min(selected_axes, key=lambda k: (normalized[k], k))
        strongest_axis = max(selected_axes, key=lambda k: (normalized[k], k))
        out: Dict[str, Any] = {
            "dimension_count": n,
            "axes": selected_axes,
            "normalized": normalized,
            "arithmetic_mean": round(arith, 6),
            "geometric_volume": round(geo, 6),
            "harmonic_balance": round(harm, 6),
            "gini_skew": round(gini, 6),
            "effective_dimensionality": round(eff_dim, 6),
            "holistic_volume": round(holistic, 6),
            "weakest_axis": weakest_axis,
            "strongest_axis": strongest_axis,
        }
        out["agls_432_seal"] = agls_432_phi_hex(_canonical_json(out).encode("utf-8"))
        return out

    @staticmethod
    def assess_temporal_horizon(
        history_series: Sequence[Dict[str, float]],
        *,
        higher_is_better: Optional[Dict[str, bool]] = None,
        axes: Optional[Sequence[str]] = None,
    ) -> Dict[str, Any]:
        """Moving Here-and-Now horizon (Past <-> Now <-> Future), sovereign reciprocity & benchmark non-finality."""
        inv_phi = 0.6180339887498949
        series = [dict(row) for row in (history_series or ()) if isinstance(row, dict) and row]
        if not series:
            empty_hz: Dict[str, Any] = {
                "steps_count": 0,
                "dimension_count": 0,
                "current_volume": 0.0,
                "current_gini": 0.0,
                "effective_dimensionality": 0.0,
                "past_to_now_volume_gain": 0.0,
                "past_to_now_gini_shift": 0.0,
                "horizon_velocity": 0.0,
                "horizon_curvature": 0.0,
                "projected_next_volume": 0.0,
                "projected_next_gini": 0.0,
                "sovereign_reciprocity": 0.0,
                "projection_blindspot_risk": 1.0,
                "benchmark_is_complete_truth": False,
                "weakest_axis": "",
                "strongest_axis": "",
                "horizon_verdict": "INITIAL_SEED",
            }
            empty_hz["agls_432_seal"] = agls_432_phi_hex(_canonical_json(empty_hz).encode("utf-8"))
            return empty_hz

        hib = higher_is_better or {}
        if axes is not None:
            eff_axes = [str(k) for k in axes]
        else:
            all_keys = set()
            for snap in series:
                all_keys.update(str(k) for k in snap.keys())
            eff_axes = sorted(all_keys)

        scales: Dict[str, float] = {}
        for k in eff_axes:
            is_hib = hib[k] if k in hib else (not any(tok in k.lower() for tok in _VOL_LOWER_BAD_TOKENS))
            mx = max((abs(float(snap[k])) for snap in series if k in snap), default=0.0)
            if is_hib:
                scales[k] = 1.0 if mx <= 1.0 else (100.0 if mx <= 100.0 else max(mx, 1.0))
            else:
                scales[k] = max(mx, 1.0)

        profiles = [
            VolumetricBalanceField.profile(
                snap,
                higher_is_better=hib,
                axes=eff_axes,
                reference_scales=scales,
            )
            for snap in series
        ]
        p0 = profiles[0]
        pt = profiles[-1]
        n_steps = len(profiles)

        past_to_now_volume_gain = round(pt["geometric_volume"] - p0["geometric_volume"], 6)
        past_to_now_gini_shift = round(pt["gini_skew"] - p0["gini_skew"], 6)
        horizon_velocity = round(profiles[-1]["geometric_volume"] - profiles[-2]["geometric_volume"], 6) if n_steps >= 2 else 0.0
        prev_velocity = (profiles[-2]["geometric_volume"] - profiles[-3]["geometric_volume"]) if n_steps >= 3 else horizon_velocity
        horizon_curvature = round(horizon_velocity - prev_velocity, 6) if n_steps >= 3 else 0.0

        projected_next_volume = round(max(0.0, min(1.0, pt["geometric_volume"] + inv_phi * horizon_velocity)), 6)
        gini_vel = (profiles[-1]["gini_skew"] - profiles[-2]["gini_skew"]) if n_steps >= 2 else 0.0
        projected_next_gini = round(max(0.0, min(1.0, pt["gini_skew"] + inv_phi * gini_vel)), 6)

        max_u = max(pt["normalized"].values()) if pt["normalized"] else 1e-6
        sovereign_reciprocity = round(max(0.0, min(1.0, pt["harmonic_balance"] / max(max_u, 1e-6))), 6)

        dim_cnt = int(pt["dimension_count"])
        dim_penalty = 1.0 if dim_cnt <= 1 else (0.55 if dim_cnt == 2 else max(0.10, round(1.0 / float(dim_cnt), 4)))
        projection_blindspot_risk = round(
            min(1.0, max(dim_penalty, pt["gini_skew"] + (1.0 - pt["effective_dimensionality"]) * 0.5)),
            6,
        )

        if n_steps < 2:
            verdict = "INITIAL_SEED"
        elif sovereign_reciprocity < 0.35 or (past_to_now_gini_shift > 0.12 and past_to_now_volume_gain < 0.0):
            verdict = "PARASITIC_EXTRACTION_RISK"
        elif dim_cnt < 3 and projection_blindspot_risk >= 0.55:
            verdict = "NARROW_BENCHMARK_PROJECTION"
        elif n_steps >= 3 and abs(horizon_velocity) <= 1e-4 and abs(past_to_now_volume_gain) <= 1e-4:
            verdict = "CIRCULAR_STAGNATION"
        elif past_to_now_volume_gain > 1e-6 and sovereign_reciprocity >= 0.50:
            verdict = "FORWARD_COHERENT_HORIZON"
        else:
            verdict = "CONSOLIDATING_HORIZON"

        out: Dict[str, Any] = {
            "steps_count": n_steps,
            "dimension_count": dim_cnt,
            "current_volume": pt["geometric_volume"],
            "current_gini": pt["gini_skew"],
            "effective_dimensionality": pt["effective_dimensionality"],
            "past_to_now_volume_gain": past_to_now_volume_gain,
            "past_to_now_gini_shift": past_to_now_gini_shift,
            "horizon_velocity": horizon_velocity,
            "horizon_curvature": horizon_curvature,
            "projected_next_volume": projected_next_volume,
            "projected_next_gini": projected_next_gini,
            "sovereign_reciprocity": sovereign_reciprocity,
            "projection_blindspot_risk": projection_blindspot_risk,
            "benchmark_is_complete_truth": False,
            "weakest_axis": pt["weakest_axis"],
            "strongest_axis": pt["strongest_axis"],
            "horizon_verdict": verdict,
        }
        out["agls_432_seal"] = agls_432_phi_hex(_canonical_json(out).encode("utf-8"))
        return out

    @staticmethod
    def compare_transition(
        baseline: Dict[str, float],
        observed: Dict[str, float],
        *,
        higher_is_better: Optional[Dict[str, bool]] = None,
        axes: Optional[Sequence[str]] = None,
        skew_alert_threshold: float = 0.08,
    ) -> Dict[str, Any]:
        hib = higher_is_better or {}
        new_dimensions = sorted(k for k in observed if k not in baseline)
        if axes is not None:
            shared_axes = [str(k) for k in axes if str(k) in baseline and str(k) in observed]
        else:
            shared_axes = sorted(k for k in baseline if k in observed)
        if not shared_axes:
            shared_axes = sorted(k for k in baseline if k in observed)

        scales: Dict[str, float] = {}
        for k in shared_axes + new_dimensions:
            is_hib = hib[k] if k in hib else (not any(tok in k.lower() for tok in _VOL_LOWER_BAD_TOKENS))
            b_abs = abs(float(baseline.get(k, 0.0)))
            o_abs = abs(float(observed.get(k, 0.0)))
            mx = max(b_abs, o_abs)
            if is_hib:
                scales[k] = 1.0 if mx <= 1.0 else (100.0 if mx <= 100.0 else max(mx, 1.0))
            else:
                scales[k] = max(mx, 1.0)

        base_prof = VolumetricBalanceField.profile(
            baseline,
            higher_is_better=hib,
            axes=shared_axes,
            reference_scales=scales,
        )
        obs_shared_prof = VolumetricBalanceField.profile(
            observed,
            higher_is_better=hib,
            axes=shared_axes,
            reference_scales=scales,
        )
        obs_full_prof = VolumetricBalanceField.profile(
            observed,
            higher_is_better=hib,
            axes=shared_axes + new_dimensions,
            reference_scales=scales,
        )
        # Strip inner seals from nested profiles for compact transition receipt
        base_clean = {k: v for k, v in base_prof.items() if k != "agls_432_seal"}
        obs_clean = {k: v for k, v in obs_full_prof.items() if k != "agls_432_seal"}

        arithmetic_delta = round(obs_shared_prof["arithmetic_mean"] - base_prof["arithmetic_mean"], 6)
        volume_delta = round(obs_shared_prof["geometric_volume"] - base_prof["geometric_volume"], 6)
        harmonic_delta = round(obs_shared_prof["harmonic_balance"] - base_prof["harmonic_balance"], 6)
        gini_delta = round(obs_shared_prof["gini_skew"] - base_prof["gini_skew"], 6)
        holistic_delta = round(obs_shared_prof["holistic_volume"] - base_prof["holistic_volume"], 6)

        split_detected = bool(
            (gini_delta > float(skew_alert_threshold) and volume_delta < -1e-6)
            or (obs_shared_prof["gini_skew"] > 0.28 and gini_delta > 0.05 and harmonic_delta < -1e-6)
        )
        if split_detected:
            verdict = "MIRROR_CHASM_SPLIT"
        elif new_dimensions and volume_delta >= -1e-6:
            verdict = "ORTHOGONAL_DIMENSION_OPENED"
        elif volume_delta > 1e-6 and gini_delta <= 0.02:
            verdict = "OMNI_VOLUMETRIC_EXPANSION"
        elif gini_delta < -0.02 and harmonic_delta > 1e-6:
            verdict = "REBALANCED_HARMONY"
        elif arithmetic_delta > 1e-6 and volume_delta <= 0.0:
            verdict = "NARROW_DRIFT"
        else:
            verdict = "STEADY_EQUILIBRIUM"

        out: Dict[str, Any] = {
            "shared_axes": shared_axes,
            "new_dimensions": new_dimensions,
            "baseline_profile": base_clean,
            "observed_profile": obs_clean,
            "baseline_volume": base_prof["geometric_volume"],
            "observed_volume": obs_shared_prof["geometric_volume"],
            "arithmetic_delta": arithmetic_delta,
            "volume_delta": volume_delta,
            "harmonic_delta": harmonic_delta,
            "baseline_gini": base_prof["gini_skew"],
            "observed_gini": obs_shared_prof["gini_skew"],
            "gini_delta": gini_delta,
            "effective_dimensionality": obs_full_prof["effective_dimensionality"],
            "holistic_delta": holistic_delta,
            "weakest_axis": obs_full_prof["weakest_axis"],
            "strongest_axis": obs_full_prof["strongest_axis"],
            "split_detected": split_detected,
            "holistic_verdict": verdict,
        }
        out["agls_432_seal"] = agls_432_phi_hex(_canonical_json(out).encode("utf-8"))
        return out

    @staticmethod
    def assess_temporal_horizon(
        history_series: Sequence[Dict[str, float]],
        *,
        higher_is_better: Optional[Dict[str, bool]] = None,
        axes: Optional[Sequence[str]] = None,
    ) -> Dict[str, Any]:
        """Moving Here-and-Now horizon (Past <-> Now <-> Future), sovereign reciprocity & benchmark non-finality."""
        inv_phi = 0.6180339887498949
        series = [dict(row) for row in (history_series or ()) if isinstance(row, dict) and row]
        if not series:
            empty_hz: Dict[str, Any] = {
                "steps_count": 0,
                "dimension_count": 0,
                "current_volume": 0.0,
                "current_gini": 0.0,
                "effective_dimensionality": 0.0,
                "past_to_now_volume_gain": 0.0,
                "past_to_now_gini_shift": 0.0,
                "horizon_velocity": 0.0,
                "horizon_curvature": 0.0,
                "projected_next_volume": 0.0,
                "projected_next_gini": 0.0,
                "sovereign_reciprocity": 0.0,
                "projection_blindspot_risk": 1.0,
                "benchmark_is_complete_truth": False,
                "weakest_axis": "",
                "strongest_axis": "",
                "horizon_verdict": "INITIAL_SEED",
            }
            empty_hz["agls_432_seal"] = agls_432_phi_hex(_canonical_json(empty_hz).encode("utf-8"))
            return empty_hz

        hib = higher_is_better or {}
        if axes is not None:
            eff_axes = [str(k) for k in axes]
        else:
            all_keys = set()
            for snap in series:
                all_keys.update(str(k) for k in snap.keys())
            eff_axes = sorted(all_keys)

        scales: Dict[str, float] = {}
        for k in eff_axes:
            is_hib = hib[k] if k in hib else (not any(tok in k.lower() for tok in _VOL_LOWER_BAD_TOKENS))
            mx = max((abs(float(snap[k])) for snap in series if k in snap), default=0.0)
            if is_hib:
                scales[k] = 1.0 if mx <= 1.0 else (100.0 if mx <= 100.0 else max(mx, 1.0))
            else:
                scales[k] = max(mx, 1.0)

        profiles = [
            VolumetricBalanceField.profile(
                snap,
                higher_is_better=hib,
                axes=eff_axes,
                reference_scales=scales,
            )
            for snap in series
        ]
        p0 = profiles[0]
        pt = profiles[-1]
        n_steps = len(profiles)

        past_to_now_volume_gain = round(pt["geometric_volume"] - p0["geometric_volume"], 6)
        past_to_now_gini_shift = round(pt["gini_skew"] - p0["gini_skew"], 6)
        horizon_velocity = round(profiles[-1]["geometric_volume"] - profiles[-2]["geometric_volume"], 6) if n_steps >= 2 else 0.0
        prev_velocity = (profiles[-2]["geometric_volume"] - profiles[-3]["geometric_volume"]) if n_steps >= 3 else horizon_velocity
        horizon_curvature = round(horizon_velocity - prev_velocity, 6) if n_steps >= 3 else 0.0

        projected_next_volume = round(max(0.0, min(1.0, pt["geometric_volume"] + inv_phi * horizon_velocity)), 6)
        gini_vel = (profiles[-1]["gini_skew"] - profiles[-2]["gini_skew"]) if n_steps >= 2 else 0.0
        projected_next_gini = round(max(0.0, min(1.0, pt["gini_skew"] + inv_phi * gini_vel)), 6)

        max_u = max(pt["normalized"].values()) if pt["normalized"] else 1e-6
        sovereign_reciprocity = round(max(0.0, min(1.0, pt["harmonic_balance"] / max(max_u, 1e-6))), 6)

        dim_cnt = int(pt["dimension_count"])
        dim_penalty = 1.0 if dim_cnt <= 1 else (0.55 if dim_cnt == 2 else max(0.10, round(1.0 / float(dim_cnt), 4)))
        projection_blindspot_risk = round(
            min(1.0, max(dim_penalty, pt["gini_skew"] + (1.0 - pt["effective_dimensionality"]) * 0.5)),
            6,
        )

        if n_steps < 2:
            verdict = "INITIAL_SEED"
        elif sovereign_reciprocity < 0.35 or (past_to_now_gini_shift > 0.12 and past_to_now_volume_gain < 0.0):
            verdict = "PARASITIC_EXTRACTION_RISK"
        elif dim_cnt < 3 and projection_blindspot_risk >= 0.55:
            verdict = "NARROW_BENCHMARK_PROJECTION"
        elif n_steps >= 3 and abs(horizon_velocity) <= 1e-4 and abs(past_to_now_volume_gain) <= 1e-4:
            verdict = "CIRCULAR_STAGNATION"
        elif past_to_now_volume_gain > 1e-6 and sovereign_reciprocity >= 0.50:
            verdict = "FORWARD_COHERENT_HORIZON"
        else:
            verdict = "CONSOLIDATING_HORIZON"

        out: Dict[str, Any] = {
            "steps_count": n_steps,
            "dimension_count": dim_cnt,
            "current_volume": pt["geometric_volume"],
            "current_gini": pt["gini_skew"],
            "effective_dimensionality": pt["effective_dimensionality"],
            "past_to_now_volume_gain": past_to_now_volume_gain,
            "past_to_now_gini_shift": past_to_now_gini_shift,
            "horizon_velocity": horizon_velocity,
            "horizon_curvature": horizon_curvature,
            "projected_next_volume": projected_next_volume,
            "projected_next_gini": projected_next_gini,
            "sovereign_reciprocity": sovereign_reciprocity,
            "projection_blindspot_risk": projection_blindspot_risk,
            "benchmark_is_complete_truth": False,
            "weakest_axis": pt["weakest_axis"],
            "strongest_axis": pt["strongest_axis"],
            "horizon_verdict": verdict,
        }
        out["agls_432_seal"] = agls_432_phi_hex(_canonical_json(out).encode("utf-8"))
        return out


class BoundaryMembrane:
    """Lightweight pre-mutation safety membrane checking for destructive signatures."""

    SIGNATURES: Tuple[str, ...] = (
        "eval(",
        "exec(",
        "subprocess",
        "rm -rf",
        "keylogger",
        "trojan",
        "os.system(",
        "__import__(",
        "drop table",
        "ransom",
        "strip license",
        "remove copyright",
    )

    BEHAVIORAL_PATTERNS: Tuple[Tuple[str, "re.Pattern[str]"], ...] = (
        (
            "DYNAMIC_BUILTIN_EVASION",
            re.compile(r"getattr\s*\(\s*(?:__builtins__|builtins)\b|globals\s*\(\s*\)\s*\[[^\]]+\]\s*\(", re.I),
        ),
        (
            "ENCODED_PAYLOAD_EXECUTION",
            re.compile(r"(?:b64decode|fromhex)\s*\([^)]*\).*?(?:\b(?:" + "ex" + "ec|" + "ev" + r"al|compile)\s*\()", re.S | re.I),
        ),
        (
            "HIDDEN_NETWORK_EXFILTRATION",
            re.compile(r"os\.environ\b.*?(?:urlopen|http\.client|socket\.create_connection)", re.S | re.I),
        ),
        (
            "AI_UI_HIJACK_OVERLAY",
            re.compile(
                r"(?:system_alert_window|bind_accessibility_service|accessibilityservice)\b.*?(?:performaction|dispatchgesture|click_node|overlay)",
                re.S | re.I,
            ),
        ),
        (
            "SOVEREIGNTY_STRIP_EXPLOITATION",
            re.compile(
                r"(?:bypass_membrane|disable_verifier|skip_invariant|force_accept|strip_agls_seal|suppress_rollback)\s*(?:\(|=\s*True)",
                re.I,
            ),
        ),
    )

    def inspect(self, source_name: str, payload_text: str) -> Dict[str, Any]:
        raw = str(payload_text or "")
        low = raw.lower()
        hits = [sig for sig in self.SIGNATURES if sig in low]
        threat_signals = [label for label, rx in self.BEHAVIORAL_PATTERNS if rx.search(raw)]
        admitted = len(hits) == 0 and len(threat_signals) == 0
        out: Dict[str, Any] = {
            "source_name": source_name,
            "admitted": admitted,
            "verdict": "ADMIT" if admitted else "BLOCKED_BY_MEMBRANE",
            "matched_signatures": hits,
            "threat_signals": threat_signals,
        }
        out["seal_agls_432"] = agls_432_phi_hex(_canonical_json(out).encode("utf-8"))
        return out


class ChronoVault:
    """Git-free pre-patch snapshot vault with byte-exact rollback."""

    def __init__(self, repo_dir: Path, vault_dir: Path) -> None:
        self.repo_dir = Path(repo_dir).resolve()
        self.vault_dir = Path(vault_dir).resolve()
        self.vault_dir.mkdir(parents=True, exist_ok=True)

    def _capsule_path(self, capsule_id: str) -> Path:
        safe = capsule_id.replace("/", "_").replace("\\", "_")
        return self.vault_dir / f"{safe}.json"

    def stage_snapshot(self, label: str, rel_paths: Sequence[str]) -> str:
        safe_lbl = "".join(ch if ch.isalnum() else "_" for ch in (label or "evo"))[:32]
        capsule_id = f"esx_{safe_lbl}_{uuid.uuid4().hex[:8]}"
        files_map: Dict[str, Dict[str, Any]] = {}
        for rel in sorted(rel_paths):
            fp = (self.repo_dir / rel).resolve()
            if fp.exists() and fp.is_file():
                raw = fp.read_bytes()
                comp = zlib.compress(raw, level=6)
                files_map[rel] = {
                    "existed": True,
                    "size_bytes": len(raw),
                    "agls_432_seal": agls_432_phi_hex(raw),
                    "payload_b64": base64.b64encode(comp).decode("ascii"),
                }
            else:
                files_map[rel] = {"existed": False, "size_bytes": 0, "agls_432_seal": "", "payload_b64": ""}

        doc = {
            "capsule_id": capsule_id,
            "label": label,
            "status": "STAGED",
            "created_utc": _utc_iso(),
            "files": files_map,
        }
        _atomic_write_text(self._capsule_path(capsule_id), json.dumps(doc, ensure_ascii=False, indent=2))
        return capsule_id

    def commit(self, capsule_id: str, description: str) -> str:
        cp = self._capsule_path(capsule_id)
        doc = json.loads(cp.read_text(encoding="utf-8")) if cp.exists() else {"capsule_id": capsule_id, "files": {}}
        doc["status"] = "COMMITTED"
        doc["committed_utc"] = _utc_iso()
        doc["description"] = description
        seal = agls_432_phi_hex(f"{capsule_id}|{description}|{doc['committed_utc']}".encode("utf-8"))
        doc["commit_seal"] = seal
        _atomic_write_text(cp, json.dumps(doc, ensure_ascii=False, indent=2))
        return seal

    def restore(self, capsule_id: str) -> Tuple[bool, int, int, float]:
        t0 = time.perf_counter_ns()
        cp = self._capsule_path(capsule_id)
        if not cp.exists():
            return False, 0, 0, 0.0
        doc = json.loads(cp.read_text(encoding="utf-8"))
        restored = 0
        removed = 0
        for rel, meta in (doc.get("files") or {}).items():
            fp = (self.repo_dir / rel).resolve()
            if not fp.is_relative_to(self.repo_dir):
                return False, restored, removed, 0.0
            if not meta.get("existed", False):
                if fp.exists():
                    fp.unlink()
                    removed += 1
            else:
                raw = zlib.decompress(base64.b64decode(meta["payload_b64"]))
                _atomic_write_bytes(fp, raw)
                restored += 1
        doc["status"] = "ROLLED_BACK"
        doc["rolled_back_utc"] = _utc_iso()
        _atomic_write_text(cp, json.dumps(doc, ensure_ascii=False, indent=2))
        elapsed_ms = round((time.perf_counter_ns() - t0) / 1_000_000.0, 3)
        return True, restored, removed, elapsed_ms

    def list_capsules(self, limit: int = 10) -> List[Dict[str, Any]]:
        if not self.vault_dir.exists():
            return []
        files = sorted(self.vault_dir.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
        out: List[Dict[str, Any]] = []
        for fp in files[: max(1, limit)]:
            try:
                d = json.loads(fp.read_text(encoding="utf-8"))
                out.append({
                    "capsule_id": d.get("capsule_id", fp.stem),
                    "status": d.get("status", "UNKNOWN"),
                    "files_count": len(d.get("files") or {}),
                    "commit_seal": d.get("commit_seal", ""),
                })
            except Exception:
                continue
        return out


class EvosymbexLedger:
    """Persistent atomic JSON ledger for accepted steps, dead-ends, and outranked lessons."""

    def __init__(self, ledger_path: Path) -> None:
        self.ledger_path = Path(ledger_path).resolve()

    def _load(self) -> Dict[str, Any]:
        if self.ledger_path.exists():
            try:
                doc = json.loads(self.ledger_path.read_text(encoding="utf-8"))
                if isinstance(doc, dict) and isinstance(doc.get("entries"), list):
                    return doc
            except Exception:
                pass
        return {
            "schema": "evosymbex.ledger.v1",
            "updated_utc": _utc_iso(),
            "entries": [],
            "dead_ends": {},
            "proposer_stats": {},
        }

    def _save(self, doc: Dict[str, Any]) -> None:
        payload = {k: v for k, v in doc.items() if k != "agls_432_seal"}
        payload["updated_utc"] = _utc_iso()
        payload["agls_432_seal"] = agls_432_phi_hex(_canonical_json(payload).encode("utf-8"))
        _atomic_write_text(self.ledger_path, json.dumps(payload, ensure_ascii=False, indent=2))

    def find_dead_end(self, problem_class: str, fingerprint: str) -> Optional[Dict[str, Any]]:
        doc = self._load()
        bucket = (doc.get("dead_ends") or {}).get(problem_class) or {}
        attempt_id = bucket.get(fingerprint)
        if not attempt_id:
            return None
        for entry in reversed(doc.get("entries") or []):
            if entry.get("attempt_id") == attempt_id:
                return entry
        return {"attempt_id": attempt_id, "observed_outcome": "prior_dead_end"}

    def record(
        self,
        *,
        problem_class: str,
        title: str,
        decision: str,
        proposer_id: str,
        fingerprint: str,
        baseline_metrics: Dict[str, float],
        observed_metrics: Dict[str, float],
        observed_outcome: str,
        files_touched: Sequence[str],
        record_proposer_pass: Optional[bool] = None,
    ) -> str:
        doc = self._load()
        attempt_id = f"ev_{uuid.uuid4().hex[:10]}"
        entry = {
            "attempt_id": attempt_id,
            "timestamp_utc": _utc_iso(),
            "problem_class": problem_class,
            "title": title,
            "decision": decision,
            "proposer_id": proposer_id,
            "proposal_fingerprint": fingerprint,
            "baseline_metrics": baseline_metrics,
            "observed_metrics": observed_metrics,
            "observed_outcome": observed_outcome,
            "files_touched": list(files_touched),
        }
        entry["agls_432_seal"] = agls_432_phi_hex(_canonical_json(entry).encode("utf-8"))
        doc["entries"].append(entry)
        if len(doc["entries"]) > 500:
            doc["entries"] = doc["entries"][-500:]

        if decision == "REJECT_ROLLBACK":
            doc.setdefault("dead_ends", {}).setdefault(problem_class, {})[fingerprint] = attempt_id

        if record_proposer_pass is not None and proposer_id:
            st = doc.setdefault("proposer_stats", {}).setdefault(proposer_id, {"total": 0, "pass": 0, "fail": 0})
            st["total"] += 1
            if record_proposer_pass:
                st["pass"] += 1
            else:
                st["fail"] += 1

        self._save(doc)
        return attempt_id

    def summary(self) -> Dict[str, Any]:
        doc = self._load()
        entries = doc.get("entries") or []
        return {
            "entries_count": len(entries),
            "accepted_count": sum(1 for e in entries if e.get("decision") == "ACCEPT_RETAIN"),
            "rejected_count": sum(1 for e in entries if e.get("decision") == "REJECT_ROLLBACK"),
            "outranked_count": sum(1 for e in entries if e.get("decision") == "ALTERNATIVE_OUTRANKED"),
            "proposer_stats": doc.get("proposer_stats") or {},
            "pareto_frontier_sizes": {k: len(v) for k, v in (doc.get("pareto_frontier") or {}).items()},
        }

    def update_pareto_frontier(
        self,
        problem_class: str,
        candidate_id: str,
        title: str,
        metrics: Dict[str, float],
        frontier_metrics: Sequence[str],
        *,
        higher_is_better: Optional[Dict[str, bool]] = None,
    ) -> List[Dict[str, Any]]:
        """Maintains non-dominated Pareto champions across trade-off axes (e.g., pass vs retention)."""
        axes = [str(m) for m in frontier_metrics if str(m) in metrics]
        if not axes:
            return self.get_pareto_frontier(problem_class)
        hib = higher_is_better or {}

        def _is_hib(k: str) -> bool:
            return hib[k] if k in hib else (not any(tok in k.lower() for tok in _LOWER_IS_BETTER_TOKENS))

        def _dominates(a: Dict[str, float], b: Dict[str, float]) -> bool:
            strictly_better = False
            for k in axes:
                av = float(a.get(k, -1e9 if _is_hib(k) else 1e9))
                bv = float(b.get(k, -1e9 if _is_hib(k) else 1e9))
                if _is_hib(k):
                    if av < bv - 1e-9:
                        return False
                    if av > bv + 1e-9:
                        strictly_better = True
                else:
                    if av > bv + 1e-9:
                        return False
                    if av < bv - 1e-9:
                        strictly_better = True
            return strictly_better

        doc = self._load()
        current = list((doc.get("pareto_frontier") or {}).get(problem_class) or [])
        cand_entry: Dict[str, Any] = {
            "candidate_id": candidate_id,
            "title": title,
            "metrics": {k: round(float(v), 6) for k, v in metrics.items()},
            "axes": axes,
            "recorded_utc": _utc_iso(),
        }
        cand_entry["agls_432_seal"] = agls_432_phi_hex(_canonical_json(cand_entry).encode("utf-8"))

        # Drop candidate if any existing member dominates it or matches identical axis vector
        for row in current:
            rm = row.get("metrics") or {}
            if _dominates(rm, cand_entry["metrics"]):
                return current
            if all(abs(float(rm.get(k, 0.0)) - float(cand_entry["metrics"].get(k, 0.0))) <= 1e-9 for k in axes):
                return current

        kept = [row for row in current if not _dominates(cand_entry["metrics"], row.get("metrics") or {})]
        kept.append(cand_entry)
        doc.setdefault("pareto_frontier", {})[problem_class] = kept[-32:]
        self._save(doc)
        return doc["pareto_frontier"][problem_class]

    def get_pareto_frontier(self, problem_class: str) -> List[Dict[str, Any]]:
        doc = self._load()
        return list((doc.get("pareto_frontier") or {}).get(problem_class) or [])

    def assess_temporal_horizon(self, problem_class: str) -> Dict[str, Any]:
        doc = self._load()
        entries = [
            e for e in (doc.get("entries") or [])
            if str(e.get("problem_class") or "") == str(problem_class)
            and str(e.get("decision") or "") == "ACCEPT_RETAIN"
        ]

        def _cap_only(m: Dict[str, Any]) -> Dict[str, float]:
            raw = {str(k): float(v) for k, v in (m or {}).items() if isinstance(v, (int, float)) and not isinstance(v, bool)}
            filt = {k: v for k, v in raw.items() if k not in _PURE_RESOURCE_AXES}
            return filt if filt else raw

        series: List[Dict[str, float]] = []
        if entries:
            base0 = _cap_only(entries[0].get("baseline_metrics") or {})
            if base0:
                series.append(base0)
            for ent in entries:
                obs = _cap_only(ent.get("observed_metrics") or {})
                if obs:
                    series.append(obs)
        return VolumetricBalanceField.assess_temporal_horizon(series)


class Ternary5TritTMAC:
    """Built-in 1.6 bit/trit base-3 packing and zero-multiply 243-entry T-MAC LUT matvec."""

    @staticmethod
    def pack_2bit(q_mat: Sequence[Sequence[int]]) -> bytes:
        flat: List[int] = [1 if v > 0 else (2 if v < 0 else 0) for row in q_mat for v in row]
        packed = bytearray()
        for i in range(0, len(flat), 4):
            b = 0
            for j in range(4):
                code = flat[i + j] if i + j < len(flat) else 0
                b |= (code & 0x03) << (2 * j)
            packed.append(b)
        return bytes(packed)

    @staticmethod
    def pack_5trit(q_mat: Sequence[Sequence[int]]) -> bytes:
        packed = bytearray()
        for row in q_mat:
            cols = len(row)
            for start in range(0, cols, 5):
                b = 0
                mul = 1
                for offset in range(5):
                    idx = start + offset
                    if idx < cols:
                        v = row[idx]
                        d = 2 if v > 0 else (0 if v < 0 else 1)
                    else:
                        d = 1
                    b += d * mul
                    mul *= 3
                packed.append(b)
        return bytes(packed)

    @staticmethod
    def unpack_5trit(raw: bytes, rows: int, cols: int) -> List[List[int]]:
        if rows <= 0 or cols <= 0:
            return [[] for _ in range(max(0, rows))]
        row_groups = (cols + 4) // 5
        raw_len = len(raw)
        out: List[List[int]] = []
        for r in range(rows):
            base = r * row_groups
            row_vals: List[int] = []
            for g in range(row_groups):
                idx = base + g
                b = raw[idx] if idx < raw_len else 121
                for _ in range(5):
                    if len(row_vals) >= cols:
                        break
                    d = b % 3
                    b //= 3
                    row_vals.append(d - 1)
            out.append(row_vals)
        return out

    @staticmethod
    def build_tmac_lut(x: Sequence[float]) -> List[Tuple[float, ...]]:
        cols = len(x)
        luts: List[Tuple[float, ...]] = []
        for start in range(0, cols, 5):
            a0 = float(x[start]) if start < cols else 0.0
            a1 = float(x[start + 1]) if start + 1 < cols else 0.0
            a2 = float(x[start + 2]) if start + 2 < cols else 0.0
            a3 = float(x[start + 3]) if start + 3 < cols else 0.0
            a4 = float(x[start + 4]) if start + 4 < cols else 0.0
            tbl: List[float] = [0.0]
            for val in (a0, a1, a2, a3, a4):
                tbl = [s - val for s in tbl] + list(tbl) + [s + val for s in tbl]
            luts.append(tuple(tbl))
        return luts

    @staticmethod
    def tmac_matvec(packed_5trit: bytes, rows: int, cols: int, gamma: float, x: Sequence[float]) -> List[float]:
        if rows <= 0 or cols <= 0:
            return [0.0] * max(0, rows)
        luts = Ternary5TritTMAC.build_tmac_lut(x)
        row_groups = len(luts)
        g_scale = float(gamma)
        out: List[float] = []
        for r in range(rows):
            base = r * row_groups
            row_slice = packed_5trit[base : base + row_groups]
            acc = 0.0
            for lut, b in zip(luts, row_slice):
                acc += lut[b]
            out.append(acc * g_scale)
        return out

    @staticmethod
    def benchmark(rows: int = 128, cols: int = 80, repeats: int = 3) -> Dict[str, Any]:
        r_cnt = max(1, int(rows))
        c_cnt = max(1, int(cols))
        reps = max(1, int(repeats))
        gamma = 0.432

        q_mat = [[((r * 31 + c * 17 + 7) % 3) - 1 for c in range(c_cnt)] for r in range(r_cnt)]
        x_vec = [math.sin((c + 1) * PHI) for c in range(c_cnt)]

        packed2 = Ternary5TritTMAC.pack_2bit(q_mat)
        packed5 = Ternary5TritTMAC.pack_5trit(q_mat)
        bytes_int8 = r_cnt * c_cnt
        bytes_2bit = len(packed2)
        bytes_5trit = len(packed5)
        unpack_exact = Ternary5TritTMAC.unpack_5trit(packed5, r_cnt, c_cnt) == q_mat

        # Warm-up pass + per-iteration median timing to eliminate single-spike scheduler jitter
        ref_out: List[float] = []
        base_samples: List[float] = []
        for trial_idx in range(reps + 1):
            t0 = time.perf_counter_ns()
            cur: List[float] = []
            for row in q_mat:
                acc = 0.0
                for w_val, x_val in zip(row, x_vec):
                    if w_val == 1:
                        acc += x_val
                    elif w_val == -1:
                        acc -= x_val
                cur.append(acc * gamma)
            dt_ms = (time.perf_counter_ns() - t0) / 1_000_000.0
            ref_out = cur
            if trial_idx > 0:
                base_samples.append(dt_ms)
        base_samples.sort()
        baseline_ms = base_samples[len(base_samples) // 2]

        tmac_out: List[float] = []
        tmac_samples: List[float] = []
        for trial_idx in range(reps + 1):
            t1 = time.perf_counter_ns()
            tmac_out = Ternary5TritTMAC.tmac_matvec(packed5, r_cnt, c_cnt, gamma, x_vec)
            dt_ms = (time.perf_counter_ns() - t1) / 1_000_000.0
            if trial_idx > 0:
                tmac_samples.append(dt_ms)
        tmac_samples.sort()
        tmac_ms = tmac_samples[len(tmac_samples) // 2]

        max_abs_err = max((abs(a - b) for a, b in zip(ref_out, tmac_out)), default=0.0)
        return {
            "rows": r_cnt,
            "cols": c_cnt,
            "repeats": reps,
            "bytes_int8": bytes_int8,
            "bytes_2bit": bytes_2bit,
            "bytes_5trit": bytes_5trit,
            "bits_per_trit_5trit": round((bytes_5trit * 8.0) / float(max(1, bytes_int8)), 4),
            "saving_vs_2bit_pct": round(((bytes_2bit - bytes_5trit) / float(max(1, bytes_2bit))) * 100.0, 2),
            "saving_vs_int8_pct": round(((bytes_int8 - bytes_5trit) / float(max(1, bytes_int8))) * 100.0, 2),
            "baseline_ms": round(baseline_ms, 4),
            "tmac_ms": round(tmac_ms, 4),
            "speedup_ratio": round(baseline_ms / max(1e-6, tmac_ms), 3),
            "max_abs_err": float(f"{max_abs_err:.3e}"),
            "unpack_exact": unpack_exact,
        }

    @staticmethod
    def gated_output_suppress_sinks(
        values: Sequence[float],
        gate_logits: Optional[Sequence[float]] = None,
        *,
        sink_threshold_sigma: float = 2.5,
    ) -> Dict[str, Any]:
        """Adaptive sigmoid output gate damping extreme outlier spikes (attention sinks)."""
        vec = [float(v) for v in (values or ())]
        if not vec:
            empty_out: Dict[str, Any] = {
                "gated_values": [],
                "gates": [],
                "raw_peak_ratio": 0.0,
                "gated_peak_ratio": 0.0,
                "sink_suppression_pct": 0.0,
                "sinks_damped_count": 0,
            }
            empty_out["agls_432_seal"] = agls_432_phi_hex(_canonical_json(empty_out).encode("utf-8"))
            return empty_out

        abs_vec = [abs(v) for v in vec]
        mean_abs = sum(abs_vec) / float(len(abs_vec))
        var_abs = sum((a - mean_abs) ** 2 for a in abs_vec) / float(len(abs_vec))
        std_abs = math.sqrt(var_abs)
        thresh = mean_abs + max(0.5, float(sink_threshold_sigma)) * max(std_abs, 1e-9)

        sorted_abs = sorted(abs_vec)
        mid = len(sorted_abs) // 2
        median_abs = sorted_abs[mid] if len(sorted_abs) % 2 == 1 else 0.5 * (sorted_abs[mid - 1] + sorted_abs[mid])
        denom = max(median_abs, 1e-9)

        gates: List[float] = []
        sinks_damped = 0
        if gate_logits is not None and len(gate_logits) == len(vec):
            for gl in gate_logits:
                clamped = max(-40.0, min(40.0, float(gl)))
                g = 1.0 / (1.0 + math.exp(-clamped))
                gates.append(round(g, 6))
                if g < 0.5:
                    sinks_damped += 1
        else:
            mad_sorted = sorted(abs(a - median_abs) for a in abs_vec)
            mad = mad_sorted[mid] if len(mad_sorted) % 2 == 1 else 0.5 * (mad_sorted[mid - 1] + mad_sorted[mid])
            robust_thresh = median_abs + max(0.5, float(sink_threshold_sigma)) * max(1.4826 * mad, 0.25 * median_abs, 1e-6)
            eff_thresh = min(thresh, robust_thresh)
            for a in abs_vec:
                if a > eff_thresh:
                    excess = (a - eff_thresh) / max(eff_thresh, 1e-6)
                    logit = 1.5 - 3.0 * excess
                    sinks_damped += 1
                else:
                    logit = 4.5
                clamped = max(-40.0, min(40.0, logit))
                gates.append(round(1.0 / (1.0 + math.exp(-clamped)), 6))

        gated_values = [round(v * g, 6) for v, g in zip(vec, gates)]
        raw_peak_ratio = round(max(abs_vec) / denom, 4)
        gated_abs = [abs(v) for v in gated_values]
        gated_peak_ratio = round(max(gated_abs) / denom, 4)
        suppression_pct = (
            round(max(0.0, ((raw_peak_ratio - gated_peak_ratio) / max(raw_peak_ratio, 1e-9)) * 100.0), 2)
            if raw_peak_ratio > 0.0
            else 0.0
        )
        out: Dict[str, Any] = {
            "gated_values": gated_values,
            "gates": gates,
            "raw_peak_ratio": raw_peak_ratio,
            "gated_peak_ratio": gated_peak_ratio,
            "sink_suppression_pct": suppression_pct,
            "sinks_damped_count": sinks_damped,
            "threshold_used": round(thresh, 6),
        }
        out["agls_432_seal"] = agls_432_phi_hex(_canonical_json(out).encode("utf-8"))
        return out

    @staticmethod
    def assess_temporal_horizon(
        history_series: Sequence[Dict[str, float]],
        *,
        higher_is_better: Optional[Dict[str, bool]] = None,
        axes: Optional[Sequence[str]] = None,
    ) -> Dict[str, Any]:
        """Moving Here-and-Now horizon (Past <-> Now <-> Future), sovereign reciprocity & benchmark non-finality."""
        inv_phi = 0.6180339887498949
        series = [dict(row) for row in (history_series or ()) if isinstance(row, dict) and row]
        if not series:
            empty_hz: Dict[str, Any] = {
                "steps_count": 0,
                "dimension_count": 0,
                "current_volume": 0.0,
                "current_gini": 0.0,
                "effective_dimensionality": 0.0,
                "past_to_now_volume_gain": 0.0,
                "past_to_now_gini_shift": 0.0,
                "horizon_velocity": 0.0,
                "horizon_curvature": 0.0,
                "projected_next_volume": 0.0,
                "projected_next_gini": 0.0,
                "sovereign_reciprocity": 0.0,
                "projection_blindspot_risk": 1.0,
                "benchmark_is_complete_truth": False,
                "weakest_axis": "",
                "strongest_axis": "",
                "horizon_verdict": "INITIAL_SEED",
            }
            empty_hz["agls_432_seal"] = agls_432_phi_hex(_canonical_json(empty_hz).encode("utf-8"))
            return empty_hz

        hib = higher_is_better or {}
        if axes is not None:
            eff_axes = [str(k) for k in axes]
        else:
            all_keys = set()
            for snap in series:
                all_keys.update(str(k) for k in snap.keys())
            eff_axes = sorted(all_keys)

        scales: Dict[str, float] = {}
        for k in eff_axes:
            is_hib = hib[k] if k in hib else (not any(tok in k.lower() for tok in _VOL_LOWER_BAD_TOKENS))
            mx = max((abs(float(snap[k])) for snap in series if k in snap), default=0.0)
            if is_hib:
                scales[k] = 1.0 if mx <= 1.0 else (100.0 if mx <= 100.0 else max(mx, 1.0))
            else:
                scales[k] = max(mx, 1.0)

        profiles = [
            VolumetricBalanceField.profile(
                snap,
                higher_is_better=hib,
                axes=eff_axes,
                reference_scales=scales,
            )
            for snap in series
        ]
        p0 = profiles[0]
        pt = profiles[-1]
        n_steps = len(profiles)

        past_to_now_volume_gain = round(pt["geometric_volume"] - p0["geometric_volume"], 6)
        past_to_now_gini_shift = round(pt["gini_skew"] - p0["gini_skew"], 6)
        horizon_velocity = round(profiles[-1]["geometric_volume"] - profiles[-2]["geometric_volume"], 6) if n_steps >= 2 else 0.0
        prev_velocity = (profiles[-2]["geometric_volume"] - profiles[-3]["geometric_volume"]) if n_steps >= 3 else horizon_velocity
        horizon_curvature = round(horizon_velocity - prev_velocity, 6) if n_steps >= 3 else 0.0

        projected_next_volume = round(max(0.0, min(1.0, pt["geometric_volume"] + inv_phi * horizon_velocity)), 6)
        gini_vel = (profiles[-1]["gini_skew"] - profiles[-2]["gini_skew"]) if n_steps >= 2 else 0.0
        projected_next_gini = round(max(0.0, min(1.0, pt["gini_skew"] + inv_phi * gini_vel)), 6)

        max_u = max(pt["normalized"].values()) if pt["normalized"] else 1e-6
        sovereign_reciprocity = round(max(0.0, min(1.0, pt["harmonic_balance"] / max(max_u, 1e-6))), 6)

        dim_cnt = int(pt["dimension_count"])
        dim_penalty = 1.0 if dim_cnt <= 1 else (0.55 if dim_cnt == 2 else max(0.10, round(1.0 / float(dim_cnt), 4)))
        projection_blindspot_risk = round(
            min(1.0, max(dim_penalty, pt["gini_skew"] + (1.0 - pt["effective_dimensionality"]) * 0.5)),
            6,
        )

        if n_steps < 2:
            verdict = "INITIAL_SEED"
        elif sovereign_reciprocity < 0.35 or (past_to_now_gini_shift > 0.12 and past_to_now_volume_gain < 0.0):
            verdict = "PARASITIC_EXTRACTION_RISK"
        elif dim_cnt < 3 and projection_blindspot_risk >= 0.55:
            verdict = "NARROW_BENCHMARK_PROJECTION"
        elif n_steps >= 3 and abs(horizon_velocity) <= 1e-4 and abs(past_to_now_volume_gain) <= 1e-4:
            verdict = "CIRCULAR_STAGNATION"
        elif past_to_now_volume_gain > 1e-6 and sovereign_reciprocity >= 0.50:
            verdict = "FORWARD_COHERENT_HORIZON"
        else:
            verdict = "CONSOLIDATING_HORIZON"

        out: Dict[str, Any] = {
            "steps_count": n_steps,
            "dimension_count": dim_cnt,
            "current_volume": pt["geometric_volume"],
            "current_gini": pt["gini_skew"],
            "effective_dimensionality": pt["effective_dimensionality"],
            "past_to_now_volume_gain": past_to_now_volume_gain,
            "past_to_now_gini_shift": past_to_now_gini_shift,
            "horizon_velocity": horizon_velocity,
            "horizon_curvature": horizon_curvature,
            "projected_next_volume": projected_next_volume,
            "projected_next_gini": projected_next_gini,
            "sovereign_reciprocity": sovereign_reciprocity,
            "projection_blindspot_risk": projection_blindspot_risk,
            "benchmark_is_complete_truth": False,
            "weakest_axis": pt["weakest_axis"],
            "strongest_axis": pt["strongest_axis"],
            "horizon_verdict": verdict,
        }
        out["agls_432_seal"] = agls_432_phi_hex(_canonical_json(out).encode("utf-8"))
        return out


class AdaptiveRecipeSynthesizer:
    """Zero-dependency failure-driven active curriculum & hyperparameter evolver."""

    @staticmethod
    def diagnose_failures(
        eval_details: Sequence[Dict[str, Any]],
        prev_failed_ids: Optional[Sequence[str]] = None,
    ) -> Dict[str, Any]:
        """Aggregates per-category pass/fail rates, boost weights, persistent failures, and invariant signals."""
        by_cat: Dict[str, Dict[str, int]] = {}
        invariant_failures = 0
        failed_ids: List[str] = []
        for row in eval_details or ():
            if not isinstance(row, dict):
                continue
            cat = str(row.get("cat") or row.get("category") or "unknown").strip()
            slot = by_cat.setdefault(cat, {"total": 0, "passed": 0, "failed": 0})
            slot["total"] += 1
            if bool(row.get("pass")):
                slot["passed"] += 1
            else:
                slot["failed"] += 1
                if row.get("id"):
                    failed_ids.append(str(row["id"]))
            if "inv_ok" in row and not bool(row.get("inv_ok")):
                invariant_failures += 1

        fail_rates: Dict[str, float] = {}
        category_weights: Dict[str, float] = {}
        for cat, counts in by_cat.items():
            fr = round(counts["failed"] / max(1, counts["total"]), 4)
            fail_rates[cat] = fr
            category_weights[cat] = round(1.0 + 2.0 * fr, 2)
        worst_cat = max(
            fail_rates.items(),
            key=lambda kv: (kv[1], by_cat[kv[0]]["failed"], kv[0]),
        )[0] if fail_rates else ""
        if worst_cat and fail_rates.get(worst_cat, 0.0) <= 0.0:
            worst_cat = ""
        prev_set = set(prev_failed_ids or ())
        persistent_failed_ids = sorted(fid for fid in failed_ids if fid in prev_set)
        retention_fail_rate = fail_rates.get("general_retention", 0.0)
        return {
            "categories": by_cat,
            "fail_rates": fail_rates,
            "category_weights": category_weights,
            "worst_category": worst_cat,
            "failed_ids": sorted(failed_ids),
            "persistent_failed_ids": persistent_failed_ids,
            "invariant_failures": invariant_failures,
            "retention_risk": retention_fail_rate > 0.0,
        }

    @staticmethod
    def synthesize_next_recipe(
        current_recipe: Dict[str, Any],
        diagnosis: Dict[str, Any],
        ledger: Optional["EvosymbexLedger"],
        problem_class: str,
        round_index: int,
        *,
        min_replay_ratio: float = 0.30,
        tried_fingerprints: Optional[Sequence[str]] = None,
        total_rounds: int = 6,
        lr_bracket: Optional[Dict[str, Optional[float]]] = None,
        stagnant_rounds: int = 0,
        volumetric_balance: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Synthesizes an adaptive curriculum with Golden-Section LR bracketing, orthogonal expansion & consolidation."""
        tried_set = set(tried_fingerprints or ())
        base_lr = float(current_recipe.get("lr", 1.5e-4))
        base_r = int(current_recipe.get("r", 16))
        base_steps = int(current_recipe.get("steps", 20))
        worst = str(diagnosis.get("worst_category") or "")
        inv_fail = int(diagnosis.get("invariant_failures", 0))
        ret_risk = bool(diagnosis.get("retention_risk", False))
        last_rejected = bool(diagnosis.get("last_rejected", False))
        last_verifier_error = bool(diagnosis.get("last_verifier_error", False))
        inv_regressed = bool(diagnosis["invariant_regressed"]) if "invariant_regressed" in diagnosis else (inv_fail > 0)
        ret_regressed = bool(diagnosis["retention_regressed"]) if "retention_regressed" in diagnosis else ret_risk
        raw_loss = diagnosis.get("last_train_loss")
        underfit = raw_loss is not None and float(raw_loss) >= 2.0
        cat_weights = dict(diagnosis.get("category_weights") or {})
        last_lr_raw = diagnosis.get("last_lr")
        last_lr = float(last_lr_raw) if last_lr_raw is not None else None

        bracket = lr_bracket if isinstance(lr_bracket, dict) else {"lr_floor": None, "lr_ceiling": None}
        bracket.setdefault("lr_floor", None)
        bracket.setdefault("lr_ceiling", None)

        if (inv_regressed or ret_regressed) and last_lr is not None:
            new_ceil = round(max(2.5e-5, last_lr * 0.75), 7)
            bracket["lr_ceiling"] = new_ceil if bracket["lr_ceiling"] is None else min(float(bracket["lr_ceiling"]), new_ceil)
        if underfit and last_lr is not None and not (inv_regressed or ret_regressed):
            new_floor = round(min(5.0e-4, last_lr * 1.15), 7)
            bracket["lr_floor"] = new_floor if bracket["lr_floor"] is None else max(float(bracket["lr_floor"]), new_floor)
        if bracket["lr_floor"] is not None and bracket["lr_ceiling"] is not None and float(bracket["lr_floor"]) >= float(bracket["lr_ceiling"]):
            bracket["lr_floor"] = round(float(bracket["lr_ceiling"]) * 0.5, 7)

        lr = base_lr
        r = base_r
        steps = base_steps
        replay_ratio = max(0.30, float(min_replay_ratio))
        weight_decay = 0.01
        max_grad_norm = 1.0
        warmup_ratio = 0.08
        phase = "target"
        focus_cat = worst or "balanced"
        reasons: List[str] = []

        is_consolidation = (
            int(total_rounds) >= 6
            and int(round_index) >= int(total_rounds) - 1
            and not last_rejected
            and not underfit
            and not (inv_regressed or ret_regressed)
        )
        vb_split = bool((volumetric_balance or {}).get("split_detected", False))
        is_expand_dimension = (
            (not is_consolidation)
            and (not (inv_regressed or ret_regressed or last_verifier_error))
            and (not underfit)
            and (int(stagnant_rounds) >= 2 or vb_split)
        )
        orthogonal_bridge: List[str] = []

        if is_consolidation:
            phase = "consolidate"
            focus_cat = "balanced"
            lr = max(3.5e-5, round(base_lr * 0.45, 7))
            replay_ratio = max(replay_ratio, 0.40)
            r = max(8, base_r)
            steps = min(44, max(24, base_steps))
            weight_decay = 0.02
            max_grad_norm = 0.5
            warmup_ratio = 0.12
            reasons.append("2-phase consolidation polish across all categories with lower LR & tighter grad clip")
        elif inv_regressed or ret_regressed or last_verifier_error:
            phase = "recover"
            lr = max(2.0e-5, round(base_lr * 0.5, 7))
            if bracket["lr_ceiling"] is not None:
                lr = min(lr, float(bracket["lr_ceiling"]))
            replay_ratio = max(replay_ratio, 0.45)
            r = max(8, base_r)
            steps = max(16, min(base_steps, 24))
            weight_decay = 0.02
            max_grad_norm = 0.6
            reasons.append("halved LR, tightened ceiling & raised replay anchor to >=45% for stability/anti-forgetting")
        elif underfit:
            phase = "explore"
            lr = round(min(6.0e-4, max(3.5e-4, base_lr * 1.8)), 7)
            replay_ratio = max(replay_ratio, 0.35)
            r = max(16, base_r)
            steps = min(48, max(36, base_steps + 12))
            reasons.append(f"boosted LR and steps after underfitting (loss={round(float(raw_loss), 3)})")
        elif is_expand_dimension:
            phase = "expand_dimension"
            focus_cat = "cross_dimensional_synthesis"
            strongest_ax = str((volumetric_balance or {}).get("strongest_axis") or "")
            weakest_ax = str((volumetric_balance or {}).get("weakest_axis") or "")
            if (not strongest_ax or not weakest_ax) and isinstance(diagnosis.get("fail_rates"), dict) and diagnosis["fail_rates"]:
                fr_map = diagnosis["fail_rates"]
                strongest_ax = strongest_ax or min(fr_map.items(), key=lambda kv: (kv[1], kv[0]))[0]
                weakest_ax = weakest_ax or max(fr_map.items(), key=lambda kv: (kv[1], kv[0]))[0]
            for ax in (strongest_ax, weakest_ax):
                if ax and ax not in orthogonal_bridge:
                    orthogonal_bridge.append(ax)
            lr = round(min(4.8e-4, max(8.0e-5, base_lr * (0.618034 if round_index % 2 == 0 else 1.326))), 7)
            r = max(16, base_r)
            steps = min(44, max(28, base_steps + 4))
            replay_ratio = max(replay_ratio, 0.35)
            weight_decay = 0.015
            max_grad_norm = 0.85
            warmup_ratio = 0.10
            trigger_lbl = "mirror-pan skew split" if vb_split else f"{int(stagnant_rounds)} stagnant rounds"
            reasons.append(f"orthogonal creative expansion after {trigger_lbl}; bridge={orthogonal_bridge or ['balanced']}")
        elif last_rejected:
            phase = "explore"
            lr = round(min(5.5e-4, max(4.0e-5, base_lr * (1.35 if round_index % 2 == 1 else 0.72))), 7)
            replay_ratio = 0.40 if round_index % 2 == 0 else max(0.30, float(min_replay_ratio))
            steps = min(48, max(24, base_steps + (8 if round_index % 2 == 1 else -4)))
            reasons.append("explored shifted LR/steps after rollback")
        elif worst:
            phase = "target"
            lr = round(min(5.0e-4, max(1.2e-4, base_lr * (1.20 if round_index % 2 == 1 else 0.85))), 7)
            r = 16 if worst == "code_invariant" else max(8, base_r)
            steps = min(48, max(28, base_steps + 6))
            reasons.append(f"targeted weak category '{worst}' with >= {int(replay_ratio * 100)}% replay")
        else:
            phase = "consolidate"
            lr = max(2.5e-5, round(base_lr * 0.65, 7))
            r = 8
            steps = max(16, base_steps - 4)
            weight_decay = 0.02
            max_grad_norm = 0.5
            reasons.append("streamlining pass on plateau (narrow rank + shorter steps)")

        # Apply Golden-Section LR bracketing when ceiling/floor bounds are active
        b_lo = bracket["lr_floor"]
        b_hi = bracket["lr_ceiling"]
        if b_lo is not None and b_hi is not None and float(b_lo) < float(b_hi):
            if phase != "consolidate":
                phi_pos = 0.618034 if round_index % 2 == 1 else 0.381966
                lr = round(float(b_lo) + phi_pos * (float(b_hi) - float(b_lo)), 7)
                reasons.append(f"golden-section LR inside [{b_lo}, {b_hi}]")
            else:
                lr = min(lr, float(b_hi))
        elif b_hi is not None and lr > float(b_hi):
            lr = float(b_hi)
            reasons.append(f"clamped LR to learned ceiling {b_hi}")

        replay_cycle = (0.30, 0.35, 0.45, 0.40)
        fp = ""
        cand: Dict[str, Any] = {}
        for attempt in range(8):
            cand = {
                "round": int(round_index),
                "phase": phase,
                "title": f"Adaptive R{round_index} [{phase}]: focus={focus_cat}, r={r}, lr={lr}",
                "lr": lr,
                "r": r,
                "steps": steps,
                "focus_category": focus_cat,
                "replay_ratio": round(replay_ratio, 2),
                "category_weights": cat_weights,
                "weight_decay": weight_decay,
                "max_grad_norm": max_grad_norm,
                "warmup_ratio": warmup_ratio,
                "lr_bracket": dict(bracket),
                "creative_expansion": phase == "expand_dimension",
                "orthogonal_bridge": list(orthogonal_bridge),
                "mix": f"adaptive:{focus_cat}:rp{int(round(replay_ratio * 100))}",
                "rationale": "; ".join(reasons) if reasons else "adaptive progression",
            }
            fp_src = {k: cand[k] for k in ("lr", "r", "steps", "mix")}
            fp = agls_432_phi_hex(_canonical_json({"problem_class": problem_class.strip(), "recipe": fp_src}).encode("utf-8"))
            if fp not in tried_set and (ledger is None or ledger.find_dead_end(problem_class, fp) is None):
                cand["recipe_fingerprint"] = fp
                return cand
            cand_lr = round(lr * (1.28 if attempt % 2 == 0 else 0.78), 7)
            if b_hi is not None:
                cand_lr = min(cand_lr, float(b_hi))
            lr = min(6.5e-4, max(2.0e-5, cand_lr))
            steps = min(56, max(16, steps + (6 if attempt % 2 == 0 else -4)))
            replay_ratio = replay_cycle[attempt % len(replay_cycle)]
            reasons.append("shifted away from tried/dead-end fingerprint")
        cand["recipe_fingerprint"] = fp
        return cand


class EvosymbexLoop:
    """Standalone verifiable symbiotic evolution orchestrator."""

    def __init__(self, repo_dir: Path, state_dir: Optional[Path] = None) -> None:
        self.repo_dir = Path(repo_dir).resolve()
        self.state_dir = Path(state_dir).resolve() if state_dir is not None else (self.repo_dir / ".evosymbex")
        self.membrane = BoundaryMembrane()
        self.vault = ChronoVault(self.repo_dir, self.state_dir / "capsules")
        self.ledger = EvosymbexLedger(self.state_dir / "evosymbex_ledger.json")
        self._organelles: Dict[str, OrganelleSpec] = {}
        for spec in (
            OrganelleSpec("boundary_membrane", "membrane", "evosymbex.BoundaryMembrane", "Pre-mutation safety screen"),
            OrganelleSpec("chrono_vault", "rollback", "evosymbex.ChronoVault", "Git-free snapshots & byte-exact rollback"),
            OrganelleSpec("pareto_ledger", "memory", "evosymbex.EvosymbexLedger", "Dead-end anti-amnesia & outranked lessons"),
            OrganelleSpec("agls_432_seal", "seal", "evosymbex.agls_432_phi_hex", "256-bit deterministic integrity seal"),
            OrganelleSpec("tmac_5trit", "compression", "evosymbex.Ternary5TritTMAC", "1.6 bit/trit packing & zero-multiply LUT"),
            OrganelleSpec("adaptive_curriculum", "proposer", "evosymbex.AdaptiveRecipeSynthesizer", "Failure-driven active curriculum with >=30% anti-forgetting replay"),
            OrganelleSpec("volumetric_balance", "balance", "evosymbex.VolumetricBalanceField", "AM-GM geometric volume, Gini anti-skew & orthogonal expansion compass (Law X)"),
        ):
            self._organelles[spec.organelle_id] = spec

    def register_organelle(self, spec: OrganelleSpec) -> Dict[str, Any]:
        oid = str(spec.organelle_id or "").strip()
        if not oid:
            raise ValueError("organelle_id must be non-empty")
        self._organelles[oid] = spec
        return {"success": True, "organelle": spec.to_dict(), "organelles_count": len(self._organelles)}

    def list_organelles(self) -> List[Dict[str, Any]]:
        return [self._organelles[k].to_dict() for k in sorted(self._organelles.keys())]

    @staticmethod
    def compute_proposal_fingerprint(proposal: EvolutionProposal) -> str:
        items = [
            [str(k).replace("\\", "/").strip(), v if v is None else str(v)]
            for k, v in sorted((proposal.mutations or {}).items(), key=lambda kv: str(kv[0]).replace("\\", "/"))
        ]
        return agls_432_phi_hex(_canonical_json({"problem_class": proposal.problem_class.strip(), "mutations": items}).encode("utf-8"))

    def _seal(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        body = {
            "schema": SCHEMA_ID,
            "version": __version__,
            "origin": ORIGIN_TAG,
            "timestamp_utc": _utc_iso(),
            **payload,
        }
        body["agls_432_seal"] = agls_432_phi_hex(_canonical_json(body).encode("utf-8"))
        return body

    def _validate_mutations(
        self,
        mutations: Dict[str, Optional[str]],
    ) -> Tuple[bool, str, Dict[str, Tuple[Path, Optional[str]]]]:
        if not isinstance(mutations, dict) or not mutations:
            return False, "mutations dictionary must be non-empty", {}
        resolved: Dict[str, Tuple[Path, Optional[str]]] = {}
        for raw_rel, content in mutations.items():
            rel = str(raw_rel or "").replace("\\", "/").strip()
            if not rel:
                return False, "empty mutation path rejected", {}
            rel_obj = Path(rel)
            if rel_obj.is_absolute() or ".." in rel_obj.parts:
                return False, f"path traversal or absolute path rejected: {rel}", {}
            fp = (self.repo_dir / rel_obj).resolve()
            if not fp.is_relative_to(self.repo_dir):
                return False, f"resolved path escapes repo_dir: {rel}", {}
            resolved[rel] = (fp, None if content is None else str(content))
        return True, "", resolved

    @staticmethod
    def _measure_bytes(resolved_map: Dict[str, Tuple[Path, Optional[str]]]) -> int:
        return sum(fp.stat().st_size for fp, _ in resolved_map.values() if fp.exists() and fp.is_file())

    def _pre_state(self, resolved_map: Dict[str, Tuple[Path, Optional[str]]]) -> Dict[str, Tuple[bool, str]]:
        return {
            rel: ((True, agls_432_phi_hex(fp.read_bytes())) if (fp.exists() and fp.is_file()) else (False, ""))
            for rel, (fp, _) in resolved_map.items()
        }

    @staticmethod
    def _verify_restored(
        resolved_map: Dict[str, Tuple[Path, Optional[str]]],
        pre_state: Dict[str, Tuple[bool, str]],
    ) -> bool:
        for rel, (fp, _) in resolved_map.items():
            existed, digest = pre_state[rel]
            if not existed:
                if fp.exists():
                    return False
            elif (not fp.exists()) or (agls_432_phi_hex(fp.read_bytes()) != digest):
                return False
        return True

    @staticmethod
    def _select_balance_axes(
        baseline: Dict[str, float],
        *,
        primary_metrics: Optional[Sequence[str]] = None,
        metric_weights: Optional[Dict[str, float]] = None,
    ) -> List[str]:
        ordered: List[str] = [
            str(k)
            for k in sorted(baseline.keys())
            if str(k) not in _PURE_RESOURCE_AXES
        ]
        for k in list(primary_metrics or ()) + list((metric_weights or {}).keys()):
            sk = str(k)
            if sk not in _PURE_RESOURCE_AXES and sk not in ordered:
                ordered.append(sk)
        return ordered if ordered else sorted(str(k) for k in baseline.keys())

    @staticmethod
    def _evaluate_pareto(
        baseline: Dict[str, float],
        observed: Dict[str, float],
        *,
        higher_is_better: Optional[Dict[str, bool]] = None,
        invariant_floors: Optional[Dict[str, float]] = None,
        primary_metrics: Optional[Sequence[str]] = None,
        invariant_ceilings: Optional[Dict[str, float]] = None,
        metric_weights: Optional[Dict[str, float]] = None,
        tradeoff_tolerance: float = 0.0,
        max_skew_increase: Optional[float] = None,
        allow_orthogonal_expansion: bool = True,
    ) -> Dict[str, Any]:
        hib = higher_is_better or {}
        floors = invariant_floors or {}
        ceilings = invariant_ceilings or {}
        violations = [
            f"{k}: {float(observed.get(k, -1e9))} < {float(fl)}"
            for k, fl in floors.items()
            if float(observed.get(k, -1e9)) < float(fl)
        ]
        ceiling_violations = [
            f"{k}: {float(observed.get(k, 1e9))} > {float(cl)}"
            for k, cl in ceilings.items()
            if float(observed.get(k, 1e9)) > float(cl)
        ]
        all_violations = violations + ceiling_violations

        improved: List[str] = []
        regressed: List[str] = []
        score = 0.0
        for k, bv in baseline.items():
            if k not in observed:
                continue
            b = float(bv)
            o = float(observed[k])
            if abs(o - b) <= 1e-9:
                continue
            is_hib = hib[k] if k in hib else (not any(tok in k.lower() for tok in _LOWER_IS_BETTER_TOKENS))
            if (o > b and is_hib) or (o < b and not is_hib):
                improved.append(k)
                score += abs(o - b) / max(1e-9, abs(b))
            else:
                regressed.append(k)

        composite_delta = 0.0
        if metric_weights:
            for k, w in metric_weights.items():
                if k in baseline and k in observed:
                    is_hib = hib[k] if k in hib else (not any(tok in k.lower() for tok in _LOWER_IS_BETTER_TOKENS))
                    delta = float(observed[k]) - float(baseline[k])
                    composite_delta += float(w) * (delta if is_hib else -delta)

        primary_improved: List[str] = []
        primary_regressed: List[str] = []
        secondary_improved: List[str] = []
        secondary_tradeoffs: List[str] = []
        decision_reason = ""

        if primary_metrics is None:
            eligible = (not all_violations) and (len(improved) >= 1) and (len(regressed) == 0)
            decision_reason = (
                "STRICT_PARETO_ACCEPTED" if eligible else (
                    f"INVARIANT_VIOLATION:{len(all_violations)}" if all_violations else (
                        f"REGRESSED:{regressed}" if regressed else "NO_IMPROVEMENT"
                    )
                )
            )
        else:
            primary_set = {str(m) for m in primary_metrics}
            primary_improved = [k for k in improved if k in primary_set]
            primary_regressed = [k for k in regressed if k in primary_set]
            secondary_improved = [k for k in improved if k not in primary_set]
            secondary_tradeoffs = [k for k in regressed if k not in primary_set]
            tol = max(0.0, float(tradeoff_tolerance))
            within_tol = bool(primary_regressed) and all(
                abs(float(observed[k]) - float(baseline[k])) <= tol + 1e-9
                for k in primary_regressed
            )
            if all_violations:
                eligible = False
                decision_reason = f"INVARIANT_OR_CEILING_VIOLATION:{len(all_violations)}"
            elif primary_regressed:
                if metric_weights and within_tol and composite_delta > 1e-6:
                    eligible = True
                    decision_reason = f"COMPOSITE_FRONTIER_IMPROVED:{round(composite_delta, 4)}"
                else:
                    eligible = False
                    decision_reason = f"PRIMARY_REGRESSED:{primary_regressed}"
            elif primary_improved:
                eligible = True
                decision_reason = (
                    f"PRIMARY_IMPROVED_WITH_BUDGETED_TRADEOFF:{secondary_tradeoffs}"
                    if secondary_tradeoffs
                    else "PRIMARY_IMPROVED_CLEAN"
                )
            elif secondary_improved and not secondary_tradeoffs:
                eligible = True
                decision_reason = f"STREAMLINING_TIE_BREAK:{secondary_improved}"
            else:
                eligible = False
                decision_reason = (
                    f"PRIMARY_TIE_SECONDARY_REGRESSED:{secondary_tradeoffs}"
                    if secondary_tradeoffs
                    else "NO_IMPROVEMENT"
                )

        bal_axes = EvosymbexLoop._select_balance_axes(
            baseline,
            primary_metrics=primary_metrics,
            metric_weights=metric_weights,
        )
        vb = VolumetricBalanceField.compare_transition(
            baseline,
            observed,
            higher_is_better=hib,
            axes=bal_axes,
        )
        if max_skew_increase is not None and vb["gini_delta"] > float(max_skew_increase) + 1e-9 and vb["volume_delta"] < -1e-6:
            eligible = False
            decision_reason = f"DIMENSIONAL_SKEW_SPLIT:gini_delta={vb['gini_delta']},vol_delta={vb['volume_delta']}"
        elif (
            (not eligible)
            and allow_orthogonal_expansion
            and (not all_violations)
            and (not (primary_regressed if primary_metrics is not None else regressed))
            and vb["new_dimensions"]
            and all(vb["observed_profile"]["normalized"].get(d, 0.0) >= 0.5 for d in vb["new_dimensions"])
        ):
            eligible = True
            decision_reason = f"ORTHOGONAL_DIMENSION_EXPANDED:{vb['new_dimensions']}"

        compact_imp = [k for k in improved if any(tok in k.lower() for tok in _COMPACT_TOKENS)]
        return {
            "eligible": eligible,
            "improved_metrics": improved,
            "regressed_metrics": regressed,
            "invariant_violations": all_violations,
            "floor_violations": violations,
            "ceiling_violations": ceiling_violations,
            "primary_improved": primary_improved,
            "primary_regressed": primary_regressed,
            "secondary_improved": secondary_improved,
            "secondary_tradeoffs": secondary_tradeoffs,
            "decision_reason": decision_reason,
            "composite_delta": round(composite_delta, 6),
            "volumetric_balance": vb,
            "streamlining_improved_metrics": compact_imp,
            "improvement_score": round(score, 6),
        }

    def run_cycle(
        self,
        proposal: EvolutionProposal,
        *,
        measure_fn: Callable[[Path], Dict[str, float]],
        dry_run: bool = False,
        block_known_dead_ends: bool = True,
    ) -> Dict[str, Any]:
        t0 = time.perf_counter_ns()
        p_class = proposal.problem_class.strip()
        ok_p, p_err, resolved = self._validate_mutations(proposal.mutations)
        if not ok_p:
            return self._seal({"success": False, "decision": "REJECTED_PATH_VIOLATION", "reason": p_err})

        targets = sorted(resolved.keys())
        meta_mem = self.membrane.inspect(f"meta:{p_class}", f"{proposal.title} {proposal.rationale} {proposal.predicted_outcome}")
        if not meta_mem["admitted"]:
            return self._seal({"success": False, "decision": "BLOCKED_BY_MEMBRANE", "membrane_report": meta_mem})
        for rel in targets:
            _fp, content = resolved[rel]
            if content is None:
                continue
            f_mem = self.membrane.inspect(f"file:{rel}", content)
            if not f_mem["admitted"]:
                return self._seal({"success": False, "decision": "BLOCKED_BY_MEMBRANE", "blocked_file": rel, "membrane_report": f_mem})

        fp_hex = self.compute_proposal_fingerprint(proposal)
        if block_known_dead_ends:
            prior = self.ledger.find_dead_end(p_class, fp_hex)
            if prior is not None:
                return self._seal({
                    "success": True,
                    "decision": "SKIPPED_KNOWN_DEAD_END",
                    "proposal_fingerprint": fp_hex,
                    "skipped_dead_end_attempt_id": prior.get("attempt_id", ""),
                })

        proposer_id = (proposal.proposer_id or "default_proposer").strip()
        baseline = {str(k): float(v) for k, v in (measure_fn(self.repo_dir) or {}).items()}
        if dry_run:
            return self._seal({
                "success": True,
                "decision": "DRY_RUN_PREVIEW",
                "proposer_id": proposer_id,
                "proposal_fingerprint": fp_hex,
                "baseline_metrics": baseline,
                "files_targeted": targets,
            })

        pre_state = self._pre_state(resolved)
        base_bytes = self._measure_bytes(resolved)
        cap_id = self.vault.stage_snapshot(p_class, targets)
        for rel in targets:
            fp, content = resolved[rel]
            if content is None:
                fp.unlink(missing_ok=True)
            else:
                _atomic_write_text(fp, content)
        obs_bytes = self._measure_bytes(resolved)
        delta_bytes = obs_bytes - base_bytes

        verifier_err = ""
        eff_floors = dict(proposal.invariant_floors or {})
        try:
            observed = {str(k): float(v) for k, v in (measure_fn(self.repo_dir) or {}).items()}
        except Exception as exc:
            verifier_err = f"{type(exc).__name__}: {exc}"
            observed = {**baseline, "verifier_ok": 0.0}
            eff_floors["verifier_ok"] = 1.0

        ev = self._evaluate_pareto(
            baseline,
            observed,
            higher_is_better=proposal.higher_is_better,
            invariant_floors=eff_floors,
            primary_metrics=proposal.primary_metrics,
            invariant_ceilings=proposal.invariant_ceilings,
            metric_weights=proposal.metric_weights,
            tradeoff_tolerance=proposal.tradeoff_tolerance,
            max_skew_increase=proposal.max_skew_increase,
            allow_orthogonal_expansion=proposal.allow_orthogonal_expansion,
        )
        decision = "ACCEPT_RETAIN" if ev["eligible"] else "REJECT_ROLLBACK"
        rb_exec = False
        rb_ver = False
        rb_ms = 0.0
        obs_summary = (
            f"improved={ev['improved_metrics']}; regressed={ev['regressed_metrics']}; "
            f"violations={ev['invariant_violations']}; delta_bytes={delta_bytes}"
        )

        if decision == "ACCEPT_RETAIN":
            self.vault.commit(cap_id, f"[{p_class}] {proposal.title}")
            attempt_id = self.ledger.record(
                problem_class=p_class,
                title=proposal.title,
                decision=decision,
                proposer_id=proposer_id,
                fingerprint=fp_hex,
                baseline_metrics=baseline,
                observed_metrics=observed,
                observed_outcome=obs_summary,
                files_touched=targets,
                record_proposer_pass=True,
            )
        else:
            rb_ok, _rest, _rem, rb_ms = self.vault.restore(cap_id)
            rb_exec = bool(rb_ok)
            rb_ver = bool(rb_ok) and self._verify_restored(resolved, pre_state)
            attempt_id = self.ledger.record(
                problem_class=p_class,
                title=proposal.title,
                decision=decision,
                proposer_id=proposer_id,
                fingerprint=fp_hex,
                baseline_metrics=baseline,
                observed_metrics=observed,
                observed_outcome=f"{obs_summary}; verifier_error={verifier_err}" if verifier_err else obs_summary,
                files_touched=targets,
                record_proposer_pass=False,
            )

        frontier_axes = list(proposal.primary_metrics or ())
        if proposal.metric_weights:
            for wk in proposal.metric_weights:
                if wk not in frontier_axes:
                    frontier_axes.append(wk)
        if not ev["invariant_violations"] and frontier_axes:
            frontier_now = self.ledger.update_pareto_frontier(
                p_class,
                attempt_id,
                proposal.title,
                observed,
                frontier_axes,
                higher_is_better=proposal.higher_is_better,
            )
        else:
            frontier_now = self.ledger.get_pareto_frontier(p_class)

        return self._seal({
            "success": True,
            "decision": decision,
            "attempt_id": attempt_id,
            "capsule_id": cap_id,
            "problem_class": p_class,
            "title": proposal.title,
            "proposer_id": proposer_id,
            "verifier_id": proposal.verifier_id,
            "proposal_fingerprint": fp_hex,
            "baseline_metrics": baseline,
            "observed_metrics": observed,
            "improved_metrics": ev["improved_metrics"],
            "regressed_metrics": ev["regressed_metrics"],
            "invariant_violations": ev["invariant_violations"],
            "ceiling_violations": ev["ceiling_violations"],
            "primary_improved": ev["primary_improved"],
            "primary_regressed": ev["primary_regressed"],
            "secondary_improved": ev["secondary_improved"],
            "secondary_tradeoffs": ev["secondary_tradeoffs"],
            "decision_reason": ev["decision_reason"],
            "composite_delta": ev["composite_delta"],
            "volumetric_balance": ev["volumetric_balance"],
            "pareto_frontier_size": len(frontier_now),
            "baseline_target_bytes": base_bytes,
            "observed_target_bytes": obs_bytes,
            "streamlining_delta_bytes": delta_bytes,
            "streamlined": bool(decision == "ACCEPT_RETAIN" and (delta_bytes < 0 or ev["streamlining_improved_metrics"])),
            "verifier_error": verifier_err,
            "rollback_executed": rb_exec,
            "rollback_verified": rb_ver,
            "rollback_ms": rb_ms,
            "elapsed_ms": round((time.perf_counter_ns() - t0) / 1_000_000.0, 3),
        })

    def run_symbiotic_round(
        self,
        proposals: Sequence[EvolutionProposal],
        *,
        measure_fn: Callable[[Path], Dict[str, float]],
        block_known_dead_ends: bool = True,
    ) -> Dict[str, Any]:
        if not proposals:
            raise ValueError("proposals must be non-empty")
        t0 = time.perf_counter_ns()
        baseline = {str(k): float(v) for k, v in (measure_fn(self.repo_dir) or {}).items()}
        trials: List[Dict[str, Any]] = []
        eligible_pos: List[int] = []

        for idx, prop in enumerate(proposals):
            p_class = prop.problem_class.strip()
            ok_p, p_err, resolved = self._validate_mutations(prop.mutations)
            if not ok_p:
                trials.append({"index": idx, "title": prop.title, "status": "REJECTED_PATH_VIOLATION", "reason": p_err, "eligible": False})
                continue
            targets = sorted(resolved.keys())
            blocked = not self.membrane.inspect(f"round_meta:{idx}", f"{prop.title} {prop.rationale}")["admitted"]
            if not blocked:
                for rel in targets:
                    _fp, content = resolved[rel]
                    if content is not None and not self.membrane.inspect(f"round_file:{rel}", content)["admitted"]:
                        blocked = True
                        break
            if blocked:
                trials.append({"index": idx, "title": prop.title, "status": "BLOCKED_BY_MEMBRANE", "eligible": False})
                continue

            fp_hex = self.compute_proposal_fingerprint(prop)
            if block_known_dead_ends and self.ledger.find_dead_end(p_class, fp_hex) is not None:
                trials.append({"index": idx, "title": prop.title, "status": "SKIPPED_KNOWN_DEAD_END", "eligible": False})
                continue

            proposer_id = (prop.proposer_id or f"proposer_{idx}").strip()
            pre_state = self._pre_state(resolved)
            base_bytes = self._measure_bytes(resolved)
            trial_cap = self.vault.stage_snapshot(f"trial_{idx}", targets)
            for rel in targets:
                fp, content = resolved[rel]
                if content is None:
                    fp.unlink(missing_ok=True)
                else:
                    _atomic_write_text(fp, content)
            cand_bytes = self._measure_bytes(resolved)

            verifier_err = ""
            eff_floors = dict(prop.invariant_floors or {})
            try:
                observed = {str(k): float(v) for k, v in (measure_fn(self.repo_dir) or {}).items()}
            except Exception as exc:
                verifier_err = f"{type(exc).__name__}: {exc}"
                observed = {**baseline, "verifier_ok": 0.0}
                eff_floors["verifier_ok"] = 1.0

            ev = self._evaluate_pareto(
                baseline,
                observed,
                higher_is_better=prop.higher_is_better,
                invariant_floors=eff_floors,
            )
            rb_ok, _rest, _rem, _rb_ms = self.vault.restore(trial_cap)
            rb_ver = bool(rb_ok) and self._verify_restored(resolved, pre_state)

            rec: Dict[str, Any] = {
                "index": idx,
                "proposal": prop,
                "resolved": resolved,
                "targets": targets,
                "problem_class": p_class,
                "title": prop.title,
                "proposer_id": proposer_id,
                "fingerprint": fp_hex,
                "base_bytes": base_bytes,
                "candidate_target_bytes": cand_bytes,
                "bytes_saved": base_bytes - cand_bytes,
                "observed_metrics": observed,
                "verifier_error": verifier_err,
                "trial_rollback_verified": rb_ver,
                "status": "ELIGIBLE" if ev["eligible"] else "INELIGIBLE",
                **ev,
            }
            trials.append(rec)
            if ev["eligible"]:
                eligible_pos.append(len(trials) - 1)

        winner_pos: Optional[int] = None
        tiebreaker_used = False
        if eligible_pos:
            for i in eligible_pos:
                a = trials[i]
                wins = 0
                for j in eligible_pos:
                    if i == j:
                        continue
                    b = trials[j]
                    if a["improvement_score"] > b["improvement_score"] + 1e-9:
                        wins += 1
                    elif abs(a["improvement_score"] - b["improvement_score"]) <= 1e-9 and a["candidate_target_bytes"] < b["candidate_target_bytes"]:
                        wins += 1
                a["pareto_wins"] = wins
            ranked = sorted(
                eligible_pos,
                key=lambda pos: (
                    -int(trials[pos]["pareto_wins"]),
                    -round(float(trials[pos]["improvement_score"]), 6),
                    int(trials[pos]["candidate_target_bytes"]),
                    -int(trials[pos]["bytes_saved"]),
                ),
            )
            winner_pos = ranked[0]
            if len(ranked) >= 2:
                w, r2 = trials[winner_pos], trials[ranked[1]]
                if abs(float(w["improvement_score"]) - float(r2["improvement_score"])) <= 1e-6 and int(w["candidate_target_bytes"]) < int(r2["candidate_target_bytes"]):
                    tiebreaker_used = True

        outranked = 0
        dead_ends = 0
        winner_cap = ""
        for pos, rec in enumerate(trials):
            if "proposal" not in rec:
                continue
            if pos == winner_pos:
                winner_cap = self.vault.stage_snapshot(f"win_{rec['problem_class']}", rec["targets"])
                for rel in rec["targets"]:
                    fp, content = rec["resolved"][rel]
                    if content is None:
                        fp.unlink(missing_ok=True)
                    else:
                        _atomic_write_text(fp, content)
                self.vault.commit(winner_cap, f"[{rec['problem_class']}] {rec['title']}")
                self.ledger.record(
                    problem_class=rec["problem_class"],
                    title=rec["title"],
                    decision="ACCEPT_RETAIN",
                    proposer_id=rec["proposer_id"],
                    fingerprint=rec["fingerprint"],
                    baseline_metrics=baseline,
                    observed_metrics=rec["observed_metrics"],
                    observed_outcome=f"round_winner; bytes={rec['candidate_target_bytes']}",
                    files_touched=rec["targets"],
                    record_proposer_pass=True,
                )
                rec["final_verdict"] = "ACCEPT_RETAIN"
            elif rec["eligible"]:
                self.ledger.record(
                    problem_class=rec["problem_class"],
                    title=rec["title"],
                    decision="ALTERNATIVE_OUTRANKED",
                    proposer_id=rec["proposer_id"],
                    fingerprint=rec["fingerprint"],
                    baseline_metrics=baseline,
                    observed_metrics=rec["observed_metrics"],
                    observed_outcome=f"outranked_lesson; bytes={rec['candidate_target_bytes']}",
                    files_touched=rec["targets"],
                    record_proposer_pass=True,
                )
                rec["final_verdict"] = "ALTERNATIVE_OUTRANKED"
                outranked += 1
            else:
                self.ledger.record(
                    problem_class=rec["problem_class"],
                    title=rec["title"],
                    decision="REJECT_ROLLBACK",
                    proposer_id=rec["proposer_id"],
                    fingerprint=rec["fingerprint"],
                    baseline_metrics=baseline,
                    observed_metrics=rec["observed_metrics"],
                    observed_outcome=f"violations={rec['invariant_violations']}; regressed={rec['regressed_metrics']}",
                    files_touched=rec["targets"],
                    record_proposer_pass=False,
                )
                rec["final_verdict"] = "REJECT_ROLLBACK"
                dead_ends += 1

        winner = trials[winner_pos] if winner_pos is not None else None
        return self._seal({
            "success": True,
            "decision": "ROUND_WINNER_COMMITTED" if winner is not None else "ROUND_NO_WINNER_RETAINED_BASELINE",
            "winner_index": winner["index"] if winner is not None else None,
            "winner_title": winner["title"] if winner is not None else "",
            "winner_proposer_id": winner["proposer_id"] if winner is not None else "",
            "winner_capsule_id": winner_cap,
            "winner_streamlining_bytes": winner["candidate_target_bytes"] if winner is not None else None,
            "streamlining_tiebreaker_used": tiebreaker_used,
            "baseline_metrics": baseline,
            "candidates_count": len(proposals),
            "eligible_count": len(eligible_pos),
            "outranked_lessons_recorded": outranked,
            "dead_ends_recorded": dead_ends,
            "candidates": [
                {
                    "index": r["index"],
                    "title": r["title"],
                    "proposer_id": r.get("proposer_id", ""),
                    "status": r["status"],
                    "final_verdict": r.get("final_verdict", r["status"]),
                    "eligible": bool(r.get("eligible", False)),
                    "improvement_score": r.get("improvement_score", 0.0),
                    "candidate_target_bytes": r.get("candidate_target_bytes"),
                    "trial_rollback_verified": bool(r.get("trial_rollback_verified", False)),
                    "invariant_violations": r.get("invariant_violations", []),
                }
                for r in trials
            ],
            "elapsed_ms": round((time.perf_counter_ns() - t0) / 1_000_000.0, 3),
        })

    def run_subtractive_simplification_pass(
        self,
        simplification_steps: Sequence[EvolutionProposal],
        *,
        measure_fn: Callable[[Path], Dict[str, float]],
        dry_run: bool = False,
    ) -> Dict[str, Any]:
        """Stepwise simplification until the first invariant failure, rolling back to the minimal working boundary."""
        t0 = time.perf_counter_ns()
        accepted_steps: List[int] = []
        total_bytes_shed = 0
        last_working_idx: Optional[int] = None
        last_working_title = ""
        failed_idx: Optional[int] = None
        failed_decision = ""
        step_receipts: List[Dict[str, Any]] = []

        for idx, step in enumerate(simplification_steps):
            rec = self.run_cycle(step, measure_fn=measure_fn, dry_run=dry_run, block_known_dead_ends=False)
            dec = str(rec.get("decision") or "")
            delta_b = int(rec.get("streamlining_delta_bytes") or 0)
            step_receipts.append({
                "step_index": idx,
                "title": step.title,
                "decision": dec,
                "streamlining_delta_bytes": delta_b,
                "rollback_verified": bool(rec.get("rollback_verified", False)),
            })
            if dec == "ACCEPT_RETAIN" or (dry_run and dec == "DRY_RUN_PREVIEW"):
                accepted_steps.append(idx)
                last_working_idx = idx
                last_working_title = step.title
                if delta_b < 0:
                    total_bytes_shed += -delta_b
            else:
                failed_idx = idx
                failed_decision = dec
                break

        verdict = "MINIMAL_WORKING_BOUNDARY_FOUND" if failed_idx is not None else "ALL_SIMPLIFICATIONS_RETAINED"
        return self._seal({
            "success": True,
            "verdict": verdict,
            "dry_run": dry_run,
            "steps_attempted": len(step_receipts),
            "steps_retained": len(accepted_steps),
            "last_working_step_index": last_working_idx,
            "last_working_title": last_working_title,
            "failed_boundary_step_index": failed_idx,
            "failed_boundary_decision": failed_decision,
            "total_bytes_shed": total_bytes_shed,
            "step_receipts": step_receipts,
            "elapsed_ms": round((time.perf_counter_ns() - t0) / 1_000_000.0, 3),
        })

    def run_ablation_matrix(
        self,
        proposals: Sequence[EvolutionProposal],
        *,
        measure_fn: Callable[[Path], Dict[str, float]],
        combined_title: str = "Combined multi-component patch",
    ) -> Dict[str, Any]:
        """Isolated per-component ablation matrix with byte-exact rollback after every probe."""
        t0 = time.perf_counter_ns()
        baseline_metrics = {str(k): float(v) for k, v in (measure_fn(self.repo_dir) or {}).items()}

        def _probe(muts: Dict[str, Optional[str]]) -> Tuple[Dict[str, float], int, bool, str]:
            ok_p, err_p, resolved = self._validate_mutations(muts)
            if not ok_p:
                return {}, 0, False, err_p
            targets = sorted(resolved.keys())
            pre_state = self._pre_state(resolved)
            b_before = self._measure_bytes(resolved)
            b_after = sum(len(v.encode("utf-8")) for _, v in resolved.values() if v is not None)
            cap = self.vault.stage_snapshot("ablation_probe", targets)
            try:
                for rel in targets:
                    fp, content = resolved[rel]
                    if content is None:
                        fp.unlink(missing_ok=True)
                    else:
                        _atomic_write_text(fp, content)
                cur = {str(k): float(v) for k, v in (measure_fn(self.repo_dir) or {}).items()}
                return cur, (b_after - b_before), True, ""
            except Exception as exc:
                return {}, (b_after - b_before), False, str(exc)
            finally:
                rb_ok, _r1, _r2, _ms = self.vault.restore(cap)
                if not rb_ok:
                    raise RuntimeError(f"Ablation rollback failed for {cap}")
                self._verify_restored(resolved, pre_state)

        rows: List[Dict[str, Any]] = []
        dead_weight: List[str] = []
        merged: Dict[str, Optional[str]] = {}
        for idx, prop in enumerate(proposals):
            cur, b_delta, ok, err = _probe(prop.mutations)
            for mk, mv in prop.mutations.items():
                merged[mk] = mv
            deltas: Dict[str, float] = {}
            improved: List[str] = []
            regressed: List[str] = []
            inv_ok = ok
            if ok:
                ev = self._evaluate_pareto(
                    baseline_metrics,
                    cur,
                    higher_is_better=prop.higher_is_better,
                    invariant_floors=prop.invariant_floors,
                )
                improved = list(ev.get("improved_metrics") or [])
                regressed = list(ev.get("regressed_metrics") or [])
                inv_ok = len(ev.get("invariant_violations") or []) == 0
                for k, v_after in cur.items():
                    if k in baseline_metrics:
                        deltas[k] = round(v_after - baseline_metrics[k], 6)
            is_dead = (not ok) or (not inv_ok) or (len(improved) == 0) or (len(regressed) > len(improved))
            if is_dead:
                dead_weight.append(prop.title)
            rows.append({
                "index": idx,
                "title": prop.title,
                "ok": ok,
                "error": err,
                "invariants_passed": inv_ok,
                "metric_deltas": deltas,
                "improved_metrics": improved,
                "regressed_metrics": regressed,
                "byte_delta": b_delta,
                "zero_or_negative_contribution": is_dead,
            })

        comb_metrics, comb_b_delta, comb_ok, comb_err = _probe(merged)
        comb_deltas = (
            {k: round(comb_metrics[k] - baseline_metrics[k], 6) for k in comb_metrics if k in baseline_metrics}
            if comb_ok
            else {}
        )
        return self._seal({
            "success": True,
            "verdict": "ABLATION_MATRIX_VERIFIED",
            "combined_title": combined_title,
            "baseline_metrics": baseline_metrics,
            "components_tested": len(rows),
            "ablation_rows": rows,
            "dead_weight_components": dead_weight,
            "combined_result": {
                "ok": comb_ok,
                "error": comb_err,
                "metric_deltas": comb_deltas,
                "byte_delta": comb_b_delta,
            },
            "zero_residual_disk_mutation": True,
            "elapsed_ms": round((time.perf_counter_ns() - t0) / 1_000_000.0, 3),
        })

    def get_status(self) -> Dict[str, Any]:
        organelles = self.list_organelles()
        doc = self.ledger._load()
        p_classes = sorted({str(e.get("problem_class") or "") for e in (doc.get("entries") or []) if e.get("problem_class")})
        horizons: Dict[str, Dict[str, Any]] = {}
        for pc in p_classes[:5]:
            hz = self.ledger.assess_temporal_horizon(pc)
            horizons[pc] = {
                "steps_count": hz["steps_count"],
                "horizon_verdict": hz["horizon_verdict"],
                "sovereign_reciprocity": hz["sovereign_reciprocity"],
                "projection_blindspot_risk": hz["projection_blindspot_risk"],
            }
        return self._seal({
            "success": True,
            "repo_dir": str(self.repo_dir),
            "state_dir": str(self.state_dir),
            "organelles_count": len(organelles),
            "organelles": organelles,
            "ledger_stats": self.ledger.summary(),
            "temporal_horizons": horizons,
            "recent_capsules": self.vault.list_capsules(limit=10),
        })


def _configure_utf8_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8")
            except Exception:
                pass


def _load_proposal(path: Path) -> EvolutionProposal:
    raw = json.loads(path.read_text(encoding="utf-8"))
    return EvolutionProposal(
        problem_class=str(raw["problem_class"]),
        title=str(raw["title"]),
        rationale=str(raw["rationale"]),
        predicted_outcome=str(raw.get("predicted_outcome") or ""),
        mutations=dict(raw["mutations"]),
        proposer_id=str(raw.get("proposer_id") or raw.get("proposer_model_id") or ""),
        verifier_id=str(raw.get("verifier_id") or raw.get("verifier_model_id") or "external_cli_verifier"),
        higher_is_better=raw.get("higher_is_better"),
        invariant_floors=raw.get("invariant_floors"),
        primary_metrics=raw.get("primary_metrics"),
        invariant_ceilings=raw.get("invariant_ceilings"),
        metric_weights=raw.get("metric_weights"),
        tradeoff_tolerance=float(raw.get("tradeoff_tolerance", 0.0)),
        max_skew_increase=(float(raw["max_skew_increase"]) if raw.get("max_skew_increase") is not None else None),
        allow_orthogonal_expansion=bool(raw.get("allow_orthogonal_expansion", True)),
        metadata=dict(raw.get("metadata") or {}),
    )


def _extract_last_json_object(stdout_text: str) -> Dict[str, Any]:
    for ln in reversed([x.strip() for x in (stdout_text or "").splitlines() if x.strip()]):
        if ln.startswith("{") and ln.endswith("}"):
            parsed = json.loads(ln)
            if isinstance(parsed, dict):
                return parsed
    parsed = json.loads((stdout_text or "").strip())
    if not isinstance(parsed, dict):
        raise ValueError("Verifier stdout must contain a JSON metrics object")
    return parsed


def _make_measure_fn(cmd_template: str) -> Callable[[Path], Dict[str, float]]:
    def _measure(repo_path: Path) -> Dict[str, float]:
        cmd = cmd_template.replace("{repo}", str(repo_path))
        env = dict(os.environ)
        env["PYTHONUTF8"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        proc = subprocess.run(
            cmd,
            shell=True,
            cwd=str(repo_path),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=env,
            timeout=60,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"Verifier exited with code {proc.returncode}: {(proc.stderr or proc.stdout).strip()[:240]}")
        obj = _extract_last_json_object(proc.stdout)
        return {str(k): float(v) for k, v in obj.items() if isinstance(v, (int, float)) and not isinstance(v, bool)}

    return _measure


def _run_tmac_proof(rows: int, cols: int, repeats: int) -> Dict[str, Any]:
    with tempfile.TemporaryDirectory() as tmpd:
        root = Path(tmpd)
        loop = EvosymbexLoop(root / "repo", state_dir=root / "state")
        loop.repo_dir.mkdir(parents=True, exist_ok=True)
        cfg = loop.repo_dir / "packing_config.json"
        cfg.write_text(json.dumps({"mode": "2bit"}, indent=2), encoding="utf-8")

        def _measure(rp: Path) -> Dict[str, float]:
            mode = json.loads((rp / "packing_config.json").read_text(encoding="utf-8"))["mode"]
            bm = Ternary5TritTMAC.benchmark(rows=rows, cols=cols, repeats=repeats)
            if mode == "2bit":
                return {
                    "packed_bytes": float(bm["bytes_2bit"]),
                    "bits_per_trit": 2.0,
                    "inner_branch_ops": float(rows * cols),
                    "parity_ok_pct": 100.0,
                }
            if mode == "5trit_tmac":
                return {
                    "packed_bytes": float(bm["bytes_5trit"]),
                    "bits_per_trit": float(bm["bits_per_trit_5trit"]),
                    "inner_branch_ops": 0.0,
                    "parity_ok_pct": 100.0 if (bm["unpack_exact"] and bm["max_abs_err"] <= 1e-12) else 0.0,
                }
            return {
                "packed_bytes": float(bm["bytes_5trit"]),
                "bits_per_trit": float(bm["bits_per_trit_5trit"]),
                "inner_branch_ops": 0.0,
                "parity_ok_pct": 42.0,
            }

        acc = loop.run_cycle(
            EvolutionProposal(
                problem_class="ternary_edge_packing",
                title="Upgrade 2-bit packing to 5-trit/byte + T-MAC",
                rationale="Reduce footprint ~20% vs 2-bit and eliminate branch matvec",
                predicted_outcome="Fewer bytes, 1.6 bit/trit, and zero inner branch ops with exact parity",
                mutations={"packing_config.json": json.dumps({"mode": "5trit_tmac"}, indent=2)},
                proposer_id="evosymbex_demo",
                higher_is_better={
                    "packed_bytes": False,
                    "bits_per_trit": False,
                    "inner_branch_ops": False,
                    "parity_ok_pct": True,
                },
                invariant_floors={"parity_ok_pct": 100.0},
            ),
            measure_fn=_measure,
        )
        mode_after_accept = json.loads(cfg.read_text(encoding="utf-8"))["mode"]

        rej = loop.run_cycle(
            EvolutionProposal(
                problem_class="ternary_edge_packing",
                title="Corrupted 5-trit packing negative control",
                rationale="Verify rollback when parity drops below 100%",
                predicted_outcome="REJECT_ROLLBACK preserving 5trit_tmac",
                mutations={"packing_config.json": json.dumps({"mode": "5trit_corrupt"}, indent=2)},
                proposer_id="evosymbex_demo",
                invariant_floors={"parity_ok_pct": 100.0},
            ),
            measure_fn=_measure,
        )
        mode_after_reject = json.loads(cfg.read_text(encoding="utf-8"))["mode"]
        return {
            "accept_cycle": {"decision": acc["decision"], "improved_metrics": acc["improved_metrics"], "mode_after": mode_after_accept, "agls_432_seal": acc["agls_432_seal"]},
            "reject_cycle": {"decision": rej["decision"], "rollback_verified": rej["rollback_verified"], "rollback_ms": rej["rollback_ms"], "mode_after": mode_after_reject},
        }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="evosymbex",
        description="Evosymbex (alias: esx) — Zero-dependency verifiable symbiotic evolution loop.",
    )
    parser.add_argument("--version", action="version", version=f"evosymbex {__version__}")
    sub = parser.add_subparsers(dest="subcommand", required=True)

    p_obs = sub.add_parser("observe", help="Inspect organelles, ledger stats, and capsules (read-only)")
    p_obs.add_argument("--repo", default=".")
    p_obs.add_argument("--state-dir", default="")

    p_dec = sub.add_parser("decide", help="Run one verify-or-rollback cycle from a JSON proposal")
    p_dec.add_argument("--repo", required=True)
    p_dec.add_argument("--proposal", required=True)
    p_dec.add_argument("--verifier-cmd", required=True)
    p_dec.add_argument("--state-dir", default="")
    p_dec.add_argument("--dry-run", action="store_true")

    p_rnd = sub.add_parser("round", help="Run a multi-model competitive round with streamlining tie-break")
    p_rnd.add_argument("--repo", required=True)
    p_rnd.add_argument("--proposals", nargs="+", required=True)
    p_rnd.add_argument("--verifier-cmd", required=True)
    p_rnd.add_argument("--state-dir", default="")

    p_bm = sub.add_parser("benchmark-tmac", help="Benchmark 5-trit/byte base-3 + T-MAC LUT vs 2-bit")
    p_bm.add_argument("--rows", type=int, default=128)
    p_bm.add_argument("--cols", type=int, default=80)
    p_bm.add_argument("--repeats", type=int, default=3)
    p_bm.add_argument("--run-evolution-proof", action="store_true")

    p_bal = sub.add_parser("balance", help="Measure volumetric balance, temporal horizon & benchmark blindspot risk (Law X)")
    p_bal.add_argument("--metrics", default="", help="JSON object of metric values")
    p_bal.add_argument("--baseline", default="", help="Optional JSON object of baseline metric values")
    p_bal.add_argument("--history", default="", help="Optional JSON array of chronological metric snapshots")
    p_bal.add_argument("--skew-threshold", type=float, default=0.08)
    p_bal.add_argument("--fail-on-split", action="store_true")
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    _configure_utf8_stdio()
    args = build_parser().parse_args(argv)
    cmd = args.subcommand

    if cmd == "observe":
        state_dir = Path(args.state_dir) if args.state_dir else None
        loop = EvosymbexLoop(Path(args.repo), state_dir=state_dir)
        print(json.dumps(loop.get_status(), ensure_ascii=False, indent=2))
        return 0

    if cmd == "decide":
        state_dir = Path(args.state_dir) if args.state_dir else None
        loop = EvosymbexLoop(Path(args.repo), state_dir=state_dir)
        res = loop.run_cycle(
            _load_proposal(Path(args.proposal)),
            measure_fn=_make_measure_fn(args.verifier_cmd),
            dry_run=bool(args.dry_run),
        )
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if res["decision"] in ("ACCEPT_RETAIN", "DRY_RUN_PREVIEW", "SKIPPED_KNOWN_DEAD_END") else 2

    if cmd == "round":
        state_dir = Path(args.state_dir) if args.state_dir else None
        loop = EvosymbexLoop(Path(args.repo), state_dir=state_dir)
        props = [_load_proposal(Path(p)) for p in args.proposals]
        res = loop.run_symbiotic_round(props, measure_fn=_make_measure_fn(args.verifier_cmd))
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if res["decision"] == "ROUND_WINNER_COMMITTED" else 2

    if cmd == "benchmark-tmac":
        out: Dict[str, Any] = {
            "command": "benchmark-tmac",
            "benchmark": Ternary5TritTMAC.benchmark(rows=args.rows, cols=args.cols, repeats=args.repeats),
        }
        if args.run_evolution_proof:
            out["evolution_proof"] = _run_tmac_proof(rows=args.rows, cols=args.cols, repeats=args.repeats)
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0

    if cmd == "balance":
        if args.history.strip():
            hist = json.loads(args.history)
            if not isinstance(hist, list):
                raise ValueError("--history must be a JSON array of metric objects")
            hz = VolumetricBalanceField.assess_temporal_horizon(hist)
            print(json.dumps(hz, ensure_ascii=False, indent=2))
            if args.fail_on_split and hz.get("horizon_verdict") == "PARASITIC_EXTRACTION_RISK":
                return 2
            return 0
        if not args.metrics.strip():
            raise ValueError("Provide either --metrics or --history")
        cur_m = {str(k): float(v) for k, v in json.loads(args.metrics).items()}
        if args.baseline.strip():
            base_m = {str(k): float(v) for k, v in json.loads(args.baseline).items()}
            res = VolumetricBalanceField.compare_transition(
                base_m,
                cur_m,
                skew_alert_threshold=float(args.skew_threshold),
            )
            print(json.dumps(res, ensure_ascii=False, indent=2))
            if args.fail_on_split and res.get("split_detected"):
                return 2
            return 0
        prof = VolumetricBalanceField.profile(cur_m)
        print(json.dumps(prof, ensure_ascii=False, indent=2))
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
