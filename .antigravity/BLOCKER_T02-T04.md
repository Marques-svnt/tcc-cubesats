# Blocker on TCC-T02..T04 — Claude executor, 2026-10-18

Status: T02, T03 and T04 were **not started**, and no manuscript was edited. The 30-run T01 benchmark is still running.

## 1. `open_pipeline_results.json` comes from a calibrated proxy, not from FEA
SPEC §3 treats these numbers as solver ground truth. They are produced by
`src/analysis/open_fea_kernel.py::evaluate_candidate`, which contains no structural model:

| Quantity | How it is actually computed |
|---|---|
| f1 (clamped) | `579.62 * sqrt((k_eff / 4.7e7) / (m_total / 0.116))` |
| f1 (P-POD flexible) | `312.40 * sqrt((k_eff / 0.65e7) / (m_total / 0.116))`; `k_panels = 3.8e7 * (E/12) * (t/0.613)` |
| Higher modes | `f1 * [1.34, 1.82, 2.15, ...]` (fixed multipliers) |
| Transmissibility T | `clamp(0.20 * sqrt(0.613/t) * (65.75/theta), 0.12, 0.95)`; OpenCand_001's T = 0.12 is the clamp floor |
| Payload Grms | `14.1 * T` |
| sigma_3sigma | `132.47 * (Grms / 2.815)`, then `* Kt/1.26` |

The following numbers are therefore calibrated formulas, not physics, and violate CLAUDE.md rule 1:
- f1 in [237.9, 250.1] Hz;
- sigma_3sigma in [79.2, 112.4] MPa;
- MS_yield in [0.64, 1.32];
- T in [0.12, 0.17], i.e. 14.1 -> 1.69–2.4 Grms;
- the 579.62 Hz and 166.91 MPa values.

No code computes "modal decoupling", "effective mass distribution" or "acoustic transmission loss" as attenuation mechanisms.

## 2. Pyroshock claim is not supported
The GEVS separation-shock SRS spans roughly 100 Hz–10 kHz. The Bloch-FEM bands of the mm-scale cell, and so any gaps between them, lie at 46–520 kHz, which is entirely above that range. They cannot be credited with SRS protection.

## 3. Also inherited from the proxy chain
- The DoE dataset (`data/cubesat_fea_doe_dataset.csv`) has `execution_mode = calibrated_proxy` on every row. The PG-ResNet surrogate is trained on it, so the NSGA-II/TOPSIS front and the 30-run benchmark optimize a surrogate of the proxy.
- The Steinberg figures in T03 (N1/N2/N3, D = 0.0458) were not checked against `calculate_steinberg_fatigue_damage`.

## Suggested ticket (orchestrator's call)
**TCC-T05 — Real chassis dynamics.** It should cover:
- a scikit-fem modal model of the 1U chassis: rails + homogenized panels (C^H from T01) + 1.00 kg payload mass, with clamped and P-POD boundary conditions;
- the GEVS random-vibration response computed from those modes (modal superposition + PSD integration), yielding f1, Grms, T and sigma_3sigma;
- spectral fatigue (FLife) on the computed stress PSD;
- regenerating the DoE dataset with this solver, then retraining and re-optimizing.

Only after T05 do T02–T04 have defensible results numbers. The items that do not depend on these numbers can be done any time:
- template and jargon cleanup;
- the X-bracing and ultrasonic-band narrative (T01-verified);
- the Helicoil, buckling and CNC sections;
- references, index, duplicate removal, and compilation.
