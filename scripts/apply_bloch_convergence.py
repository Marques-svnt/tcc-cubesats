"""Adopts the finest mesh of ``bloch_mesh_convergence.json`` as the canonical Bloch-FEM bands of the reference cell x0.

Writes the bands to ``artigo_I_bloch_x0.json`` (the old 8-element file is kept as ``artigo_I_bloch_x0_mesh8.json``), the band
summary to ``dispersion_canonical`` of ``frente_a_engineering_checks.json`` (the key ``build_truth_json`` reads) and the
convergence table to ``f1_bloch_mesh_convergence.json``. ``export_frente_a_numbers.py`` is NOT rerun: it still carries the old proxy numbers.
"""

import json
import logging
import shutil
from pathlib import Path

import numpy as np

logger = logging.getLogger(__name__)
P = Path(__file__).resolve().parent.parent / "data" / "processed"
SRC = P / "bloch_mesh_convergence.json"


def _summary(bands: np.ndarray, gaps: int) -> dict:
    return {"band_min_hz": [float(x) for x in bands.min(1)], "band_max_hz": [float(x) for x in bands.max(1)], "n_complete_gaps": int(gaps)}


def _edges(bands: np.ndarray) -> np.ndarray:
    """Band edges that matter: optical minima and all maxima (acoustic minima are zero by construction)."""
    return np.concatenate([bands.min(1)[3:], bands.max(1)])


def main() -> None:
    """Writes the canonical bands and the convergence summary from the finest finished mesh."""
    res = json.loads(SRC.read_text())
    meshes = sorted(int(k) for k in res)
    fine, prev = meshes[-1], meshes[-2]
    bf, bp = np.array(res[str(fine)]["bands_hz"]), np.array(res[str(prev)]["bands_hz"])
    delta = float(np.max(np.abs(_edges(bf) - _edges(bp)) / _edges(bf)))
    table = {str(n): {**_summary(np.array(res[str(n)]["bands_hz"]), res[str(n)]["n_complete_gaps"]), "seconds": res[str(n)]["seconds"]} for n in meshes}
    out = {"meshes": meshes, "adopted_mesh": fine, "previous_mesh": prev, "max_relative_change_adopted_vs_previous": delta,
           "per_mesh": table, "source": "data/processed/bloch_mesh_convergence.json (scripts/run_bloch_mesh_convergence.py)"}
    (P / "f1_bloch_mesh_convergence.json").write_text(json.dumps(out, indent=2))
    old = P / "artigo_I_bloch_x0.json"
    if not (P / "artigo_I_bloch_x0_mesh8.json").exists():
        shutil.copy(old, P / "artigo_I_bloch_x0_mesh8.json")
    r = res[str(fine)]
    old.write_text(json.dumps({"k": r["k"], "bands_hz": r["bands_hz"], "labels": r["labels"]}))
    fa_path = P / "frente_a_engineering_checks.json"
    fa = json.loads(fa_path.read_text())
    if "dispersion_canonical_mesh8" not in fa:
        fa["dispersion_canonical_mesh8"] = fa["dispersion_canonical"]
    fa["dispersion_canonical"] = _summary(bf, r["n_complete_gaps"])
    fa_path.write_text(json.dumps(fa, indent=2))
    logger.info("adopted mesh %d (change vs %d: %.2f %%)", fine, prev, 100 * delta)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
