# Security Policy — Evosymbex

## Scope & Trust Model

| Boundary | Behavior |
| :--- | :--- |
| **Path Confinement** | All mutation paths in `EvolutionProposal.mutations` must resolve strictly inside `repo_dir`. Absolute paths and `..` traversal attempts are rejected with `REJECTED_PATH_VIOLATION` before any disk write. |
| **Rollback Safety** | `ChronoVault` stores compressed pre-patch snapshots and `AGLS-432-Phi` digests inside `state_dir/capsules`. On rollback, modified files are restored atomically and newly created files are removed. |
| **Static Membrane** | `BoundaryMembrane` screens candidate payloads for unsafe dynamic execution, destructive shell commands, unauthorized process spawning, or license-stripping patterns before touching disk. It is a defense-in-depth screen, not a sandbox for untrusted code execution. |
| **Verifier Trust Boundary** | `--verifier-cmd` executes via the system shell inside `--repo`. Only run verifier commands you wrote or explicitly reviewed. |
| **Privacy & Network** | Zero tracking beacons, zero analytics, zero outbound network calls. |

## Reporting a Vulnerability

Please report security issues privately via the repository issue tracker with a minimal reproduction case and affected version (`evosymbex --version`).
