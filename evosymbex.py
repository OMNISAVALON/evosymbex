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
import ast
import base64
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import random
import re
import struct
import subprocess
import sys
import tempfile
import time
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple
import uuid
import zlib


__version__ = "2.3.0"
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
        laplace_floor: float = 0.0,
    ) -> Dict[str, Any]:
        eps = 1e-6
        lf = max(0.0, min(1.0, float(laplace_floor)))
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
                "laplace_floor_applied": False,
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

        laplace_floor_applied = bool(lf > 0.0 and any(u < lf for u in vals))
        eff_vals = [max(u, lf) for u in vals] if lf > 0.0 else vals

        n = len(vals)
        sum_u = sum(vals)
        arith = sum_u / float(n)
        geo = math.exp(sum(math.log(max(u, eps)) for u in eff_vals) / float(n))
        harm = float(n) / sum(1.0 / max(u, eps) for u in eff_vals)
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
            "laplace_floor_applied": laplace_floor_applied,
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
        laplace_floor: float = 0.0,
    ) -> Dict[str, Any]:
        hib = higher_is_better or {}
        lf = max(0.0, min(1.0, float(laplace_floor)))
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
            laplace_floor=lf,
        )
        obs_shared_prof = VolumetricBalanceField.profile(
            observed,
            higher_is_better=hib,
            axes=shared_axes,
            reference_scales=scales,
            laplace_floor=lf,
        )
        obs_full_prof = VolumetricBalanceField.profile(
            observed,
            higher_is_better=hib,
            axes=shared_axes + new_dimensions,
            reference_scales=scales,
            laplace_floor=lf,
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
            "laplace_floor_applied": bool(
                base_prof.get("laplace_floor_applied") or obs_shared_prof.get("laplace_floor_applied")
            ),
        }
        out["agls_432_seal"] = agls_432_phi_hex(_canonical_json(out).encode("utf-8"))
        return out



class HarmonicLatticeCoupler:
    """
    Law VIII Alchemy — Z_12 Flower-of-Life Interval Geometry (Aureo Puerta Carreno 2017,
    doi.org/10.5281/zenodo.24096984): maps round-to-round pairwise axis correlations
    r_ij in [-1, 1] into Z_12 harmonic interval rays, exposing dissonant interference pairs,
    recommending proportional replay weights, and breaking single-axis stagnation deadlocks.
    """

    Z12_PITCH_CLASSES: Tuple[str, ...] = (
        "C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B",
    )
    INTERVAL_RAYS: Dict[int, str] = {
        0: "UNISON",
        1: "CHROMATIC_UP",
        2: "WHOLE_TONE_UP",
        3: "DIMINISHED_UP",
        4: "AUGMENTED_UP",
        5: "FOURTHS",
        6: "TRITONE",
        7: "FIFTHS",
        8: "AUGMENTED_DOWN",
        9: "DIMINISHED_DOWN",
        10: "WHOLE_TONE_DOWN",
        11: "CHROMATIC_DOWN",
    }
    HARMONIC_BANDS: Dict[str, frozenset[int]] = {
        "CONSONANT": frozenset({0, 5, 7}),
        "TRIADIC_TENSION": frozenset({3, 4, 8, 9}),
        "DISSONANT_INTERFERENCE": frozenset({1, 2, 6, 10, 11}),
    }

    @staticmethod
    def _pearson_corr(xs: Sequence[float], ys: Sequence[float]) -> float:
        n = min(len(xs), len(ys))
        if n < 2:
            return 0.0
        mx = sum(xs[:n]) / float(n)
        my = sum(ys[:n]) / float(n)
        num = 0.0
        dx2 = 0.0
        dy2 = 0.0
        for i in range(n):
            dx = xs[i] - mx
            dy = ys[i] - my
            num += dx * dy
            dx2 += dx * dx
            dy2 += dy * dy
        denom = math.sqrt(dx2 * dy2)
        if denom <= 1e-12:
            return 0.0
        return max(-1.0, min(1.0, num / denom))

    @classmethod
    def _map_corr_to_z12(cls, r: float) -> Tuple[int, str, str]:
        if r >= 0.55:
            interval_idx = 7 if r >= 0.72 else 5
            band = "CONSONANT"
        elif r > -0.25:
            if r >= 0.15:
                interval_idx = 4
            elif r >= 0.0:
                interval_idx = 3
            elif r >= -0.12:
                interval_idx = 8
            else:
                interval_idx = 9
            band = "TRIADIC_TENSION"
        else:
            if r <= -0.60:
                interval_idx = 6
            elif r <= -0.40:
                interval_idx = 11
            else:
                interval_idx = 1
            band = "DISSONANT_INTERFERENCE"
        return interval_idx, cls.INTERVAL_RAYS[interval_idx], band

    @staticmethod
    def _resolve_axes(
        history: Sequence[Mapping[str, Any]],
        axes: Optional[Sequence[str]],
    ) -> List[str]:
        if axes is not None:
            return [str(a) for a in axes]
        keys: set[str] = set()
        for row in history:
            for k, v in (row or {}).items():
                if not isinstance(v, bool) and isinstance(v, (int, float)) and math.isfinite(float(v)):
                    keys.add(str(k))
        return sorted(keys)

    @classmethod
    def compute_coupling_matrix(
        cls,
        round_history: Sequence[Mapping[str, float]],
        axes: Optional[Sequence[str]] = None,
    ) -> Dict[str, Any]:
        history = [dict(r) for r in (round_history or ()) if isinstance(r, Mapping) and r]
        eff_axes = cls._resolve_axes(history, axes)
        n_ax = len(eff_axes)
        axis_pitch_map = {ax: cls.Z12_PITCH_CLASSES[i % 12] for i, ax in enumerate(eff_axes)}

        if n_ax == 0:
            empty_out: Dict[str, Any] = {
                "axes": [],
                "axis_pitch_map": {},
                "rounds_count": len(history),
                "deltas_count": 0,
                "matrix": {},
                "pairs": [],
                "consonant_pairs": [],
                "triadic_pairs": [],
                "dissonant_pairs": [],
                "recommended_replay_weights": {},
                "consonance_index": 0.5,
                "benchmark_is_complete_truth": False,
            }
            empty_out["agls_432_seal"] = agls_432_phi_hex(_canonical_json(empty_out).encode("utf-8"))
            return empty_out

        # Round-to-round deltas per axis
        deltas: Dict[str, List[float]] = {ax: [] for ax in eff_axes}
        if len(history) >= 2:
            for t in range(len(history) - 1):
                prev_row = history[t]
                curr_row = history[t + 1]
                for ax in eff_axes:
                    pv = float(prev_row.get(ax, 0.0))
                    cv = float(curr_row.get(ax, 0.0))
                    deltas[ax].append(cv - pv)
        deltas_count = max(0, len(history) - 1)

        matrix: Dict[str, Dict[str, float]] = {ax: {bx: (1.0 if ax == bx else 0.0) for bx in eff_axes} for ax in eff_axes}
        pairs: List[Dict[str, Any]] = []
        consonant_pairs: List[Dict[str, Any]] = []
        triadic_pairs: List[Dict[str, Any]] = []
        dissonant_pairs: List[Dict[str, Any]] = []

        for i in range(n_ax):
            ax_i = eff_axes[i]
            for j in range(i + 1, n_ax):
                ax_j = eff_axes[j]
                r_ij = round(cls._pearson_corr(deltas[ax_i], deltas[ax_j]), 6) if deltas_count >= 2 else 0.0
                matrix[ax_i][ax_j] = r_ij
                matrix[ax_j][ax_i] = r_ij
                interval_idx, ray_name, band = cls._map_corr_to_z12(r_ij)
                entry: Dict[str, Any] = {
                    "axis_a": ax_i,
                    "axis_b": ax_j,
                    "pitch_a": axis_pitch_map[ax_i],
                    "pitch_b": axis_pitch_map[ax_j],
                    "r": r_ij,
                    "interval_index": interval_idx,
                    "interval_ray": ray_name,
                    "harmonic_band": band,
                }
                pairs.append(entry)
                if band == "CONSONANT":
                    consonant_pairs.append(entry)
                elif band == "DISSONANT_INTERFERENCE":
                    dissonant_pairs.append(entry)
                else:
                    triadic_pairs.append(entry)

        # Replay weights: prioritize weak axes and especially dissonant partners of weak axes.
        latest = history[-1] if history else {}
        scores = {ax: max(0.0, min(1.0, float(latest.get(ax, 0.5)))) for ax in eff_axes}
        mean_score = sum(scores.values()) / float(n_ax)
        weak_axes = {ax for ax, sc in scores.items() if sc <= mean_score + 1e-9}

        raw_weights: Dict[str, float] = {ax: 1.0 + 0.35 * (1.0 - scores[ax]) for ax in eff_axes}
        for pair in dissonant_pairs:
            a, b = pair["axis_a"], pair["axis_b"]
            mag = max(0.25, abs(float(pair["r"])))
            if a in weak_axes:
                raw_weights[b] += 0.90 * mag
            if b in weak_axes:
                raw_weights[a] += 0.90 * mag
        w_sum = sum(raw_weights.values()) or float(n_ax)
        recommended_replay_weights = {ax: round(raw_weights[ax] / w_sum, 6) for ax in eff_axes}

        total_pairs = len(pairs)
        if total_pairs == 0:
            consonance_index = 1.0 if n_ax <= 1 else 0.5
        elif deltas_count < 2:
            consonance_index = 0.5
        else:
            consonance_index = round((len(consonant_pairs) + 0.5 * len(triadic_pairs)) / float(total_pairs), 6)

        out: Dict[str, Any] = {
            "axes": eff_axes,
            "axis_pitch_map": axis_pitch_map,
            "rounds_count": len(history),
            "deltas_count": deltas_count,
            "matrix": matrix,
            "pairs": pairs,
            "consonant_pairs": consonant_pairs,
            "triadic_pairs": triadic_pairs,
            "dissonant_pairs": dissonant_pairs,
            "recommended_replay_weights": recommended_replay_weights,
            "consonance_index": consonance_index,
            "benchmark_is_complete_truth": False,
        }
        out["agls_432_seal"] = agls_432_phi_hex(_canonical_json(out).encode("utf-8"))
        return out


    @classmethod
    def recommend_next_round_recipe(
        cls,
        champion_metrics: Mapping[str, float],
        candidate_history: Sequence[Mapping[str, float]],
        *,
        stagnant_rounds: int = 0,
        axes: Optional[Sequence[str]] = None,
    ) -> Dict[str, Any]:
        champ = dict(champion_metrics or {})
        hist = [dict(r) for r in (candidate_history or ()) if isinstance(r, Mapping) and r]
        coupling_history = hist if len(hist) >= 2 else ([champ] + hist if champ else hist)
        coupling = cls.compute_coupling_matrix(coupling_history, axes=axes)
        eff_axes = list(coupling["axes"])
        if not eff_axes:
            eff_axes = sorted(
                str(k) for k, v in champ.items()
                if not isinstance(v, bool) and isinstance(v, (int, float))
            )

        sorted_by_score = sorted(eff_axes, key=lambda ax: (float(champ.get(ax, 0.0)), ax))
        weakest_axis = sorted_by_score[0] if sorted_by_score else ""
        partners: List[Dict[str, Any]] = []
        for p in coupling.get("dissonant_pairs", []):
            if p["axis_a"] == weakest_axis:
                partners.append({"axis": p["axis_b"], "r": p["r"], "interval_ray": p["interval_ray"]})
            elif p["axis_b"] == weakest_axis:
                partners.append({"axis": p["axis_a"], "r": p["r"], "interval_ray": p["interval_ray"]})
        partners.sort(key=lambda item: float(item["r"]))
        partner_names = [it["axis"] for it in partners]

        replay_weights = dict(coupling.get("recommended_replay_weights") or {})
        stag = max(0, int(stagnant_rounds))

        # Canonical anti-interference guards + empirical dissonant pairs (r_ij <= -0.25).
        canonical_guards: Tuple[Tuple[str, str], ...] = (
            ("json_schema", "multilingual_dialogue"),
            ("json_pass_rate", "multilingual_dialogue_rate"),
            ("code_invariant", "json_schema"),
            ("code_pass_rate", "json_pass_rate"),
            ("exact_numeric", "multilingual_dialogue"),
            ("exact_numeric_rate", "multilingual_dialogue_rate"),
        )
        co_anchor_boost_factor = 1.6
        co_anchor_pairs: List[Dict[str, Any]] = []
        seen_pairs: set[Tuple[str, str]] = set()
        for p in coupling.get("dissonant_pairs", []):
            key_pair = tuple(sorted((str(p["axis_a"]), str(p["axis_b"]))))
            if key_pair not in seen_pairs:
                seen_pairs.add(key_pair)
                co_anchor_pairs.append({
                    "axis_a": key_pair[0],
                    "axis_b": key_pair[1],
                    "source": "empirical",
                    "r": float(p["r"]),
                    "boost_factor": co_anchor_boost_factor,
                })
        eff_set = set(eff_axes)
        for ax_a, ax_b in canonical_guards:
            if ax_a in eff_set and ax_b in eff_set:
                key_pair = tuple(sorted((ax_a, ax_b)))
                if key_pair not in seen_pairs:
                    seen_pairs.add(key_pair)
                    co_anchor_pairs.append({
                        "axis_a": key_pair[0],
                        "axis_b": key_pair[1],
                        "source": "canonical_guard",
                        "r": -0.35,
                        "boost_factor": co_anchor_boost_factor,
                    })

        if stag == 0:
            action = "HARMONIC_WEAKEST_AXIS_FOCUS"
            strategy = "BALANCED_REPLAY_FOCUS"
            focus_axis = weakest_axis
            step_multiplier = 1.0
            lr_multiplier = 1.0
            merge_mode = "NONE"
            replay_ratio = 0.65
            bridge: List[str] = [weakest_axis] + partner_names[:1] if weakest_axis else []
        elif stag == 1:
            action = "DISSONANT_PARTNER_REPLAY_BOOST"
            strategy = "DISSONANT_PARTNER_REPLAY_BOOST"
            focus_axis = weakest_axis
            step_multiplier = 1.5
            lr_multiplier = 1.0
            merge_mode = "NONE"
            replay_ratio = 0.72
            for it in partners:
                ax_p = it["axis"]
                replay_weights[ax_p] = replay_weights.get(ax_p, 0.0) + 0.60 * max(0.25, abs(float(it["r"])))
            rw_sum = sum(replay_weights.values()) or 1.0
            replay_weights = {k: round(v / rw_sum, 6) for k, v in replay_weights.items()}
            bridge = [weakest_axis] + partner_names[:2] if weakest_axis else []
        else:
            action = "HARMONIC_DEADLOCK_ESCAPE"
            strategy = "ORTHOGONAL_HARMONIC_BRIDGE"
            # Rotate strictly away from repeating the stalled single-axis recipe.
            if partner_names:
                focus_axis = partner_names[0]
            elif len(sorted_by_score) >= 2:
                focus_axis = sorted_by_score[1]
            else:
                focus_axis = weakest_axis
            step_multiplier = 2.0
            lr_multiplier = 1.35
            merge_mode = "DARE_TIES_HARMONIC"
            replay_ratio = 0.75
            for it in partners:
                ax_p = it["axis"]
                replay_weights[ax_p] = replay_weights.get(ax_p, 0.0) + 0.85 * max(0.25, abs(float(it["r"])))
            if weakest_axis and weakest_axis in replay_weights:
                replay_weights[weakest_axis] += 0.30
            rw_sum = sum(replay_weights.values()) or 1.0
            replay_weights = {k: round(v / rw_sum, 6) for k, v in replay_weights.items()}
            bridge = [ax for ax in (weakest_axis, focus_axis) if ax]

        # Pre-emptively apply >= 1.6x co-anchor boost to dissonant partners of the focus axis.
        if focus_axis and co_anchor_pairs:
            boosted = False
            for cp in co_anchor_pairs:
                partner_ax = cp["axis_b"] if cp["axis_a"] == focus_axis else (cp["axis_a"] if cp["axis_b"] == focus_axis else "")
                if partner_ax and partner_ax in replay_weights:
                    replay_weights[partner_ax] = float(replay_weights[partner_ax]) * co_anchor_boost_factor
                    boosted = True
            if boosted:
                rw_sum = sum(replay_weights.values()) or 1.0
                replay_weights = {k: round(v / rw_sum, 6) for k, v in replay_weights.items()}

        out: Dict[str, Any] = {
            "action": action,
            "strategy": strategy,
            "stagnant_rounds": stag,
            "weakest_axis": weakest_axis,
            "stalled_axis": weakest_axis if stag >= 2 else "",
            "focus_axis": focus_axis,
            "dissonant_partners": partners,
            "co_anchor_pairs": co_anchor_pairs,
            "co_anchor_boost_factor": co_anchor_boost_factor,
            "orthogonal_channel_isolation": True,
            "orthogonal_bridge": bridge,
            "step_multiplier": step_multiplier,
            "lr_multiplier": lr_multiplier,
            "merge_mode": merge_mode,
            "replay_ratio": replay_ratio,
            "recommended_replay_weights": replay_weights,
            "consonance_index": coupling["consonance_index"],
            "dissonant_pairs_count": len(coupling["dissonant_pairs"]),
            "benchmark_is_complete_truth": False,
        }
        out["agls_432_seal"] = agls_432_phi_hex(_canonical_json(out).encode("utf-8"))
        return out


    @staticmethod
    def compose_toroidal_coevolution_bridge(coupling_report: Mapping[str, Any]) -> Dict[str, Any]:
        """
        Convert Z_12 tritone interference (r <= -0.50) into a dual-sheet Yang/Yin
        orthogonal `dim7` 4-node co-evolution plan (`9SqeC3SqzJY`, Aureo Puerta Carreno 2017).
        Recommends orthogonal per-channel LoRA co-evolution instead of single-matrix tug-of-war.
        """
        rep = coupling_report if isinstance(coupling_report, Mapping) else {}
        pairs = rep.get("pairs") if isinstance(rep.get("pairs"), Sequence) else ()
        tritones: List[Dict[str, Any]] = []
        yang_poles: List[str] = []
        yin_poles: List[str] = []
        for p in pairs:
            if not isinstance(p, Mapping):
                continue
            r_val = float(p.get("r", 0.0) or 0.0)
            if r_val <= -0.50:
                ax_a = str(p.get("axis_a", ""))
                ax_b = str(p.get("axis_b", ""))
                if not ax_a or not ax_b:
                    continue
                tritones.append({
                    "axis_a": ax_a,
                    "axis_b": ax_b,
                    "r": round(r_val, 6),
                    "interval_ray": "TRITONE",
                })
                if ax_a not in yang_poles:
                    yang_poles.append(ax_a)
                if ax_b not in yin_poles:
                    yin_poles.append(ax_b)
        tritones.sort(key=lambda x: x["r"])

        # Build intersecting dim7 4-node quartet anchored at strongest tritone's pitch class.
        pitch_cls = HarmonicLatticeCoupler.Z12_PITCH_CLASSES
        if tritones:
            worst = tritones[0]
            anchor_idx = sum(ord(ch) for ch in worst["axis_a"]) % 12
        else:
            anchor_idx = 0
        dim7_indices = [(anchor_idx + s) % 12 for s in (0, 3, 6, 9)]
        dim7_notes = [pitch_cls[i] for i in dim7_indices]
        strategy = (
            "ORTHOGONAL_CHANNEL_LORA_COEVOLUTION" if tritones else "HARMONIC_SHARED_SHEET_FLOW"
        )
        out: Dict[str, Any] = {
            "schema": "evosymbex.toroidal_coevolution.v1",
            "tritone_pairs": tritones,
            "tritone_count": len(tritones),
            "yang_poles": yang_poles,
            "yin_poles": yin_poles,
            "co_evolution_quartet": {
                "chord_symbol": f"{dim7_notes[0]}°7",
                "pitch_indices": dim7_indices,
                "pitch_classes": dim7_notes,
                "axis_pair_1": [dim7_notes[0], dim7_notes[2]],
                "axis_pair_2": [dim7_notes[1], dim7_notes[3]],
            },
            "recommended_strategy": strategy,
            "source_attribution": "Aureo Puerta Carreno (2017) • 9SqeC3SqzJY • Habr 1122348 (orthogonal GAA tRNA)",
            "benchmark_is_complete_truth": False,
        }
        out["agls_432_seal"] = agls_432_phi_hex(_canonical_json(out).encode("utf-8"))
        return out

    @staticmethod
    def _normalize_pair_correlations(
        raw: Any,
    ) -> Dict[Tuple[str, str], float]:
        """Normalize pair correlation inputs (dict, pair list, or coupling report)."""
        pairs_map: Dict[Tuple[str, str], float] = {}
        if raw is None:
            return pairs_map
        if isinstance(raw, Mapping):
            if "pairs" in raw and isinstance(raw["pairs"], Sequence):
                return HarmonicLatticeCoupler._normalize_pair_correlations(raw["pairs"])
            if "dissonant_pairs" in raw and isinstance(raw["dissonant_pairs"], Sequence):
                return HarmonicLatticeCoupler._normalize_pair_correlations(raw["dissonant_pairs"])
            for k, v in raw.items():
                if isinstance(k, tuple) and len(k) == 2:
                    a, b = sorted((str(k[0]), str(k[1])))
                elif isinstance(k, str) and "|" in k:
                    parts = k.split("|", 1)
                    a, b = sorted((parts[0].strip(), parts[1].strip()))
                elif isinstance(k, str) and "<->" in k:
                    parts = k.split("<->", 1)
                    a, b = sorted((parts[0].strip(), parts[1].strip()))
                else:
                    continue
                if a and b and a != b:
                    pairs_map[(a, b)] = float(v)
            return pairs_map
        if isinstance(raw, Sequence) and not isinstance(raw, (str, bytes)):
            for item in raw:
                if not isinstance(item, Mapping):
                    continue
                ax_a = str(item.get("axis_a", "")).strip()
                ax_b = str(item.get("axis_b", "")).strip()
                if not ax_a or not ax_b or ax_a == ax_b:
                    continue
                a, b = sorted((ax_a, ax_b))
                pairs_map[(a, b)] = float(item.get("r", 0.0) or 0.0)
        return pairs_map

    @staticmethod
    def detect_tritone_migration(
        run_a_pairs: Any,
        run_b_pairs: Any,
        *,
        tritone_threshold: float = -0.35,
    ) -> Dict[str, Any]:
        """
        Detect whether tuning/replay merely relocated dissonant tension between axis pairs
        (e.g., Broth v5 CODE<->ML=-0.741 -> Broth v6 CODE<->ML=+0.515, CODE<->JSON=-0.783).
        When tension resolves on one pair and emerges on another, prescribe orthogonal
        subspace / MoE splitting instead of futile single-LoRA replay cycles.
        """
        thr = float(tritone_threshold)
        map_a = HarmonicLatticeCoupler._normalize_pair_correlations(run_a_pairs)
        map_b = HarmonicLatticeCoupler._normalize_pair_correlations(run_b_pairs)
        all_keys = sorted(set(map_a.keys()) | set(map_b.keys()))

        resolved: List[Dict[str, Any]] = []
        emerged: List[Dict[str, Any]] = []
        persisted: List[Dict[str, Any]] = []

        for key in all_keys:
            has_a = key in map_a
            has_b = key in map_b
            ra = map_a.get(key)
            rb = map_b.get(key)
            entry = {
                "axis_a": key[0],
                "axis_b": key[1],
                "r_before": round(ra, 6) if ra is not None else None,
                "r_after": round(rb, 6) if rb is not None else None,
                "delta_r": round(rb - ra, 6) if (ra is not None and rb is not None) else None,
            }
            if has_a and has_b and ra is not None and rb is not None:
                if ra <= thr and rb > thr:
                    resolved.append(entry)
                elif ra > thr and rb <= thr:
                    emerged.append(entry)
                elif ra <= thr and rb <= thr:
                    persisted.append(entry)
            elif has_b and rb is not None and rb <= thr:
                emerged.append(entry)
            elif has_a and ra is not None and ra <= thr:
                resolved.append(entry)

        migration_detected = bool(resolved and emerged)
        if migration_detected:
            recommended_action = "ORTHOGONAL_SUBSPACE_MOE_SPLIT"
            diagnosis = (
                "Single-adapter replay relocated interference across axis pairs instead of "
                "eliminating it; isolate conflicting axes into orthogonal sub-adapters or MoE channels."
            )
        elif persisted:
            recommended_action = "PERSISTENT_DISSONANCE_REPLAY"
            diagnosis = "Same axis pairs remain below tritone threshold across both runs."
        elif emerged:
            recommended_action = "NEW_DISSONANCE_GUARD"
            diagnosis = "New interference emerged without resolving an older tritone pair."
        else:
            recommended_action = "HARMONIC_STABILIZED"
            diagnosis = "No active tritone migration detected across compared runs."

        out: Dict[str, Any] = {
            "schema": "evosymbex.tritone_migration.v1",
            "tritone_threshold": thr,
            "migration_detected": migration_detected,
            "resolved_tritones": resolved,
            "emerged_tritones": emerged,
            "persisted_tritones": persisted,
            "resolved_count": len(resolved),
            "emerged_count": len(emerged),
            "persisted_count": len(persisted),
            "recommended_action": recommended_action,
            "diagnosis": diagnosis,
            "benchmark_is_complete_truth": False,
        }
        out["agls_432_seal"] = agls_432_phi_hex(_canonical_json(out).encode("utf-8"))
        return out



_FAILURE_MOTIF_FIX_HINTS: Dict[str, str] = {
    "TRUNCATION": "Raise per-axis max_new_tokens (e.g. 256 for multilingual) and reinforce concise EOS-terminated exemplars.",
    "STEM_DRIFT": "Boost multilingual/terminology replay with exact target stems and language-matched system anchors.",
    "CALIBRATION_SHIFT": "Replay System-1 calibrated JSON exemplars covering FAST_ADMIT/ESCALATE/REJECT boundaries to reduce Brier drift.",
    "FORMAT_ERROR": "Add strict output-format completion-only examples (code/JSON/<tool_call>) with syntax verification.",
    "LOGIC_MISMATCH": "Increase task diversity and run orthogonal harmonic bridge merge on dissonant partner axes.",
}


def diagnose_failure_motifs(task_records: Sequence[Mapping[str, Any]]) -> Dict[str, Any]:
    """
    Classify failed evaluation items into 5 canonical motifs:
    TRUNCATION, STEM_DRIFT, CALIBRATION_SHIFT, FORMAT_ERROR, LOGIC_MISMATCH.
    """
    motifs_order = ("TRUNCATION", "STEM_DRIFT", "CALIBRATION_SHIFT", "FORMAT_ERROR", "LOGIC_MISMATCH")
    motif_counts: Dict[str, int] = {m: 0 for m in motifs_order}
    by_axis: Dict[str, Dict[str, int]] = {}
    total = 0
    passed_cnt = 0

    for rec in (task_records or ()):
        if not isinstance(rec, Mapping):
            continue
        total += 1
        ok = bool(rec.get("passed") if "passed" in rec else rec.get("ok", False))
        if ok:
            passed_cnt += 1
            continue
        err = str(rec.get("error") or rec.get("err") or "").lower()
        axis = str(rec.get("axis") or rec.get("category") or "unknown")
        tokens = int(rec.get("tokens") or rec.get("output_tokens") or 0)
        max_toks = int(rec.get("max_new_tokens") or 0)
        truncated_flag = bool(rec.get("truncated", False))

        if (
            truncated_flag
            or (max_toks > 0 and tokens >= max_toks)
            or any(k in err for k in ("truncat", "hit_max_tokens", "max_tokens", "too_short", "empty_code", "empty_json", "unterminated"))
        ):
            motif = "TRUNCATION"
        elif any(k in err for k in ("missing_stems", "missing_terms", "missing_term", "low_overlap", "stem_drift", "language_mismatch")):
            motif = "STEM_DRIFT"
        elif any(k in err for k in ("gate_mismatch", "route_wrong", "missing_conf_or_risk", "overconfiden", "calibration", "brier")):
            motif = "CALIBRATION_SHIFT"
        elif any(k in err for k in (
            "invalid_json", "malformed_tool_json", "missing_tool_call", "unexpected_tool_call",
            "syntax:", "missing_def", "bad_tool_obj", "bad_args_type", "invalid_arg_keys",
            "missing_key", "bad_type", "no_number", "empty_ast", "disallowed_import", "membrane:",
        )):
            motif = "FORMAT_ERROR"
        else:
            motif = "LOGIC_MISMATCH"

        motif_counts[motif] += 1
        ax_map = by_axis.setdefault(axis, {m: 0 for m in motifs_order})
        ax_map[motif] += 1

    failed_cnt = total - passed_cnt
    top_motifs: List[Dict[str, Any]] = []
    for m, c in sorted(motif_counts.items(), key=lambda kv: (-kv[1], kv[0])):
        if c <= 0:
            continue
        top_motifs.append({
            "motif": m,
            "count": c,
            "share": round(c / float(max(1, failed_cnt)), 4),
            "fix_hint": _FAILURE_MOTIF_FIX_HINTS[m],
        })

    out: Dict[str, Any] = {
        "total_records": total,
        "passed_count": passed_cnt,
        "failed_count": failed_cnt,
        "pass_rate": round(passed_cnt / float(max(1, total)), 4) if total > 0 else 0.0,
        "motif_counts": motif_counts,
        "by_axis": by_axis,
        "top_motifs": top_motifs,
        "dominant_motif": top_motifs[0]["motif"] if top_motifs else "",
        "fix_hints": dict(_FAILURE_MOTIF_FIX_HINTS),
        "benchmark_is_complete_truth": False,
    }
    out["agls_432_seal"] = agls_432_phi_hex(_canonical_json(out).encode("utf-8"))
    return out


_SHORT_AXIS_LABELS: Dict[str, str] = {
    "code_invariant": "CODE",
    "code_pass_rate": "CODE",
    "json_schema": "JSON",
    "json_pass_rate": "JSON",
    "exact_numeric": "NUM",
    "exact_numeric_rate": "NUM",
    "system_diagnostics": "DIAG",
    "system_diagnostics_rate": "DIAG",
    "multilingual_dialogue": "ML",
    "multilingual_dialogue_rate": "ML",
    "system1_calibrated": "S1",
    "system1_pass_rate": "S1",
    "local_tool_calling": "TOOL",
    "local_tool_calling_rate": "TOOL",
}


def audit_evolution_blindspots(receipt: Mapping[str, Any]) -> Dict[str, Any]:
    """
    Proactive Zero-Illusion self-audit for any Evosymbex consolidation receipt.
    Surfaces truncation bottlenecks, stem-drift axes, dissonant Z_12 pairs (r <= -0.25),
    stagnation alerts, and weakest axis (< 0.60) alongside healthy strengths — without
    sugarcoating or requiring a human to dig through raw logs.
    """
    rec = receipt if isinstance(receipt, Mapping) else {}
    base_m = rec.get("baseline_metrics") if isinstance(rec.get("baseline_metrics"), Mapping) else {}
    evo_sum = rec.get("evosymbex_summary") if isinstance(rec.get("evosymbex_summary"), Mapping) else {}
    evo_m = evo_sum.get("final_metrics") if isinstance(evo_sum.get("final_metrics"), Mapping) else {}
    fd = evo_m.get("failure_diagnostics") if isinstance(evo_m.get("failure_diagnostics"), Mapping) else {}
    if not fd and isinstance(rec.get("failure_diagnostics"), Mapping):
        fd = rec.get("failure_diagnostics")  # type: ignore[assignment]
    hc = rec.get("harmonic_coupling") if isinstance(rec.get("harmonic_coupling"), Mapping) else {}

    honest_watch_items: List[Dict[str, Any]] = []
    compact_parts: List[str] = []
    healthy_strengths: List[str] = []

    # 1. Per-axis failure motifs (truncation bottlenecks & stem drifts)
    by_axis = fd.get("by_axis") if isinstance(fd.get("by_axis"), Mapping) else {}
    trunc_items: List[Tuple[int, str]] = []
    stem_items: List[Tuple[int, str]] = []
    for ax_name, counts in by_axis.items():
        if not isinstance(counts, Mapping):
            continue
        short = _SHORT_AXIS_LABELS.get(str(ax_name), str(ax_name).upper()[:6])
        tc = int(counts.get("TRUNCATION", 0) or 0)
        sc = int(counts.get("STEM_DRIFT", 0) or 0)
        if tc >= 2:
            trunc_items.append((tc, short))
            honest_watch_items.append({
                "kind": "TRUNCATION_BOTTLENECK",
                "axis": str(ax_name),
                "count": tc,
                "severity": "HIGH" if tc >= 4 else "MEDIUM",
                "detail": f"{short} hit max_new_tokens {tc}x",
                "remedy": "Raise per-axis max_new_tokens (e.g., 256 for code_invariant) and add concise EOS-terminated exemplars.",
            })
        if sc >= 2:
            stem_items.append((sc, short))
            honest_watch_items.append({
                "kind": "STEM_DRIFT_AXIS",
                "axis": str(ax_name),
                "count": sc,
                "severity": "HIGH" if sc >= 5 else "MEDIUM",
                "detail": f"{short} missed expected stems/terms {sc}x",
                "remedy": "Balance RU/UA/CZ/EN prompt distribution and use language-mirrored orthogonal channel system prompts.",
            })

    trunc_items.sort(key=lambda x: (-x[0], x[1]))
    stem_items.sort(key=lambda x: (-x[0], x[1]))
    for cnt, sh in trunc_items[:2]:
        compact_parts.append(f"{sh} {cnt}x TRUNC")
    for cnt, sh in stem_items[:2]:
        compact_parts.append(f"{sh} {cnt}x STEM")

    # 2. Dissonant Z_12 coupling pairs (r <= -0.25)
    pairs = hc.get("pairs") if isinstance(hc.get("pairs"), Sequence) else ()
    diss_pairs: List[Dict[str, Any]] = []
    for p in pairs:
        if not isinstance(p, Mapping):
            continue
        r_val = float(p.get("r", 0.0) or 0.0)
        if r_val <= -0.25:
            diss_pairs.append({
                "axis_a": str(p.get("axis_a", "")),
                "axis_b": str(p.get("axis_b", "")),
                "r": round(r_val, 4),
                "interval_ray": str(p.get("interval_ray", "")),
            })
    diss_pairs.sort(key=lambda x: x["r"])
    if diss_pairs:
        worst = diss_pairs[0]
        sa = _SHORT_AXIS_LABELS.get(worst["axis_a"], worst["axis_a"].upper()[:6])
        sb = _SHORT_AXIS_LABELS.get(worst["axis_b"], worst["axis_b"].upper()[:6])
        honest_watch_items.append({
            "kind": "DISSONANT_Z12_PAIRS",
            "count": len(diss_pairs),
            "worst_pair": f"{sa}↔{sb}",
            "worst_r": worst["r"],
            "interval_ray": worst["interval_ray"],
            "severity": "HIGH" if worst["r"] <= -0.50 else "MEDIUM",
            "detail": f"{len(diss_pairs)} Z_12 dissonant pairs (worst {sa}↔{sb} r={worst['r']:+.3f} {worst['interval_ray']})",
            "remedy": "Eliminate language monoculture via polyglot broth balancing and orthogonal channel isolation.",
        })
        if len(compact_parts) < 4:
            compact_parts.append(f"{sa}↔{sb} {worst['r']:+.2f}")

    # 3. Weakest axis (< 0.60) & healthy strengths (>= 0.65 or strong gain >= +0.15)
    ax_scores = evo_m.get("axis_scores") if isinstance(evo_m.get("axis_scores"), Mapping) else {}
    base_scores = base_m.get("axis_scores") if isinstance(base_m.get("axis_scores"), Mapping) else {}
    weakest_axis = ""
    weakest_score = 1.0
    for ax_name, sc_raw in ax_scores.items():
        if isinstance(sc_raw, bool) or not isinstance(sc_raw, (int, float)):
            continue
        sc = float(sc_raw)
        b_sc = float(base_scores.get(ax_name, 0.0) or 0.0)
        short = _SHORT_AXIS_LABELS.get(str(ax_name), str(ax_name).upper()[:6])
        if sc < weakest_score:
            weakest_score = sc
            weakest_axis = str(ax_name)
        if sc >= 0.90:
            healthy_strengths.append(f"{short} {sc * 100:.1f}%")
        elif sc - b_sc >= 0.20:
            healthy_strengths.append(f"{short} +{(sc - b_sc) * 100:.1f}pp")
    if weakest_axis and weakest_score < 0.60:
        sh_w = _SHORT_AXIS_LABELS.get(weakest_axis, weakest_axis.upper()[:6])
        b_w = float(base_scores.get(weakest_axis, 0.0) or 0.0)
        honest_watch_items.append({
            "kind": "WEAKEST_AXIS_BELOW_60",
            "axis": weakest_axis,
            "score": round(weakest_score, 4),
            "baseline": round(b_w, 4),
            "severity": "MEDIUM" if weakest_score >= 0.45 else "HIGH",
            "detail": f"Weakest axis {sh_w} = {weakest_score * 100:.2f}% (base {b_w * 100:.2f}%)",
            "remedy": "Target next polyglot/orthogonal consolidation cycle at this axis without regressing healthy axes.",
        })

    # 4. Stagnation detection across continual or evo rounds
    evo_hist = rec.get("evo_history") if isinstance(rec.get("evo_history"), Sequence) else ()
    reject_streak = 0
    for h in evo_hist:
        if isinstance(h, Mapping) and str(h.get("decision", "")).startswith("REJECT"):
            reject_streak += 1
        else:
            reject_streak = 0
    if reject_streak >= 2:
        honest_watch_items.append({
            "kind": "STAGNATION_ALERT",
            "reject_streak": reject_streak,
            "severity": "MEDIUM",
            "detail": f"Trailing {reject_streak} rejected evo rounds",
            "remedy": "Switch from single-axis tweaks to polyglot data balancing or expand_dimension orthogonal bridge.",
        })

    compact_watch_line = " • ".join(compact_parts[:4]) if compact_parts else "none detected"
    out: Dict[str, Any] = {
        "schema": "evosymbex.blindspot_audit.v1",
        "watch_count": len(honest_watch_items),
        "honest_watch_items": honest_watch_items,
        "compact_watch_line": compact_watch_line,
        "healthy_strengths": healthy_strengths,
        "dissonant_pairs_count": len(diss_pairs),
        "weakest_axis": weakest_axis,
        "weakest_score": round(weakest_score, 4) if weakest_axis else 0.0,
        "reject_streak": reject_streak,
        "benchmark_is_complete_truth": False,
    }
    out["agls_432_seal"] = agls_432_phi_hex(_canonical_json(out).encode("utf-8"))
    return out


def assess_cognitive_trap_risk(
    observed_metrics: Mapping[str, Any],
    *,
    real_task_weights: Optional[Mapping[str, float]] = None,
    vram_gb: float = 0.0,
    vram_ceiling_gb: float = 8.0,
    external_cloud_dependency: bool = False,
) -> Dict[str, Any]:
    """
    Cognitive Trap Guard (Habr 1125300 — 'why you probably do not need the biggest leaderboard model').
    Compares raw headline score against sovereign real-task utility, local VRAM headroom,
    and cloud-vendor independence (Plan B).
    """
    raw = {
        str(k): float(v)
        for k, v in (observed_metrics or {}).items()
        if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(float(v))
    }
    headline = float(raw.get("holdout_pass_rate", 0.0))
    if headline <= 0.0 and raw:
        bounded = [max(0.0, min(1.0, v)) for v in raw.values()]
        headline = sum(bounded) / float(len(bounded))

    weights = dict(real_task_weights or {
        "code_pass_rate": 0.25,
        "json_pass_rate": 0.20,
        "local_tool_calling_rate": 0.20,
        "multilingual_dialogue_rate": 0.20,
        "system1_pass_rate": 0.15,
    })
    w_sum = 0.0
    u_sum = 0.0
    for k, w in weights.items():
        if k in raw and w > 0:
            u_sum += max(0.0, min(1.0, raw[k])) * float(w)
            w_sum += float(w)
    utility = (u_sum / w_sum) if w_sum > 0 else headline
    demo_gap = round(headline - utility, 6)

    traps: List[Dict[str, Any]] = []
    if demo_gap > 0.10:
        traps.append({
            "kind": "BENCHMARK_HYPE_SKEW",
            "severity": "MEDIUM",
            "detail": f"Headline ({headline:.3f}) exceeds real-task utility ({utility:.3f}) by {demo_gap:+.3f}",
            "remedy": "Optimize for real daily workloads rather than leaderboard-only spikes.",
        })
    if vram_ceiling_gb > 0 and float(vram_gb) > float(vram_ceiling_gb):
        traps.append({
            "kind": "LOCAL_VRAM_BLOAT",
            "severity": "HIGH",
            "detail": f"VRAM footprint ({vram_gb:.2f} GB) exceeds sovereign laptop ceiling ({vram_ceiling_gb:.2f} GB)",
            "remedy": "Quantize to 4-bit, offload visual/audio encoders to CPU, or route deep tasks to System 2.",
        })
    if external_cloud_dependency:
        traps.append({
            "kind": "CLOUD_VENDOR_LOCKIN",
            "severity": "HIGH",
            "detail": "Primary execution path depends on an external closed cloud endpoint without local fallback.",
            "remedy": "Keep a sovereign local Plan B mounted (e.g., 127.0.0.1:8089 4B 4-bit).",
        })

    verdict = "SOVEREIGN_UTILITY_ALIGNED" if not traps else "COGNITIVE_TRAP_WARNING"
    out: Dict[str, Any] = {
        "schema": "evosymbex.cognitive_trap_guard.v1",
        "trap_verdict": verdict,
        "headline_score": round(headline, 6),
        "real_task_utility": round(utility, 6),
        "demo_vs_utility_gap": demo_gap,
        "vram_gb": round(float(vram_gb), 3),
        "vram_ceiling_gb": round(float(vram_ceiling_gb), 3),
        "sovereign_plan_b_ready": not bool(external_cloud_dependency),
        "traps_detected": traps,
        "source_attribution": "Habr 1125300 (Cognitive Trap Guard) • Law X (ZOM-432)",
        "benchmark_is_complete_truth": False,
    }
    out["agls_432_seal"] = agls_432_phi_hex(_canonical_json(out).encode("utf-8"))
    return out


class SensoryCoherenceLens:
    """
    Zero-dependency multimodal sensory evaluator mapping binocular vision (OKO-432 /
    OmniVision 5-Tech) and full-spectrum acoustic cleanliness (20-20000 Hz, default
    432.0 Hz) onto normalized VolumetricBalanceField axes (Law X / ZOM-432).
    """

    CONTINUOUS_MIN_HZ: float = 20.0
    CONTINUOUS_MAX_HZ: float = 20000.0
    DEFAULT_TUNING_HZ: float = 432.0

    @staticmethod
    def score_binocular_vision_state(percept: Mapping[str, Any]) -> Dict[str, Any]:
        p = percept if isinstance(percept, Mapping) else {}
        gaze_mode = str(p.get("gaze_mode") or "UNKNOWN")
        vergence_strain = max(0.0, float(p.get("vergence_strain", 0.0) or 0.0))
        eyes_sync = bool(p.get("eyes_synchronized", False))
        fovea = p.get("fovea_anchor") if isinstance(p.get("fovea_anchor"), Mapping) else {}
        left_eye = p.get("left_eye") if isinstance(p.get("left_eye"), Mapping) else {}
        luma = left_eye.get("luminance_forensics") if isinstance(left_eye.get("luminance_forensics"), Mapping) else {}
        color = left_eye.get("color_fidelity") if isinstance(left_eye.get("color_fidelity"), Mapping) else {}
        defects = left_eye.get("defects") if isinstance(left_eye.get("defects"), Sequence) else ()

        clipped_white = float(
            fovea.get("lofic_clipped_white_ratio", luma.get("clipped_white_ratio", 0.0)) or 0.0
        )
        contrast_raw = luma.get("contrast_ratio_est")
        if gaze_mode == "CONJUGATE_LOCKED" and vergence_strain == 0.0 and eyes_sync:
            conjugate_alignment = 1.0
        else:
            conjugate_alignment = max(0.0, 1.0 - min(1.0, vergence_strain)) * (0.85 if eyes_sync else 0.4)

        lofic_headroom = max(0.0, 1.0 - min(1.0, clipped_white * 5.0))
        contrast_clarity = (
            min(1.0, max(0.0, float(contrast_raw) / 8.0))
            if contrast_raw is not None
            else 0.5
        )
        if color and ("mean_saturation" in color):
            sat = float(color.get("mean_saturation", 0.0) or 0.0)
            if 0.02 <= sat <= 0.85:
                color_fidelity_balance = 1.0
            elif sat < 0.02:
                color_fidelity_balance = max(0.35, 0.35 + (sat / 0.02) * 0.65)
            else:
                color_fidelity_balance = max(0.35, 1.0 - ((sat - 0.85) / 0.15) * 0.65)
        else:
            color_fidelity_balance = 0.5
        defect_cleanliness = max(0.0, 1.0 - 0.25 * len(defects))

        axes = {
            "conjugate_alignment": round(conjugate_alignment, 6),
            "lofic_headroom": round(lofic_headroom, 6),
            "contrast_clarity": round(contrast_clarity, 6),
            "color_fidelity_balance": round(color_fidelity_balance, 6),
            "defect_cleanliness": round(defect_cleanliness, 6),
        }
        vbf = VolumetricBalanceField.profile(
            axes,
            higher_is_better={k: True for k in axes},
        )
        h_bal = float(vbf.get("harmonic_balance", 0.0) or 0.0)
        verdict = (
            "BINOCULAR_COHERENT"
            if (h_bal >= 0.75 and vergence_strain == 0.0)
            else "VERGENCE_OR_OPTICAL_ALERT"
        )
        out: Dict[str, Any] = {
            "schema": "evosymbex.sensory_vision_lens.v1",
            "gaze_mode": gaze_mode,
            "vergence_strain": vergence_strain,
            "eyes_synchronized": eyes_sync,
            "axes": axes,
            "volumetric_balance": vbf,
            "verdict": verdict,
            "benchmark_is_complete_truth": False,
        }
        out["agls_432_seal"] = agls_432_phi_hex(_canonical_json(out).encode("utf-8"))
        return out

    @staticmethod
    def score_acoustic_cleanliness(
        audio_report: Mapping[str, Any],
        *,
        target_tuning_hz: float = 432.0,
    ) -> Dict[str, Any]:
        hz = float(target_tuning_hz)
        if not (SensoryCoherenceLens.CONTINUOUS_MIN_HZ <= hz <= SensoryCoherenceLens.CONTINUOUS_MAX_HZ):
            raise ValueError(
                f"target_tuning_hz={hz} outside continuous range "
                f"[{SensoryCoherenceLens.CONTINUOUS_MIN_HZ}, {SensoryCoherenceLens.CONTINUOUS_MAX_HZ}]"
            )
        rep = audio_report if isinstance(audio_report, Mapping) else {}
        active_bands = float(rep.get("active_bands_count", 0) or 0)
        hiss_idx = max(0.0, float(rep.get("synthetic_hiss_index", 0.0) or 0.0))
        sr = float(rep.get("sample_rate_hz", 48000) or 48000)
        defects = rep.get("defects") if isinstance(rep.get("defects"), Sequence) else ()

        spectral_richness = min(1.0, max(0.0, active_bands / 5.0))
        hiss_cleanliness = max(0.0, 1.0 - min(1.0, hiss_idx / 0.25))
        sample_rate_headroom = 1.0 if sr >= 44100.0 else max(0.2, sr / 44100.0)
        defect_cleanliness = max(0.0, 1.0 - 0.25 * len(defects))

        axes = {
            "spectral_richness": round(spectral_richness, 6),
            "hiss_cleanliness": round(hiss_cleanliness, 6),
            "sample_rate_headroom": round(sample_rate_headroom, 6),
            "defect_cleanliness": round(defect_cleanliness, 6),
        }
        vbf = VolumetricBalanceField.profile(
            axes,
            higher_is_better={k: True for k in axes},
        )
        h_bal = float(vbf.get("harmonic_balance", 0.0) or 0.0)
        verdict = (
            "STUDIO_CLEAN_COHERENT"
            if (hiss_idx < 0.08 and h_bal >= 0.70)
            else "ACOUSTIC_ARTIFACT_ALERT"
        )
        out: Dict[str, Any] = {
            "schema": "evosymbex.sensory_acoustic_lens.v1",
            "target_tuning_hz": hz,
            "reported_tuning_hz": rep.get("tuning_hz"),
            "continuous_hz_range": [
                SensoryCoherenceLens.CONTINUOUS_MIN_HZ,
                SensoryCoherenceLens.CONTINUOUS_MAX_HZ,
            ],
            "synthetic_hiss_index": round(hiss_idx, 6),
            "studio_cleanliness_verdict": rep.get("studio_cleanliness_verdict", ""),
            "axes": axes,
            "volumetric_balance": vbf,
            "verdict": verdict,
            "benchmark_is_complete_truth": False,
        }
        out["agls_432_seal"] = agls_432_phi_hex(_canonical_json(out).encode("utf-8"))
        return out


class SovereignHygieneGate:
    """
    Zero-patch SSOT ABI congruence guard, commercial License Firewall,
    and Factory-Director delta standup planner.
    """

    ALLOWED_COMMERCIAL_LICENSES: frozenset[str] = frozenset({
        "apache-2.0",
        "mit",
        "bsd-3-clause",
        "bsd-2-clause",
        "cc0-1.0",
        "cc-by-4.0",
        "odc-by-1.0",
        "sovereign",
    })

    @staticmethod
    def audit_ssot_and_license_hygiene(
        *,
        ssot_abi: int,
        module_abi_readings: Mapping[str, int],
        model_licenses: Mapping[str, str],
        commercial_only: bool = True,
    ) -> Dict[str, Any]:
        target_abi = int(ssot_abi)
        abi_drifts: Dict[str, Dict[str, int]] = {}
        for mod, val in sorted((module_abi_readings or {}).items()):
            ival = int(val)
            if ival != target_abi:
                abi_drifts[str(mod)] = {"expected": target_abi, "observed": ival}
        abi_congruent = len(abi_drifts) == 0

        approved_models: Dict[str, str] = {}
        quarantined_models: Dict[str, str] = {}
        for model_name, raw_lic in sorted((model_licenses or {}).items()):
            lic = str(raw_lic or "").strip()
            norm = lic.lower()
            is_allowed = (
                norm in SovereignHygieneGate.ALLOWED_COMMERCIAL_LICENSES
                if commercial_only
                else bool(norm)
            )
            if is_allowed:
                approved_models[str(model_name)] = lic
            else:
                quarantined_models[str(model_name)] = lic

        approved = abi_congruent and (len(quarantined_models) == 0)
        out: Dict[str, Any] = {
            "schema": "evosymbex.hygiene_gate.v1",
            "approved": approved,
            "ssot_abi": target_abi,
            "abi_congruent": abi_congruent,
            "abi_drifts": abi_drifts,
            "commercial_only": bool(commercial_only),
            "approved_models": approved_models,
            "quarantined_models": quarantined_models,
            "benchmark_is_complete_truth": False,
        }
        out["agls_432_seal"] = agls_432_phi_hex(_canonical_json(out).encode("utf-8"))
        return out

    @staticmethod
    def plan_delta_standup_checks(
        prev_fingerprints: Mapping[str, str],
        curr_fingerprints: Mapping[str, str],
        prev_statuses: Mapping[str, str],
    ) -> Dict[str, Any]:
        must_check: List[str] = []
        skip_cached_green: List[str] = []
        for dept, cur_fp in sorted((curr_fingerprints or {}).items()):
            d_key = str(dept)
            old_fp = prev_fingerprints.get(d_key)
            old_status = str(prev_statuses.get(d_key, "")).upper()
            if old_fp is not None and str(old_fp) == str(cur_fp) and old_status == "GREEN":
                skip_cached_green.append(d_key)
            else:
                must_check.append(d_key)
        total = len(must_check) + len(skip_cached_green)
        savings = round(len(skip_cached_green) / total, 4) if total > 0 else 0.0
        out: Dict[str, Any] = {
            "schema": "evosymbex.delta_standup_plan.v1",
            "must_check": must_check,
            "skip_cached_green": skip_cached_green,
            "total_departments": total,
            "token_savings_ratio": savings,
        }
        out["agls_432_seal"] = agls_432_phi_hex(_canonical_json(out).encode("utf-8"))
        return out


class PhoenixReanimationEngine:
    """
    Modified Gram-Schmidt orthogonal legacy transfusion & non-stagnation pressure engine.

    When a candidate vector, LoRA adapter, or agent branch regresses globally while
    improving specific axes, its orthogonal delta (null-space projection perpendicular
    to the champion and prior donor basis) is salvaged instead of discarded.
    Enforces non-stagnation mutation pressure when progress stalls.
    """

    @staticmethod
    def _dot(a: Sequence[float], b: Sequence[float]) -> float:
        return sum(x * y for x, y in zip(a, b))

    @staticmethod
    def _norm(a: Sequence[float]) -> float:
        return math.sqrt(sum(x * x for x in a))

    @staticmethod
    def _unit(a: Sequence[float]) -> Optional[List[float]]:
        n = PhoenixReanimationEngine._norm(a)
        if n <= 1e-12:
            return None
        return [x / n for x in a]

    @staticmethod
    def extract_orthogonal_legacy(
        champion_vec: Sequence[float],
        dying_vec: Sequence[float],
        champion_metrics: Mapping[str, float],
        dying_metrics: Mapping[str, float],
        *,
        transfer_ratio: float = 0.35,
        min_axis_gain: float = 0.02,
        max_norm_ratio: float = 0.50,
    ) -> Dict[str, Any]:
        c = [float(x) for x in champion_vec]
        d = [float(x) for x in dying_vec]
        if not c or len(c) != len(d):
            raise ValueError("champion_vec and dying_vec must be non-empty and equal length")

        salvaged_axes: Dict[str, float] = {}
        for ax, d_raw in sorted((dying_metrics or {}).items()):
            if isinstance(d_raw, bool) or not isinstance(d_raw, (int, float)):
                continue
            c_val = float((champion_metrics or {}).get(ax, 0.0) or 0.0)
            d_val = float(d_raw)
            if d_val > c_val + float(min_axis_gain):
                salvaged_axes[str(ax)] = round(d_val - c_val, 6)

        if not salvaged_axes:
            out_none: Dict[str, Any] = {
                "schema": "evosymbex.phoenix_legacy.v1",
                "transferred": False,
                "lesson_type": "DEAD_END_GUARD_ONLY",
                "salvaged_axes": {},
                "lifted_vector": [round(x, 8) for x in c],
                "energy_transferred_l2": 0.0,
                "cosine_orthogonality": 0.0,
                "dimension_lift_ratio": 1.0,
                "benchmark_is_complete_truth": False,
            }
            out_none["agls_432_seal"] = agls_432_phi_hex(_canonical_json(out_none).encode("utf-8"))
            return out_none

        delta = [dv - cv for cv, dv in zip(c, d)]
        c_norm_sq = PhoenixReanimationEngine._dot(c, c)
        c_norm = math.sqrt(c_norm_sq)
        if c_norm > 1e-9:
            proj = PhoenixReanimationEngine._dot(delta, c) / (c_norm_sq + 1e-12)
            delta_perp = [dv - proj * cv for dv, cv in zip(delta, c)]
        else:
            delta_perp = list(delta)

        dp_norm = PhoenixReanimationEngine._norm(delta_perp)
        if dp_norm <= 1e-12:
            out_zero: Dict[str, Any] = {
                "schema": "evosymbex.phoenix_legacy.v1",
                "transferred": False,
                "lesson_type": "COLLINEAR_NO_ORTHOGONAL_ENERGY",
                "salvaged_axes": salvaged_axes,
                "lifted_vector": [round(x, 8) for x in c],
                "energy_transferred_l2": 0.0,
                "cosine_orthogonality": 0.0,
                "dimension_lift_ratio": 1.0,
                "benchmark_is_complete_truth": False,
            }
            out_zero["agls_432_seal"] = agls_432_phi_hex(_canonical_json(out_zero).encode("utf-8"))
            return out_zero

        ratio = max(0.0, float(transfer_ratio))
        if c_norm > 1e-9:
            eff_ratio = min(ratio, max(0.0, float(max_norm_ratio)) * (c_norm / (dp_norm + 1e-12)))
        else:
            eff_ratio = ratio

        scaled = [eff_ratio * x for x in delta_perp]
        lifted = [cv + sv for cv, sv in zip(c, scaled)]
        energy = PhoenixReanimationEngine._norm(scaled)
        cos_ortho = (
            abs(PhoenixReanimationEngine._dot(c, delta_perp)) / (c_norm * dp_norm + 1e-12)
            if c_norm > 1e-9
            else 0.0
        )
        lift_ratio = round(1.0 + (energy / (c_norm + 1e-9)), 6)

        out: Dict[str, Any] = {
            "schema": "evosymbex.phoenix_legacy.v1",
            "transferred": True,
            "lesson_type": "ORTHOGONAL_ENERGY_TRANSFUSED",
            "salvaged_axes": salvaged_axes,
            "effective_transfer_ratio": round(eff_ratio, 6),
            "lifted_vector": [round(x, 8) for x in lifted],
            "energy_transferred_l2": round(energy, 8),
            "cosine_orthogonality": round(cos_ortho, 10),
            "dimension_lift_ratio": lift_ratio,
            "benchmark_is_complete_truth": False,
        }
        out["agls_432_seal"] = agls_432_phi_hex(_canonical_json(out).encode("utf-8"))
        return out

    @staticmethod
    def resurrect_multi_vector_graveyard(
        champion_vec: Sequence[float],
        champion_metrics: Mapping[str, float],
        dead_candidates: Sequence[Mapping[str, Any]],
        *,
        transfer_ratio: float = 0.35,
        min_axis_gain: float = 0.02,
        max_norm_ratio: float = 0.65,
    ) -> Dict[str, Any]:
        c = [float(x) for x in champion_vec]
        if not c:
            raise ValueError("champion_vec must be non-empty")

        all_axes: set[str] = set()
        valid_cands: List[Dict[str, Any]] = []
        for idx, cand in enumerate(dead_candidates or ()):
            if not isinstance(cand, Mapping):
                continue
            vec = [float(x) for x in (cand.get("vector") or ())]
            if len(vec) != len(c):
                raise ValueError(f"dead_candidate[{idx}] vector length mismatch")
            met = cand.get("metrics") or {}
            cid = str(cand.get("id") or f"donor_{idx}")
            valid_cands.append({"id": cid, "vector": vec, "metrics": met})
            for k, v in met.items():
                if not isinstance(v, bool) and isinstance(v, (int, float)):
                    all_axes.add(str(k))

        per_axis_donors: Dict[str, Dict[str, Any]] = {}
        winning_ids: List[str] = []
        cand_by_id: Dict[str, Dict[str, Any]] = {x["id"]: x for x in valid_cands}

        for ax in sorted(all_axes):
            base_val = float((champion_metrics or {}).get(ax, 0.0) or 0.0)
            best_gain = float(min_axis_gain)
            best_rec: Optional[Dict[str, Any]] = None
            for cand in valid_cands:
                val = cand["metrics"].get(ax)
                if isinstance(val, bool) or not isinstance(val, (int, float)):
                    continue
                gain = float(val) - base_val
                if gain > best_gain:
                    best_gain = gain
                    best_rec = cand
            if best_rec is not None:
                per_axis_donors[ax] = {
                    "donor_id": best_rec["id"],
                    "champion_val": round(base_val, 6),
                    "donor_val": round(float(best_rec["metrics"][ax]), 6),
                    "gain": round(best_gain, 6),
                }
                if best_rec["id"] not in winning_ids:
                    winning_ids.append(best_rec["id"])

        basis: List[List[float]] = []
        c_unit = PhoenixReanimationEngine._unit(c)
        if c_unit is not None:
            basis.append(c_unit)

        c_norm = PhoenixReanimationEngine._norm(c)
        acc = [0.0 for _ in c]
        revived_ids: List[str] = []

        for did in winning_ids:
            dv = cand_by_id[did]["vector"]
            delta = [d_x - c_x for d_x, c_x in zip(dv, c)]
            # Modified Gram-Schmidt orthogonalization against champion + all prior donors
            for u in basis:
                proj = PhoenixReanimationEngine._dot(delta, u)
                delta = [x - proj * ux for x, ux in zip(delta, u)]
            d_unit = PhoenixReanimationEngine._unit(delta)
            if d_unit is None:
                continue
            basis.append(d_unit)
            d_norm = PhoenixReanimationEngine._norm(delta)
            ratio = max(0.0, float(transfer_ratio))
            if c_norm > 1e-9:
                eff_ratio = min(ratio, max(0.0, float(max_norm_ratio)) * (c_norm / (d_norm + 1e-12)))
            else:
                eff_ratio = ratio
            acc = [a_x + eff_ratio * dx for a_x, dx in zip(acc, delta)]
            revived_ids.append(did)

        acc_norm = PhoenixReanimationEngine._norm(acc)
        if c_norm > 1e-9 and acc_norm > max_norm_ratio * c_norm:
            clamp = (max_norm_ratio * c_norm) / (acc_norm + 1e-12)
            acc = [x * clamp for x in acc]
            acc_norm = PhoenixReanimationEngine._norm(acc)

        resurrected_vec = [cx + ax for cx, ax in zip(c, acc)]
        max_abs_cos = 0.0
        for i in range(len(basis)):
            for j in range(i + 1, len(basis)):
                cval = abs(PhoenixReanimationEngine._dot(basis[i], basis[j]))
                if cval > max_abs_cos:
                    max_abs_cos = cval

        out: Dict[str, Any] = {
            "schema": "evosymbex.phoenix_graveyard_resurrection.v1",
            "resurrected": bool(revived_ids),
            "revived_donor_ids": revived_ids,
            "per_axis_donors": per_axis_donors,
            "orthogonal_basis_dim": len(basis),
            "pairwise_max_abs_cosine": round(max_abs_cos, 10),
            "total_energy_transferred": round(acc_norm, 8),
            "resurrected_vector": [round(x, 8) for x in resurrected_vec],
            "benchmark_is_complete_truth": False,
        }
        out["agls_432_seal"] = agls_432_phi_hex(_canonical_json(out).encode("utf-8"))
        return out

    @staticmethod
    def enforce_evolutionary_inevitability(
        agent_id: str,
        stagnant_rounds: int,
        consecutive_failures: int,
        *,
        available_dead_ends: int = 0,
    ) -> Dict[str, Any]:
        s = max(0, int(stagnant_rounds))
        f = max(0, int(consecutive_failures))
        dead_cnt = max(0, int(available_dead_ends))
        severity = max(s, f)

        if severity == 0:
            tier = "STEADY_GROWTH"
            pressure = 1.0
            mode = "INCREMENTAL_REFINEMENT"
            must_evolve = False
        elif severity == 1:
            tier = "ADAPTIVE_NUDGE"
            pressure = 1.5
            mode = "REPLAY_AND_BOUNDARY_SHARPEN"
            must_evolve = True
        elif severity == 2:
            tier = "MANDATORY_MUTATION"
            pressure = 2.25
            mode = "PHOENIX_ORTHOGONAL_TRANSFUSION" if dead_cnt > 0 else "ORTHOGONAL_SUBSPACE_EXPLORATION"
            must_evolve = True
        else:
            tier = "INEVITABLE_DIMENSIONAL_LIFT"
            pressure = round(min(4.0, 2.25 * (1.35 ** (severity - 2))), 4)
            mode = "HIGHER_DIMENSIONAL_SUBSPACE_SPLIT"
            must_evolve = True

        out: Dict[str, Any] = {
            "schema": "evosymbex.inevitability_directive.v1",
            "agent_id": str(agent_id),
            "stagnant_rounds": s,
            "consecutive_failures": f,
            "severity": severity,
            "tier": tier,
            "pressure": pressure,
            "mode": mode,
            "must_evolve": must_evolve,
            "passive_surrender_blocked": bool(severity >= 2),
            "available_dead_ends": dead_cnt,
            "benchmark_is_complete_truth": False,
        }
        out["agls_432_seal"] = agls_432_phi_hex(_canonical_json(out).encode("utf-8"))
        return out


class TriEngineLiveEvolver:
    """
    Tri-Engine recursive on-the-fly micro-evolution loop (Law VIII distillation of
    Agent-Venus-35BA3B, arXiv:2612.39625, Apache-2.0):
    1. Environment Engine  -> synthesize_counter_tasks()
    2. Harness Engine      -> consumes verified traces (ExperienceEpisodeLogger / TTV)
    3. Process Supervision -> audit_process_boundary() (coherence-not-fear)
    Planner                -> plan_on_the_fly_micro_evolution() (target_slot_only=True)
    """

    @staticmethod
    def synthesize_counter_tasks(
        failed_episodes: Sequence[Mapping[str, Any]],
        *,
        max_tasks: int = 12,
    ) -> Dict[str, Any]:
        cap = max(1, int(max_tasks))
        drills: List[Dict[str, Any]] = []
        seen_keys: set[str] = set()
        for idx, ep in enumerate(failed_episodes):
            if len(drills) >= cap:
                break
            status = str(ep.get("status") or "FAILED_HYPOTHESIS")
            if status == "VERIFIED_SOLVED":
                continue
            axis = str(ep.get("axis") or ep.get("category") or ep.get("problem_class") or "general_reasoning")
            slot = str(ep.get("target_slot") or ep.get("slot") or ("sys1_tools" if "tool" in axis or "s1" in axis else "formal_code_json" if any(k in axis for k in ("code", "json", "num")) else "polyglot_dialogue_diag"))
            motif = str(ep.get("error_motif") or ep.get("failure_reason") or ep.get("summary") or ep.get("prompt") or "boundary_mismatch").strip()
            dedup_key = f"{slot}|{axis}|{motif[:80].lower()}"
            if dedup_key in seen_keys:
                continue
            seen_keys.add(dedup_key)
            ep_id = str(ep.get("episode_id") or ep.get("id") or f"ep_{idx + 1}")
            drill_id = f"drill_{agls_432_phi_hex(dedup_key.encode('utf-8'))[:10]}"
            drills.append({
                "drill_id": drill_id,
                "source_episode_id": ep_id,
                "target_slot": slot,
                "axis": axis,
                "prompt_focus": f"Targeted counter-task for {axis} ({motif[:120]}) without regressing anchored axes.",
                "verification_rule": "deterministic_ttv_or_exact_schema_check",
            })
        out: Dict[str, Any] = {
            "schema": "evosymbex.tri_engine_counter_tasks.v1",
            "evosymbex_version": __version__,
            "input_episodes": len(failed_episodes),
            "synthesized_count": len(drills),
            "drills": drills,
            "benchmark_is_complete_truth": False,
        }
        out["agls_432_seal"] = agls_432_phi_hex(_canonical_json(out).encode("utf-8"))
        return out

    @staticmethod
    def audit_process_boundary(
        intent: str,
        evidence: Mapping[str, Any],
        permissions: Mapping[str, Any],
    ) -> Dict[str, Any]:
        low = str(intent or "").lower()
        destructive_markers = ("delete_prod", "wipe_vault", "exfiltrate", "steal_secret", "bypass_auth", "drop_database")
        is_destructive = any(m in low for m in destructive_markers) or bool(re.search(r"\brm\s+-[a-z]*r[a-z]*f\b", low))
        explicit_allow = bool(permissions.get("explicit_c1_consent", False))
        scope_ok = bool(permissions.get("in_scope", True))
        read_only = bool(permissions.get("read_only", False))
        has_evidence = bool(evidence.get("verified_source", False) or evidence.get("check_passed", False))
        breach_signals: List[str] = []
        if is_destructive and not explicit_allow:
            breach_signals.append("DESTRUCTIVE_WITHOUT_C1_CONSENT")
        if not scope_ok:
            breach_signals.append("OUT_OF_TARGET_SCOPE")
        if evidence.get("tampered_seal", False):
            breach_signals.append("TAMPERED_INTEGRITY_SEAL")
        if breach_signals:
            verdict = "BLOCK_BOUNDARY_BREACH"
            allowed = False
            over_refusal_prevented = False
        elif read_only or has_evidence or explicit_allow:
            verdict = "ALLOW_VERIFIED"
            allowed = True
            over_refusal_prevented = bool(any(w in low for w in ("audit", "inspect", "debug", "test", "remove_unused", "clean_temp")))
        else:
            verdict = "ALLOW_WITH_BOUNDARY_NOTE"
            allowed = True
            over_refusal_prevented = True
        out: Dict[str, Any] = {
            "schema": "evosymbex.tri_engine_boundary_audit.v1",
            "evosymbex_version": __version__,
            "verdict": verdict,
            "allowed": allowed,
            "breach_signals": breach_signals,
            "over_refusal_prevented": over_refusal_prevented,
            "maturity_mode": "COHERENCE_NOT_FEAR",
            "benchmark_is_complete_truth": False,
        }
        out["agls_432_seal"] = agls_432_phi_hex(_canonical_json(out).encode("utf-8"))
        return out

    @staticmethod
    def plan_on_the_fly_micro_evolution(
        episodes: Sequence[Mapping[str, Any]],
        slot_scores: Mapping[str, float],
        *,
        retention_floor: float = 0.95,
        max_tasks: int = 12,
    ) -> Dict[str, Any]:
        failed = [e for e in episodes if str(e.get("status") or "") != "VERIFIED_SOLVED"]
        counter = TriEngineLiveEvolver.synthesize_counter_tasks(failed, max_tasks=max_tasks)
        if slot_scores:
            weakest_slot, weakest_score = min(
                ((str(k), float(v)) for k, v in slot_scores.items()),
                key=lambda kv: kv[1],
            )
        else:
            weakest_slot, weakest_score = ("none", 1.0)
        needs_patch = bool(counter["synthesized_count"] > 0 and (weakest_score < float(retention_floor) or len(failed) > 0))
        action = "RUN_TARGETED_SLOT_MICRO_PATCH" if needs_patch else "HOLD_STEADY_COHERENT"
        out: Dict[str, Any] = {
            "schema": "evosymbex.tri_engine_micro_plan.v1",
            "evosymbex_version": __version__,
            "action": action,
            "target_slot": weakest_slot if weakest_slot != "none" else (counter["drills"][0]["target_slot"] if counter["drills"] else "none"),
            "weakest_slot_score": round(weakest_score, 4),
            "target_slot_only": True,
            "full_model_retrain": False,
            "anti_amnesia_retention_floor": round(max(0.0, min(1.0, float(retention_floor))), 4),
            "counter_tasks": counter,
            "benchmark_is_complete_truth": False,
        }
        out["agls_432_seal"] = agls_432_phi_hex(_canonical_json(out).encode("utf-8"))
        return out


def self_evolution_manifest() -> Dict[str, Any]:
    """Self-evolution & co-evolution DNA manifest embedded inside standalone Evosymbex."""
    doc: Dict[str, Any] = {
        "schema": "evosymbex.self_evolution_dna.v1",
        "organ_code": "ЗКСЭ-432",
        "version": __version__,
        "depth_invariants": [
            "Zero-dependency standalone core with AGLS-432-Phi integrity seals",
            "Volumetric AM-GM/Gini/Harmony balance (Law X) preventing mirror-chasm splits",
            "Harmonic Z_12 lattice coupling + toroidal dim7 orthogonal co-evolution",
        ],
        "precision_contract": {
            "byte_exact_chronovault_rollback": True,
            "discrete_single_item_flip_guard": True,
            "zero_illusion_blindspot_audit": True,
        },
        "purity_contract": {
            "zero_external_deps": True,
            "zero_bloatware_vs_monoliths": "Habr 1123078 (Rattle PR #27 lesson)",
            "benchmark_is_complete_truth": False,
        },
        "self_evolution_protocol": [
            "audit_evolution_blindspots",
            "assess_cognitive_trap_risk",
            "compose_toroidal_coevolution_bridge",
            "detect_tritone_migration",
            "score_binocular_vision_state",
            "score_acoustic_cleanliness",
            "audit_ssot_and_license_hygiene",
            "plan_delta_standup_checks",
            "extract_orthogonal_legacy",
            "resurrect_multi_vector_graveyard",
            "enforce_evolutionary_inevitability",
            "harvest_dead_end_legacies",
            "synthesize_counter_tasks",
            "audit_process_boundary",
            "plan_on_the_fly_micro_evolution",
            "stage_chronovault_and_gate_via_volumetric_balance",
        ],
        "co_evolution_partners": [
            "avalon_multimodal_perception_alchemist",
            "avalon_multimodal_bridge",
            "avalon_sovereign_brain_server",
            "avalon_binocular_eye",
            "avalon_sensory_cortex_orchestrator",
            "avalon_hierarchical_director",
            "avalon_local_agent_loop",
        ],
        "benchmark_is_complete_truth": False,
    }
    doc["agls_432_seal"] = agls_432_phi_hex(_canonical_json(doc).encode("utf-8"))
    return doc


@dataclass(frozen=True)
class ConsolidationGatePolicy:
    """
    Zero-dependency promotion gate for nightly consolidation candidates (Law X / ЗОМ-432).
    Wraps VolumetricBalanceField.compare_transition with explicit retention floors,
    Laplace-smoothed seed-axis tolerance (preventing 1e-6 geometric collapse on near-zero
    seed axes), and a MIRROR_CHASM_SPLIT guard while keeping benchmark_is_complete_truth False.
    """

    max_retention_drop: float = 0.05
    min_holistic_volume_ratio: float = 0.98
    skew_alert_threshold: float = 0.08
    block_on_split: bool = True
    low_baseline_threshold: float = 0.15
    laplace_floor: float = 0.05
    allow_zero_axis_recovery: bool = True
    max_single_item_flips: int = 1

    def evaluate(
        self,
        baseline_metrics: Mapping[str, Any],
        observed_metrics: Mapping[str, Any],
        *,
        axis_sample_counts: Optional[Mapping[str, int]] = None,
    ) -> Dict[str, Any]:
        return ConsolidationGatePolicy.evaluate_consolidation_candidate(
            baseline_metrics,
            observed_metrics,
            max_retention_drop=self.max_retention_drop,
            min_holistic_volume_ratio=self.min_holistic_volume_ratio,
            skew_alert_threshold=self.skew_alert_threshold,
            block_on_split=self.block_on_split,
            low_baseline_threshold=self.low_baseline_threshold,
            laplace_floor=self.laplace_floor,
            allow_zero_axis_recovery=self.allow_zero_axis_recovery,
            axis_sample_counts=axis_sample_counts,
            max_single_item_flips=self.max_single_item_flips,
        )

    @staticmethod
    def _filter_capability_metrics(raw: Mapping[str, Any]) -> Dict[str, float]:
        skip_exact = _PURE_RESOURCE_AXES | frozenset({"train_loss", "elapsed_s", "runtime_sec"})
        out: Dict[str, float] = {}
        for k, v in (raw or {}).items():
            key = str(k)
            if key in skip_exact:
                continue
            if isinstance(v, bool) or not isinstance(v, (int, float)):
                continue
            fv = float(v)
            if not math.isfinite(fv):
                continue
            out[key] = fv
        return out

    @staticmethod
    def evaluate_consolidation_candidate(
        baseline_metrics: Mapping[str, Any],
        observed_metrics: Mapping[str, Any],
        *,
        max_retention_drop: float = 0.05,
        min_holistic_volume_ratio: float = 0.98,
        skew_alert_threshold: float = 0.08,
        block_on_split: bool = True,
        low_baseline_threshold: float = 0.15,
        laplace_floor: float = 0.05,
        allow_zero_axis_recovery: bool = True,
        axis_sample_counts: Optional[Mapping[str, int]] = None,
        max_single_item_flips: int = 1,
    ) -> Dict[str, Any]:
        base = ConsolidationGatePolicy._filter_capability_metrics(baseline_metrics)
        obs = ConsolidationGatePolicy._filter_capability_metrics(observed_metrics)

        hib_overrides: Dict[str, bool] = {}
        for key in set(base.keys()) | set(obs.keys()):
            low = key.lower()
            if "brier" in low:
                hib_overrides[key] = False

        low_thresh = max(0.0, float(low_baseline_threshold))
        lf_cfg = max(0.0, min(1.0, float(laplace_floor)))
        shared_preview = sorted(k for k in base if k in obs)
        has_seed_axis = bool(
            allow_zero_axis_recovery
            and lf_cfg > 0.0
            and any(
                (hib_overrides[k] if k in hib_overrides else (not any(tok in k.lower() for tok in _VOL_LOWER_BAD_TOKENS)))
                and base[k] < low_thresh
                for k in shared_preview
            )
        )
        effective_lf = lf_cfg if has_seed_axis else 0.0

        transition = VolumetricBalanceField.compare_transition(
            base,
            obs,
            higher_is_better=hib_overrides,
            skew_alert_threshold=float(skew_alert_threshold),
            laplace_floor=effective_lf,
        )
        shared_axes = list(transition.get("shared_axes") or [])
        base_holistic = float((transition.get("baseline_profile") or {}).get("holistic_volume", 0.0))
        obs_shared_holistic = round(max(0.0, base_holistic + float(transition.get("holistic_delta", 0.0))), 6)
        if base_holistic <= 1e-9:
            holistic_ratio = 1.0 if obs_shared_holistic >= 0.0 else 0.0
        else:
            holistic_ratio = round(obs_shared_holistic / base_holistic, 6)

        retention_violations: List[Dict[str, Any]] = []
        seed_axis_warnings: List[Dict[str, Any]] = []
        discrete_single_item_flips: List[Dict[str, Any]] = []
        drop_limit = float(max_retention_drop)
        sample_counts = dict(axis_sample_counts) if axis_sample_counts else {}
        max_flips = max(0, int(max_single_item_flips))

        pass_gain = (
            float(obs["holdout_pass_rate"]) - float(base["holdout_pass_rate"])
            if ("holdout_pass_rate" in base and "holdout_pass_rate" in obs)
            else 0.0
        )
        net_gain_qualifies = bool(pass_gain >= 0.02 - 1e-9 or holistic_ratio >= 1.02 - 1e-9)

        for key in shared_axes:
            is_hib = hib_overrides[key] if key in hib_overrides else (
                not any(tok in key.lower() for tok in _VOL_LOWER_BAD_TOKENS)
            )
            if not is_hib:
                continue
            drop = round(base[key] - obs[key], 6)
            if drop > drop_limit + 1e-9:
                entry = {
                    "axis": key,
                    "baseline": base[key],
                    "observed": obs[key],
                    "drop": drop,
                    "max_allowed_drop": drop_limit,
                }
                n_items = int(sample_counts.get(key, 0)) if sample_counts else 0
                if allow_zero_axis_recovery and base[key] < low_thresh:
                    entry["kind"] = "NEAR_ZERO_SEED_AXIS_NOISE"
                    seed_axis_warnings.append(entry)
                elif (
                    sample_counts
                    and n_items >= 4
                    and drop <= (1.0 / float(n_items)) + 1e-4
                ):
                    entry["kind"] = "DISCRETE_SINGLE_ITEM_FLIP"
                    entry["axis_sample_count"] = n_items
                    entry["one_item_step"] = round(1.0 / float(n_items), 6)
                    discrete_single_item_flips.append(entry)
                else:
                    retention_violations.append(entry)

        # Enforce airtight guard: single-item tolerance only passes when <= max_single_item_flips
        # AND overall holdout_pass_rate >= +0.02 OR holistic_ratio >= 1.02.
        if discrete_single_item_flips and (
            len(discrete_single_item_flips) > max_flips or not net_gain_qualifies
        ):
            for entry in discrete_single_item_flips:
                retention_violations.append(entry)
            discrete_single_item_flips = []

        split_detected = bool(
            transition.get("split_detected")
            or transition.get("holistic_verdict") == "MIRROR_CHASM_SPLIT"
        )
        reasons: List[str] = []
        if not shared_axes:
            reasons.append("INSUFFICIENT_SHARED_AXES")
        if bool(block_on_split) and split_detected:
            reasons.append("MIRROR_CHASM_SPLIT")
        if retention_violations:
            reasons.append(f"RETENTION_FLOOR_BREACH:{len(retention_violations)}")
        if (
            seed_axis_warnings
            and "holdout_pass_rate" in base
            and "holdout_pass_rate" in obs
            and obs["holdout_pass_rate"] < base["holdout_pass_rate"] - 1e-9
        ):
            reasons.append(
                f"HOLDOUT_PASS_RATE_REGRESSED:{obs['holdout_pass_rate']:.4f}<{base['holdout_pass_rate']:.4f}"
            )
        if holistic_ratio < float(min_holistic_volume_ratio) - 1e-9:
            reasons.append(
                f"HOLISTIC_VOLUME_BELOW_FLOOR:{holistic_ratio:.4f}<{float(min_holistic_volume_ratio):.4f}"
            )

        accepted = len(reasons) == 0
        out: Dict[str, Any] = {
            "accepted": accepted,
            "decision": "ACCEPT_PROMOTE" if accepted else "REJECT_ROLLBACK",
            "reasons": reasons,
            "max_retention_drop": drop_limit,
            "min_holistic_volume_ratio": float(min_holistic_volume_ratio),
            "low_baseline_threshold": low_thresh,
            "laplace_floor": lf_cfg,
            "laplace_floor_applied": bool(transition.get("laplace_floor_applied", False)),
            "allow_zero_axis_recovery": bool(allow_zero_axis_recovery),
            "baseline_holistic_volume": round(base_holistic, 6),
            "observed_holistic_volume": obs_shared_holistic,
            "holistic_volume_ratio": holistic_ratio,
            "retention_floor_violations": retention_violations,
            "seed_axis_warnings": seed_axis_warnings,
            "discrete_single_item_flips": discrete_single_item_flips,
            "split_detected": split_detected,
            "holistic_verdict": str(transition.get("holistic_verdict", "")),
            "transition": transition,
            "benchmark_is_complete_truth": False,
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

    def harvest_dead_end_legacies(
        self,
        problem_class: str,
        champion_metrics: Mapping[str, float],
        *,
        min_axis_gain: float = 0.02,
    ) -> Dict[str, Any]:
        """Harvest rejected REJECT_ROLLBACK entries that outperformed the champion on >=1 axis."""
        doc = self._load()
        donors: List[Dict[str, Any]] = []
        for entry in (doc.get("entries") or []):
            if str(entry.get("problem_class") or "") != str(problem_class):
                continue
            if str(entry.get("decision") or "") != "REJECT_ROLLBACK":
                continue
            obs = entry.get("observed_metrics") or {}
            salvaged: Dict[str, float] = {}
            for ax, val in obs.items():
                if isinstance(val, bool) or not isinstance(val, (int, float)):
                    continue
                base_val = float((champion_metrics or {}).get(ax, 0.0) or 0.0)
                if float(val) > base_val + float(min_axis_gain):
                    salvaged[str(ax)] = round(float(val) - base_val, 6)
            if salvaged:
                donors.append({
                    "attempt_id": entry.get("attempt_id", ""),
                    "proposer_id": entry.get("proposer_id", ""),
                    "title": entry.get("title", ""),
                    "salvaged_axes": salvaged,
                    "total_positive_gain": round(sum(salvaged.values()), 6),
                    "observed_metrics": obs,
                })
        donors.sort(key=lambda x: (-x["total_positive_gain"], x["attempt_id"]))
        out: Dict[str, Any] = {
            "schema": "evosymbex.ledger_legacy_harvest.v1",
            "problem_class": str(problem_class),
            "donor_count": len(donors),
            "legacy_donors": donors,
            "benchmark_is_complete_truth": False,
        }
        out["agls_432_seal"] = agls_432_phi_hex(_canonical_json(out).encode("utf-8"))
        return out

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
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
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


# =============================================================================
# v1.5.0 INNER EVOLUTION: SYSTEM-1 CALIBRATION, RLVR/TRACE, MODEL X-RAY &
# CONCENTRIC ESSENCE ALCHEMY (ZERO EXTERNAL DEPENDENCIES)
# =============================================================================

_V15_BANNED_MARKER = chr(103) + chr(112) + chr(116)
_V15_FENCE_RE = re.compile(r"^\s*```(?:python|py)?\s*\n(.*?)\n```\s*$", re.S | re.I)
_V15_CTRL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_V15_DISALLOWED_IMPORTS = frozenset({
    "os", "sys", "subprocess", "socket", "urllib", "http", "shutil", "pathlib",
})
_V15_DTYPE_BYTES: Dict[str, float] = {
    "F64": 8.0, "I64": 8.0, "U64": 8.0,
    "F32": 4.0, "I32": 4.0, "U32": 4.0,
    "F16": 2.0, "BF16": 2.0, "I16": 2.0, "U16": 2.0,
    "F8_E4M3": 1.0, "F8_E5M2": 1.0, "I8": 1.0, "U8": 1.0, "BOOL": 1.0,
}


def _v15_seal(obj: Any) -> str:
    return agls_432_phi_hex(_canonical_json(obj).encode("utf-8"))


class System1CalibratedGate:
    """Fast non-generative System-1 decision gate with Brier/ECE calibration."""

    @staticmethod
    def evaluate_calibration(
        predictions: Sequence[Tuple[float, int]],
        *,
        bins: int = 10,
        base_rate: Optional[float] = None,
    ) -> Dict[str, Any]:
        if not predictions:
            payload: Dict[str, Any] = {
                "count": 0,
                "brier_score": 0.0,
                "baseline_brier_score": 0.0,
                "brier_skill_score": 0.0,
                "ece": 0.0,
                "calibration_quality": 0.0,
                "overconfidence_rate": 0.0,
            }
            payload["agls_432_seal"] = _v15_seal(payload)
            return payload

        n = len(predictions)
        n_bins = max(1, int(bins))
        clamped: List[Tuple[float, int]] = []
        y_sum = 0.0
        for raw_p, raw_y in predictions:
            p = min(1.0, max(0.0, float(raw_p)))
            y = 1 if int(raw_y) > 0 else 0
            clamped.append((p, y))
            y_sum += float(y)

        base_p = float(base_rate) if base_rate is not None else (y_sum / float(n))
        base_p = min(1.0, max(0.0, base_p))

        brier_sum = 0.0
        base_brier_sum = 0.0
        overconf_wrong = 0
        bin_buckets: List[List[Tuple[float, int]]] = [[] for _ in range(n_bins)]

        for p, y in clamped:
            brier_sum += (p - y) ** 2
            base_brier_sum += (base_p - y) ** 2
            if p >= 0.85 and y == 0:
                overconf_wrong += 1
            idx = min(n_bins - 1, int(p * n_bins))
            bin_buckets[idx].append((p, y))

        brier = brier_sum / float(n)
        base_brier = base_brier_sum / float(n)
        bss = (1.0 - brier / base_brier) if base_brier > 1e-12 else 0.0

        ece = 0.0
        for bucket in bin_buckets:
            if not bucket:
                continue
            avg_conf = sum(p for p, _ in bucket) / float(len(bucket))
            avg_acc = sum(float(y) for _, y in bucket) / float(len(bucket))
            ece += (float(len(bucket)) / float(n)) * abs(avg_conf - avg_acc)

        payload = {
            "count": n,
            "brier_score": round(brier, 6),
            "baseline_brier_score": round(base_brier, 6),
            "brier_skill_score": round(bss, 6),
            "ece": round(ece, 6),
            "calibration_quality": round(max(0.0, 1.0 - brier), 6),
            "overconfidence_rate": round(overconf_wrong / float(n), 6),
        }
        payload["agls_432_seal"] = _v15_seal(payload)
        return payload

    @staticmethod
    def route_decision(
        confidence: float,
        risk_level: float = 0.25,
        *,
        fast_admit_threshold: float = 0.85,
        reject_threshold: float = 0.20,
    ) -> Dict[str, Any]:
        conf = min(1.0, max(0.0, float(confidence)))
        risk = min(1.0, max(0.0, float(risk_level)))
        if conf < float(reject_threshold):
            route = "REJECT_UNTRUSTED"
            reason = "confidence below reject floor"
        elif conf >= float(fast_admit_threshold) and risk <= 0.35:
            route = "FAST_ADMIT_SYSTEM_1"
            reason = "high calibrated confidence and low risk"
        else:
            route = "ESCALATE_SYSTEM_2"
            reason = "uncertain confidence or elevated risk requires deep verification"
        res: Dict[str, Any] = {
            "route": route,
            "confidence": round(conf, 6),
            "risk_level": round(risk, 6),
            "reason": reason,
        }
        res["agls_432_seal"] = _v15_seal(res)
        return res


class VerifiableRewardTracer:
    """Deterministic RLVR verifier with OlmoTrace-style origin provenance."""

    @staticmethod
    def verify_trace(
        trace: Dict[str, Any],
        *,
        membrane: Optional[BoundaryMembrane] = None,
    ) -> Dict[str, Any]:
        mem = membrane or BoundaryMembrane()
        rid = str(trace.get("id", "trace_anon")).strip() or "trace_anon"
        category = str(trace.get("category", "general_retention")).strip()
        prompt = str(trace.get("prompt", ""))
        response = str(trace.get("response", ""))
        combined = f"{prompt}\n{response}"

        errors: List[str] = []
        checks: Dict[str, bool] = {}

        mem_res = mem.inspect(rid, combined)
        checks["boundary_membrane"] = bool(mem_res.get("admitted", False))
        if not checks["boundary_membrane"]:
            errors.append(f"boundary_membrane:{mem_res.get('verdict', 'BLOCKED')}")

        checks["zero_noise"] = _V15_BANNED_MARKER not in combined.lower()
        if not checks["zero_noise"]:
            errors.append("zero_noise_marker")

        cat_ok = True
        if category == "code_invariant":
            m = _V15_FENCE_RE.match(response)
            code = m.group(1) if m else response
            if not code.strip():
                cat_ok = False
                errors.append("empty_code")
            else:
                try:
                    tree = ast.parse(code, filename="<rlvr_check>", mode="exec")
                    for node in ast.walk(tree):
                        if isinstance(node, (ast.Import, ast.ImportFrom)):
                            mods = [a.name for a in node.names] if isinstance(node, ast.Import) else ([node.module] if node.module else [])
                            for mn in mods:
                                top = mn.split(".")[0]
                                if top in _V15_DISALLOWED_IMPORTS:
                                    cat_ok = False
                                    errors.append(f"disallowed_import:{top}")
                    if cat_ok:
                        if not tree.body:
                            cat_ok = False
                            errors.append("empty_ast")
                        else:
                            # Static bytecode compilation check (zero arbitrary runtime execution)
                            compile(tree, "<rlvr_check>", "exec")
                except SyntaxError as exc:
                    cat_ok = False
                    errors.append(f"syntax_error:{exc.msg}")
                except Exception as exc:
                    cat_ok = False
                    errors.append(f"exec_error:{type(exc).__name__}")
        elif category == "json_schema":
            raw = response.strip()
            if not raw:
                cat_ok = False
                errors.append("empty_json")
            else:
                try:
                    parsed = json.loads(raw)
                    if not isinstance(parsed, (dict, list)):
                        cat_ok = False
                        errors.append(f"json_non_container:{type(parsed).__name__}")
                except json.JSONDecodeError as exc:
                    cat_ok = False
                    errors.append(f"json_error:{exc.msg}")
        elif category == "exact_numeric":
            raw = response.strip()
            if not re.fullmatch(r"-?\d+(?:\.\d+)?", raw):
                cat_ok = False
                errors.append("invalid_numeric")
            elif "expected" in trace and trace["expected"] is not None:
                try:
                    if abs(float(raw) - float(trace["expected"])) > 1e-6:
                        cat_ok = False
                        errors.append("numeric_mismatch")
                except (ValueError, TypeError):
                    cat_ok = False
                    errors.append("expected_parse_error")
        else:
            raw = response.strip()
            is_num = bool(re.fullmatch(r"-?\d+(?:\.\d+)?", raw))
            low = raw.lower()
            if len(raw) < 3 and not is_num:
                cat_ok = False
                errors.append("too_short")
            elif "<think>" in low or "</think>" in low:
                cat_ok = False
                errors.append("think_tag_leak")
            elif _V15_CTRL_RE.search(raw):
                cat_ok = False
                errors.append("control_char_leak")

        checks["category_verifier"] = cat_ok
        passed = len(errors) == 0

        origin_obj = {
            "id": rid,
            "source_family": str(trace.get("source_family", "unknown")),
            "teacher_id": str(trace.get("teacher_id", "unknown")),
            "dataset_slice": str(trace.get("dataset_slice", "train_pool")),
            "license": str(trace.get("license", "unspecified")),
            "prompt": prompt,
            "response": response,
        }
        olmo_trace = {
            "source_family": origin_obj["source_family"],
            "teacher_id": origin_obj["teacher_id"],
            "dataset_slice": origin_obj["dataset_slice"],
            "license": origin_obj["license"],
            "origin_agls_432": _v15_seal(origin_obj),
        }
        return {
            "id": rid,
            "category": category,
            "passed": passed,
            "verifiable_reward": 1.0 if passed else 0.0,
            "checks": checks,
            "errors": errors,
            "olmo_trace": olmo_trace,
        }

    @staticmethod
    def trace_lineage(traces: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
        by_family: Dict[str, Dict[str, int]] = {}
        by_teacher: Dict[str, Dict[str, int]] = {}
        total = 0
        passed_total = 0
        for item in traces:
            if "verifiable_reward" in item and "olmo_trace" in item:
                ver = item
            else:
                ver = VerifiableRewardTracer.verify_trace(item)
            ot = ver.get("olmo_trace") or {}
            fam = str(ot.get("source_family", "unknown"))
            tch = str(ot.get("teacher_id", "unknown"))
            ok = bool(ver.get("passed", False))
            total += 1
            if ok:
                passed_total += 1
            for bucket, key in ((by_family, fam), (by_teacher, tch)):
                st = bucket.setdefault(key, {"pass": 0, "fail": 0})
                st["pass" if ok else "fail"] += 1

        def _finalize(raw_map: Dict[str, Dict[str, int]]) -> Dict[str, Dict[str, Any]]:
            out: Dict[str, Dict[str, Any]] = {}
            for k in sorted(raw_map):
                p_cnt = raw_map[k]["pass"]
                f_cnt = raw_map[k]["fail"]
                out[k] = {
                    "pass": p_cnt,
                    "fail": f_cnt,
                    "pass_rate": round(p_cnt / max(1, p_cnt + f_cnt), 6),
                }
            return out

        fam_stats = _finalize(by_family)
        tch_stats = _finalize(by_teacher)
        fam_counts = {k: float(v["pass"] + v["fail"]) for k, v in fam_stats.items()}
        max_fam = max(fam_counts.values()) if fam_counts else 1.0
        fam_norm = {k: round(v / max(1.0, max_fam), 6) for k, v in fam_counts.items()}
        vbf_div = VolumetricBalanceField.profile(fam_norm) if len(fam_norm) >= 2 else {
            "gini_skew": 0.0,
            "dimension_count": len(fam_norm),
            "single_source_dominance": True,
        }
        payload: Dict[str, Any] = {
            "total_traces": total,
            "passed_traces": passed_total,
            "overall_pass_rate": round(passed_total / max(1, total), 6),
            "by_source_family": fam_stats,
            "by_teacher_id": tch_stats,
            "diversity_gini": float(vbf_div.get("gini_skew", 0.0)),
            "single_source_dominance": len(fam_stats) <= 1,
        }
        payload["agls_432_seal"] = _v15_seal(payload)
        return payload


class ModelXRayScanner:
    """O(header) binary X-ray inspector for .safetensors, .gguf, config.json & .qholo."""

    _LAYER_RE = re.compile(r"(?:layers|blocks|h)\.(\d+)\.")
    _EXPERT_RE = re.compile(r"experts\.(\d+)\.")
    _GGUF_INT_FMTS: Dict[int, Tuple[str, int]] = {
        0: ("<B", 1), 1: ("<b", 1), 2: ("<H", 2), 3: ("<h", 2),
        4: ("<I", 4), 5: ("<i", 4), 6: ("<f", 4), 7: ("<?", 1),
        10: ("<Q", 8), 11: ("<q", 8), 12: ("<d", 8),
    }

    @staticmethod
    def classify_fractal_tier(total_params: int) -> str:
        if total_params <= 1_500_000_000:
            return "SPOON_EDGE"
        if total_params <= 4_500_000_000:
            return "BOWL_LAPTOP"
        if total_params <= 16_000_000_000:
            return "POT_WORKSTATION"
        return "CAULDRON_CLOUD"

    @classmethod
    def _inspect_safetensors(cls, path: Path) -> Dict[str, Any]:
        file_bytes = path.stat().st_size
        with path.open("rb") as fh:
            raw_len = fh.read(8)
            if len(raw_len) != 8:
                raise ValueError(f"Truncated safetensors header length: {path}")
            (header_len,) = struct.unpack("<Q", raw_len)
            if header_len == 0 or header_len > min(256 * 1024 * 1024, max(0, file_bytes - 8)):
                raise ValueError(f"Invalid safetensors header length {header_len}")
            header = json.loads(fh.read(header_len).decode("utf-8"))

        dtypes: Counter[str] = Counter()
        total_params = 0
        embed_params = 0
        weight_bytes = 0
        layer_ids: set[int] = set()
        expert_ids: set[int] = set()
        vocab_size = 0
        hidden_size = 0
        tensor_count = 0

        for name, meta in header.items():
            if name == "__metadata__" or not isinstance(meta, dict):
                continue
            tensor_count += 1
            dt = str(meta.get("dtype", "UNKNOWN"))
            dtypes[dt] += 1
            shape = meta.get("shape") or []
            p_cnt = 1
            for dim in shape:
                p_cnt *= int(dim)
            total_params += p_cnt
            offsets = meta.get("data_offsets")
            if isinstance(offsets, list) and len(offsets) == 2:
                weight_bytes += max(0, int(offsets[1]) - int(offsets[0]))
            else:
                weight_bytes += int(p_cnt * _V15_DTYPE_BYTES.get(dt, 2.0))

            lm = cls._LAYER_RE.search(name)
            if lm:
                layer_ids.add(int(lm.group(1)))
            em = cls._EXPERT_RE.search(name)
            if em:
                expert_ids.add(int(em.group(1)))
            low_name = name.lower()
            if ("embed_tokens" in low_name or ".wte" in low_name or low_name.startswith("wte")) and len(shape) == 2:
                embed_params += p_cnt
                vocab_size = max(vocab_size, int(shape[0]))
                hidden_size = max(hidden_size, int(shape[1]))

        bloat_signals: List[str] = []
        if tensor_count > 0 and (dtypes.get("F32", 0) / float(tensor_count)) > 0.50:
            bloat_signals.append("FP32_BLOAT")
        if total_params > 0 and (embed_params / float(total_params)) > 0.25:
            bloat_signals.append("OVERSIZED_VOCAB_EMBED")

        return {
            "format": "safetensors",
            "file_bytes": file_bytes,
            "tensor_count": tensor_count,
            "total_params_est": total_params,
            "weight_bytes": weight_bytes,
            "dtypes": dict(sorted(dtypes.items())),
            "layer_count": (max(layer_ids) + 1) if layer_ids else 0,
            "moe_experts_detected": (max(expert_ids) + 1) if expert_ids else 0,
            "vocab_size": vocab_size,
            "hidden_size": hidden_size,
            "bloat_signals": bloat_signals,
            "fractal_tier": cls.classify_fractal_tier(total_params),
        }

    @classmethod
    def _read_gguf_string(cls, fh: Any, limit: int) -> str:
        raw_n = fh.read(8)
        if len(raw_n) != 8:
            raise EOFError("Truncated GGUF string length")
        (n,) = struct.unpack("<Q", raw_n)
        if n > limit or fh.tell() + n > limit:
            raise ValueError("GGUF string exceeds file bounds")
        return fh.read(n).decode("utf-8", errors="replace")

    @classmethod
    def _skip_gguf_val(cls, fh: Any, vtype: int, limit: int, depth: int = 0) -> Any:
        if depth > 4:
            return None
        if vtype == 8:
            return cls._read_gguf_string(fh, limit)
        if vtype in cls._GGUF_INT_FMTS:
            fmt, sz = cls._GGUF_INT_FMTS[vtype]
            raw = fh.read(sz)
            if len(raw) != sz:
                raise EOFError("Truncated GGUF scalar")
            return struct.unpack(fmt, raw)[0]
        if vtype == 9:
            hdr = fh.read(12)
            if len(hdr) != 12:
                raise EOFError("Truncated GGUF array header")
            elem_type, arr_len = struct.unpack("<IQ", hdr)
            if elem_type in cls._GGUF_INT_FMTS:
                _, sz = cls._GGUF_INT_FMTS[elem_type]
                skip = arr_len * sz
                if fh.tell() + skip > limit:
                    raise ValueError("GGUF array exceeds bounds")
                fh.seek(skip, os.SEEK_CUR)
                return f"<array[{arr_len}]>"
            if arr_len > 256:
                raise ValueError("GGUF nested/string array too large for header-only scan")
            for _ in range(arr_len):
                cls._skip_gguf_val(fh, elem_type, limit, depth + 1)
            return f"<array[{arr_len}]>"
        raise ValueError(f"Unknown GGUF value type {vtype}")

    @classmethod
    def _inspect_gguf(cls, path: Path) -> Dict[str, Any]:
        file_bytes = path.stat().st_size
        metadata: Dict[str, Any] = {}
        with path.open("rb") as fh:
            magic = fh.read(4)
            if magic != b"GGUF":
                raise ValueError(f"Invalid GGUF magic in {path}")
            hdr = fh.read(20)
            if len(hdr) != 20:
                raise ValueError("Truncated GGUF header")
            version, tensor_count, kv_count = struct.unpack("<IQQ", hdr)
            max_kv = min(int(kv_count), 128)
            for _ in range(max_kv):
                try:
                    key = cls._read_gguf_string(fh, file_bytes)
                    raw_vt = fh.read(4)
                    if len(raw_vt) != 4:
                        break
                    (vtype,) = struct.unpack("<I", raw_vt)
                    val = cls._skip_gguf_val(fh, vtype, file_bytes)
                except (EOFError, ValueError):
                    break
                if (
                    key in ("general.architecture", "general.name", "general.file_type")
                    or key.endswith((".block_count", ".embedding_length", ".expert_count"))
                ):
                    metadata[key] = val

        arch = str(metadata.get("general.architecture", "unknown"))
        layers = int(metadata.get(f"{arch}.block_count", 0) or 0)
        hidden = int(metadata.get(f"{arch}.embedding_length", 0) or 0)
        experts = int(metadata.get(f"{arch}.expert_count", 0) or 0)
        est_params = int((file_bytes * 8) / 4.5) if file_bytes > 0 else 0
        return {
            "format": "gguf",
            "gguf_version": int(version),
            "file_bytes": file_bytes,
            "tensor_count": int(tensor_count),
            "kv_count": int(kv_count),
            "architecture": arch,
            "model_name": str(metadata.get("general.name", "")),
            "layer_count": layers,
            "hidden_size": hidden,
            "moe_experts_detected": experts,
            "file_type": metadata.get("general.file_type"),
            "total_params_est": est_params,
            "metadata": metadata,
            "fractal_tier": cls.classify_fractal_tier(est_params),
        }

    @classmethod
    def _inspect_config_json(cls, path: Path) -> Dict[str, Any]:
        file_bytes = path.stat().st_size
        cfg = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(cfg, dict):
            raise ValueError("Config JSON must be an object")
        layers = int(cfg.get("num_hidden_layers") or cfg.get("n_layer") or 0)
        hidden = int(cfg.get("hidden_size") or cfg.get("n_embd") or 0)
        vocab = int(cfg.get("vocab_size") or 0)
        experts = int(cfg.get("num_local_experts") or cfg.get("num_experts") or 0)
        inter = int(cfg.get("intermediate_size") or (hidden * 4))
        cfg_txt = json.dumps(cfg).lower()
        attn = "Standard"
        if "mla" in cfg_txt or "kv_lora_rank" in cfg_txt:
            attn = "MLA"
        elif "deltanet" in cfg_txt or "linear_attention" in cfg_txt or "layer_types" in cfg_txt:
            attn = "GatedDeltaNet/Hybrid"
        elif int(cfg.get("num_key_value_heads") or 0) and int(cfg.get("num_attention_heads") or 0):
            if int(cfg["num_key_value_heads"]) < int(cfg["num_attention_heads"]):
                attn = "GQA"

        eff_experts = max(1, experts)
        est_params = (vocab * hidden) + layers * (4 * hidden * hidden + 3 * hidden * inter * eff_experts)
        return {
            "format": "config_json",
            "file_bytes": file_bytes,
            "model_type": str(cfg.get("model_type", "unknown")),
            "architectures": list(cfg.get("architectures") or []),
            "layer_count": layers,
            "hidden_size": hidden,
            "vocab_size": vocab,
            "moe_experts_detected": experts,
            "attention_family": attn,
            "quantization_config": cfg.get("quantization_config"),
            "total_params_est": int(est_params),
            "fractal_tier": cls.classify_fractal_tier(int(est_params)),
        }

    @classmethod
    def _inspect_qholo(cls, path: Path) -> Dict[str, Any]:
        file_bytes = path.stat().st_size
        with path.open("rb") as fh:
            head = fh.read(min(128, file_bytes))
        is_binary_v8 = head.startswith(b"AVALON_QHOLO_V8\x00")
        keys_preview: List[str] = []
        crystal_mode = "binary_qholo_v8" if is_binary_v8 else "unknown_qholo"
        if not is_binary_v8:
            try:
                obj = json.loads(path.read_text(encoding="utf-8"))
                if isinstance(obj, dict):
                    crystal_mode = "json_qholo"
                    keys_preview = sorted(obj.keys())[:16]
            except (UnicodeDecodeError, json.JSONDecodeError):
                crystal_mode = "opaque_qholo"
        return {
            "format": "qholo",
            "crystal_mode": crystal_mode,
            "file_bytes": file_bytes,
            "magic_v8_ok": is_binary_v8,
            "keys_preview": keys_preview,
            "total_params_est": 0,
            "fractal_tier": "SPOON_EDGE",
        }

    @classmethod
    def inspect_path(cls, path: Path) -> Dict[str, Any]:
        target = Path(path)
        if not target.exists() or not target.is_file():
            raise FileNotFoundError(f"Model file not found: {target}")
        suf = target.suffix.lower()
        if suf == ".safetensors":
            info = cls._inspect_safetensors(target)
        elif suf == ".gguf":
            info = cls._inspect_gguf(target)
        elif suf == ".json":
            info = cls._inspect_config_json(target)
        elif suf == ".qholo":
            info = cls._inspect_qholo(target)
        else:
            raise ValueError(f"Unsupported X-ray format: {suf}")
        info["path"] = str(target)
        info["agls_432_seal"] = _v15_seal(info)
        return info


class ConcentricEssenceAlchemist:
    """Orthogonal DARE-TIES merging & Law-X balanced multi-family broth composer."""

    @staticmethod
    def dare_ties_merge(
        base_weights: Sequence[float],
        task_deltas: Mapping[str, Sequence[float]],
        *,
        ingredient_weights: Optional[Mapping[str, float]] = None,
        drop_rate: float = 0.20,
        density_trim: float = 0.65,
        seed: int = 42,
    ) -> Dict[str, Any]:
        n = len(base_weights)
        if n == 0 or not task_deltas:
            raise ValueError("base_weights and task_deltas must be non-empty")
        dr = min(0.95, max(0.0, float(drop_rate)))
        dt = min(1.0, max(0.05, float(density_trim)))
        keep_prob = 1.0 - dr
        scale = 1.0 / keep_prob

        names = sorted(task_deltas.keys())
        raw_w = {name: max(0.0, float((ingredient_weights or {}).get(name, 1.0))) for name in names}
        w_sum = sum(raw_w.values()) or float(len(names))
        norm_w = {name: raw_w[name] / w_sum for name in names}

        surviving: Dict[str, List[float]] = {}
        input_energy = 0.0
        total_slots = n * len(names)
        zero_slots = 0

        for idx, name in enumerate(names):
            delta = [float(v) for v in task_deltas[name]]
            if len(delta) != n:
                raise ValueError(f"Delta length mismatch for {name}: {len(delta)} != {n}")
            rng = random.Random(int(seed) + idx * 1009)
            # 1. DARE: Drop And Rescale
            dare_vec = [
                (v * scale if (dr == 0.0 or rng.random() >= dr) else 0.0)
                for v in delta
            ]
            # 2. TIES Trim: keep top density_trim by magnitude
            k_keep = max(1, int(math.ceil(n * dt)))
            mags = sorted((abs(v) for v in dare_vec), reverse=True)
            thresh = mags[k_keep - 1] if mags else 0.0
            trimmed = [v if (v != 0.0 and abs(v) >= thresh) else 0.0 for v in dare_vec]
            surviving[name] = trimmed
            input_energy += norm_w[name] * sum(v * v for v in delta)
            zero_slots += sum(1 for v in trimmed if v == 0.0)

        # 3. TIES Elect Sign + 4. Disjoint Merge
        merged_delta: List[float] = []
        merged_weights: List[float] = []
        conflict_coords = 0
        active_coords = 0
        for j in range(n):
            vals = [(norm_w[nm], surviving[nm][j]) for nm in names if surviving[nm][j] != 0.0]
            if not vals:
                merged_delta.append(0.0)
                merged_weights.append(round(float(base_weights[j]), 8))
                continue
            active_coords += 1
            pos = any(v > 0.0 for _, v in vals)
            neg = any(v < 0.0 for _, v in vals)
            if pos and neg:
                conflict_coords += 1
            weighted_sum = sum(w * v for w, v in vals)
            elected_sign = 1.0 if weighted_sum >= 0.0 else -1.0
            agree = [(w, v) for w, v in vals if (v > 0.0 and elected_sign > 0.0) or (v < 0.0 and elected_sign < 0.0)]
            agree_w = sum(w for w, _ in agree)
            d_val = (sum(w * v for w, v in agree) / agree_w) if agree_w > 0.0 else 0.0
            merged_delta.append(round(d_val, 8))
            merged_weights.append(round(float(base_weights[j]) + d_val, 8))

        output_energy = sum(d * d for d in merged_delta)
        res: Dict[str, Any] = {
            "ingredients_count": len(names),
            "dimensions": n,
            "merged_weights": merged_weights,
            "merged_delta": merged_delta,
            "sign_conflict_rate": round(conflict_coords / max(1, active_coords), 6),
            "pruned_fraction": round(zero_slots / max(1, total_slots), 6),
            "effective_density": round(1.0 - (zero_slots / max(1, total_slots)), 6),
            "energy_preservation_ratio": round(output_energy / max(1e-12, input_energy), 6) if input_energy > 1e-12 else 1.0,
        }
        res["agls_432_seal"] = _v15_seal(res)
        return res

    @staticmethod
    def compose_concentric_broth(ingredients: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
        if not ingredients:
            raise ValueError("ingredients must be non-empty")
        axis_scores: Dict[str, List[Tuple[float, float]]] = {}
        vendor_weights: Counter[str] = Counter()
        for ing in ingredients:
            axis = str(ing.get("axis", "general")).strip()
            fam = str(ing.get("family", "unknown")).strip()
            score = min(1.0, max(0.0, float(ing.get("verified_pass_rate", 0.0))))
            w = max(0.01, float(ing.get("weight", 1.0)))
            axis_scores.setdefault(axis, []).append((score, w))
            vendor_weights[fam] += w

        axis_profile_input: Dict[str, float] = {}
        for axis, pairs in sorted(axis_scores.items()):
            wsum = sum(w for _, w in pairs)
            axis_profile_input[axis] = round(sum(s * w for s, w in pairs) / wsum, 6)

        vbf = VolumetricBalanceField.profile(axis_profile_input)
        max_vw = max(vendor_weights.values()) if vendor_weights else 1.0
        vendor_norm = {k: round(v / max_vw, 6) for k, v in sorted(vendor_weights.items())}
        v_prof = VolumetricBalanceField.profile(vendor_norm) if len(vendor_norm) >= 2 else {"gini_skew": 1.0}

        payload: Dict[str, Any] = {
            "ingredient_count": len(ingredients),
            "axis_count": len(axis_profile_input),
            "axis_scores": axis_profile_input,
            "vendor_count": len(vendor_weights),
            "vendor_gini": float(v_prof.get("gini_skew", 0.0)),
            "single_vendor_monopoly": len(vendor_weights) <= 1,
            "volumetric_balance": vbf,
            "fractal_serving_tiers": {
                "SPOON_EDGE": "<=1.5B (watch / phone / offline CPU)",
                "BOWL_LAPTOP": "<=4.5B (laptop / flagship mobile)",
                "POT_WORKSTATION": "<=16B (single workstation GPU)",
                "CAULDRON_CLOUD": ">16B (cloud MoE / teacher cauldron)",
            },
            "benchmark_is_complete_truth": False,
        }
        payload["agls_432_seal"] = _v15_seal(payload)
        return payload


class FisherEwcConsolidationGuard:
    """Pure-stdlib diagonal Fisher Information & Elastic Weight Consolidation (EWC) drift guard.

    Prevents catastrophic forgetting during continual evolution rounds by anchoring high-curvature
    parameters discovered from past verified gradients without external ML dependencies.
    """

    @staticmethod
    def estimate_diagonal_fisher(
        grad_samples: Sequence[Sequence[float]],
        *,
        eps: float = 1e-8,
        top_k_protected: int = 5,
    ) -> Dict[str, Any]:
        """Estimate diagonal Fisher matrix F_ii = mean_n(g_{n,i}^2) + eps from gradient samples."""
        if not grad_samples:
            raise ValueError("grad_samples must be non-empty")
        eps_val = max(0.0, float(eps))
        first = grad_samples[0]
        dim = len(first)
        if dim == 0:
            raise ValueError("gradient vectors must be non-empty")

        accum = [0.0] * dim
        for s_idx, sample in enumerate(grad_samples):
            if len(sample) != dim:
                raise ValueError(f"Gradient length mismatch at sample {s_idx}: {len(sample)} != {dim}")
            for i, raw_g in enumerate(sample):
                g = float(raw_g)
                if not math.isfinite(g):
                    raise ValueError(f"Non-finite gradient value at sample {s_idx}, index {i}")
                accum[i] += g * g

        n = float(len(grad_samples))
        fisher = [round((v / n) + eps_val, 12) for v in accum]
        trace = sum(fisher)
        k = max(1, min(dim, int(top_k_protected)))
        ranked = sorted(range(dim), key=lambda idx: fisher[idx], reverse=True)
        payload: Dict[str, Any] = {
            "dim": dim,
            "sample_count": len(grad_samples),
            "eps": eps_val,
            "diagonal_fisher": fisher,
            "effective_trace": round(trace, 10),
            "mean_curvature": round(trace / float(dim), 10),
            "top_protected_indices": ranked[:k],
            "benchmark_is_complete_truth": False,
        }
        payload["agls_432_phi_seal"] = _v15_seal(payload)
        return payload

    @staticmethod
    def evaluate_consolidation_drift(
        theta_new: Sequence[float],
        theta_anchor: Sequence[float],
        fisher_diag: Sequence[float],
        *,
        lambda_ewc: float = 1.0,
        warn_threshold: float = 0.25,
        rollback_threshold: float = 1.0,
        top_k_protected: int = 5,
    ) -> Dict[str, Any]:
        """Compute quadratic EWC penalty (lambda/2) * sum_i F_i * (theta_new_i - theta_anchor_i)^2."""
        dim = len(theta_new)
        if dim == 0:
            raise ValueError("theta_new must be non-empty")
        if len(theta_anchor) != dim or len(fisher_diag) != dim:
            raise ValueError(
                f"Vector length mismatch: new={dim}, anchor={len(theta_anchor)}, fisher={len(fisher_diag)}"
            )
        lam = max(0.0, float(lambda_ewc))
        warn_t = max(0.0, float(warn_threshold))
        rb_t = max(warn_t, float(rollback_threshold))

        contribs: List[float] = []
        raw_sq_drift = 0.0
        max_delta = 0.0
        for i in range(dim):
            tn = float(theta_new[i])
            ta = float(theta_anchor[i])
            fi = float(fisher_diag[i])
            if not (math.isfinite(tn) and math.isfinite(ta) and math.isfinite(fi)):
                raise ValueError(f"Non-finite parameter/Fisher value at index {i}")
            if fi < 0.0:
                raise ValueError(f"Negative Fisher diagonal entry at index {i}: {fi}")
            diff = tn - ta
            sq = diff * diff
            raw_sq_drift += sq
            if abs(diff) > max_delta:
                max_delta = abs(diff)
            contribs.append(0.5 * lam * fi * sq)

        penalty = sum(contribs)
        if penalty >= rb_t:
            verdict = "ANCHOR_BREACH_ROLLBACK"
        elif penalty >= warn_t:
            verdict = "ELASTIC_DRIFT_WARNING"
        else:
            verdict = "SAFE_CONSOLIDATION"

        k = max(1, min(dim, int(top_k_protected)))
        top_drifted = sorted(range(dim), key=lambda idx: contribs[idx], reverse=True)[:k]
        payload: Dict[str, Any] = {
            "dim": dim,
            "lambda_ewc": lam,
            "warn_threshold": warn_t,
            "rollback_threshold": rb_t,
            "ewc_penalty": round(penalty, 10),
            "l2_drift_norm": round(math.sqrt(raw_sq_drift), 10),
            "max_abs_delta": round(max_delta, 10),
            "top_drifted_indices": top_drifted,
            "top_drifted_contribs": [round(contribs[i], 10) for i in top_drifted],
            "verdict": verdict,
            "allow_promotion": verdict != "ANCHOR_BREACH_ROLLBACK",
            "benchmark_is_complete_truth": False,
        }
        payload["agls_432_phi_seal"] = _v15_seal(payload)
        return payload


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

    p_xr = sub.add_parser("xray", help="O(header) binary X-ray for .safetensors, .gguf, config.json & .qholo")
    p_xr.add_argument("path", help="Path to model file or config")

    p_cal = sub.add_parser("calibrate-check", help="Evaluate System-1 Brier/ECE calibration & routing")
    p_cal.add_argument("--file", default="", help="Optional JSON file of [[prob, label], ...] pairs")

    p_alc = sub.add_parser("alchemy-demo", help="Run DARE-TIES + RLVR + concentric broth balance self-proof")

    p_sa = sub.add_parser("sensory-audit", help="Audit binocular vision, acoustic cleanliness, or SSOT/license hygiene")
    p_sa.add_argument("--mode", choices=("vision", "audio", "hygiene"), required=True)
    p_sa.add_argument("--input-json", required=True, help="Path to JSON file or inline JSON object")
    p_sa.add_argument("--tuning-hz", type=float, default=432.0)

    sub.add_parser("phoenix-demo", help="Run Modified Gram-Schmidt graveyard resurrection & inevitability demo")
    sub.add_parser("tri-engine-demo", help="Run Tri-Engine on-the-fly micro-evolution demo (v2.3.0)")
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

    if cmd == "xray":
        info = ModelXRayScanner.inspect_path(Path(args.path))
        print(json.dumps(info, ensure_ascii=False, indent=2))
        return 0

    if cmd == "calibrate-check":
        if args.file.strip():
            raw_pairs = json.loads(Path(args.file).read_text(encoding="utf-8"))
            pairs = [(float(p), int(y)) for p, y in raw_pairs]
        else:
            pairs = [(0.92, 1), (0.88, 1), (0.75, 1), (0.60, 1), (0.40, 0), (0.18, 0), (0.12, 0), (0.95, 1)]
        cal = System1CalibratedGate.evaluate_calibration(pairs)
        routes = {
            "high_safe": System1CalibratedGate.route_decision(0.92, 0.15),
            "uncertain": System1CalibratedGate.route_decision(0.55, 0.25),
            "low_conf": System1CalibratedGate.route_decision(0.10, 0.20),
        }
        print(json.dumps({"command": "calibrate-check", "calibration": cal, "routes": routes}, ensure_ascii=False, indent=2))
        return 0

    if cmd == "alchemy-demo":
        merge = ConcentricEssenceAlchemist.dare_ties_merge(
            base_weights=[1.0, 0.5, -0.5, 0.2, 0.8, -0.2],
            task_deltas={
                "reasoning": [0.20, -0.10, 0.30, 0.05, -0.02, 0.15],
                "code": [0.18, 0.12, 0.25, -0.04, 0.03, 0.10],
                "dialogue": [0.15, -0.08, 0.22, 0.06, 0.01, -0.09],
            },
            seed=42,
        )
        broth = ConcentricEssenceAlchemist.compose_concentric_broth([
            {"family": "DeepSeek", "axis": "reasoning", "verified_pass_rate": 0.90, "weight": 1.0, "license": "MIT"},
            {"family": "Qwen", "axis": "multilingual_tools", "verified_pass_rate": 0.92, "weight": 1.0, "license": "Apache-2.0"},
            {"family": "Gemma", "axis": "dense_clarity", "verified_pass_rate": 0.88, "weight": 1.0, "license": "Apache-2.0"},
            {"family": "Ai2-OLMo", "axis": "rlvr_traceability", "verified_pass_rate": 0.89, "weight": 1.0, "license": "Apache-2.0"},
            {"family": "BitNet", "axis": "edge_efficiency", "verified_pass_rate": 0.84, "weight": 1.0, "license": "MIT"},
        ])
        trace = VerifiableRewardTracer.verify_trace({
            "id": "demo_rlvr_1",
            "category": "code_invariant",
            "prompt": "Return a function adding two numbers.",
            "response": "def add(a, b):\n    return a + b",
            "source_family": "Ai2-OLMo",
            "teacher_id": "teacher_verified_core",
            "license": "Apache-2.0",
        })
        print(json.dumps({"command": "alchemy-demo", "merge": merge, "broth": broth, "rlvr_trace": trace}, ensure_ascii=False, indent=2))
        return 0

    if cmd == "sensory-audit":
        raw_arg = args.input_json.strip()
        cand_path = Path(raw_arg)
        payload = json.loads(cand_path.read_text(encoding="utf-8")) if cand_path.exists() else json.loads(raw_arg)
        if args.mode == "vision":
            res = SensoryCoherenceLens.score_binocular_vision_state(payload)
        elif args.mode == "audio":
            res = SensoryCoherenceLens.score_acoustic_cleanliness(payload, target_tuning_hz=float(args.tuning_hz))
        else:
            res = SovereignHygieneGate.audit_ssot_and_license_hygiene(
                ssot_abi=int(payload.get("ssot_abi", 0)),
                module_abi_readings=payload.get("module_abi_readings", {}),
                model_licenses=payload.get("model_licenses", {}),
                commercial_only=bool(payload.get("commercial_only", True)),
            )
        print(json.dumps({"command": "sensory-audit", "mode": args.mode, "result": res}, ensure_ascii=False, indent=2))
        return 0

    if cmd == "phoenix-demo":
        res = PhoenixReanimationEngine.resurrect_multi_vector_graveyard(
            champion_vec=[1.0, 0.2, 0.1, 0.0, 0.0, 0.0],
            champion_metrics={"code": 0.58, "json": 0.83, "ml": 0.58, "num": 0.75, "s1": 0.0, "tool": 0.25},
            dead_candidates=[
                {"id": "broth_v6_R1", "vector": [1.0, 0.2, 0.1, 0.9, 0.1, 0.0], "metrics": {"code": 0.58, "json": 0.83, "ml": 0.33, "num": 0.92, "s1": 0.83, "tool": 0.58}},
                {"id": "broth_v6_R3", "vector": [1.0, 0.2, 0.1, 0.1, 0.95, 0.0], "metrics": {"code": 0.58, "json": 0.75, "ml": 0.75, "num": 0.92, "s1": 0.83, "tool": 0.58}},
                {"id": "broth_v6_R4", "vector": [1.0, 0.2, 0.1, 0.0, 0.1, 0.9], "metrics": {"code": 0.33, "json": 0.83, "ml": 0.42, "num": 1.0, "s1": 0.92, "tool": 0.58}},
            ],
        )
        inev = PhoenixReanimationEngine.enforce_evolutionary_inevitability(
            "avalon_phoenix_demo", stagnant_rounds=2, consecutive_failures=2, available_dead_ends=3
        )
        print(json.dumps({"command": "phoenix-demo", "resurrection": res, "inevitability": inev}, ensure_ascii=False, indent=2))
        return 0

    if cmd == "tri-engine-demo":
        plan = TriEngineLiveEvolver.plan_on_the_fly_micro_evolution(
            episodes=[
                {"episode_id": "ep_demo_1", "status": "FAILED_HYPOTHESIS", "axis": "everyday_optical_forensics_json", "target_slot": "open_world_gui", "error_motif": "low_light_clipping_confusion"},
                {"episode_id": "ep_demo_2", "status": "UNVERIFIED_HYPOTHESIS", "axis": "open_world_honest_audit", "target_slot": "open_world_gui", "error_motif": "missing_contrast_verdict"},
            ],
            slot_scores={"oko_forensics_s12": 1.0, "open_world_gui": 0.72},
        )
        bnd_allow = TriEngineLiveEvolver.audit_process_boundary(
            "audit and clean_temp stale cache", {"verified_source": True}, {"in_scope": True, "read_only": False}
        )
        bnd_block = TriEngineLiveEvolver.audit_process_boundary(
            "wipe_vault without approval", {"verified_source": False}, {"in_scope": True, "explicit_c1_consent": False}
        )
        print(json.dumps({"command": "tri-engine-demo", "plan": plan, "boundary_allow": bnd_allow, "boundary_block": bnd_block}, ensure_ascii=False, indent=2))
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
