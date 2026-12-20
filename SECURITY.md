# Security Policy — Evosymbex

## Scope & Trust Model

| Boundary | Behavior |
| :--- | :--- |
| **Path Confinement** | All mutation paths in `EvolutionProposal.mutations` must resolve strictly inside `repo_dir`. Absolute paths and `..` traversal attempts are rejected with `REJECTED_PATH_VIOLATION` before any disk write. |
| **Rollback Safety** | `ChronoVault` stores compressed pre-patch snapshots and `AGLS-432-Phi` digests inside `state_dir/capsules`. On rollback, modified files are restored atomically and newly created files are removed. |
| **Static Membrane** | `BoundaryMembrane` blocks obvious destructive signatures (`eval(`, `exec(`, `subprocess`, `rm -rf`, `os.system(`, `__import__(`, etc.) before touching disk. It is a defense-in-depth screen, not a sandbox for untrusted code execution. |
| **Verifier Trust Boundary** | `--verifier-cmd` executes via the system shell inside `--repo`. Only run verifier commands you wrote or explicitly reviewed. |
| **Telemetry & Network** | Zero telemetry, zero analytics, zero outbound network calls. |

## Reporting a Vulnerability

Please report security issues privately via the repository issue tracker with a minimal reproduction case and affected version (`evosymbex --version`).
