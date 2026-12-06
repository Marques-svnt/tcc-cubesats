"""Mesh convergence of the Bloch-FEM bands of the reference cell x0 (decision data for the band numbers quoted in the manuscripts)."""

import json
import logging
import time
from pathlib import Path

import numpy as np

from src.analysis.bloch_floquet import BlochFloquetAnalyzer

logger = logging.getLogger(__name__)
OUT = Path(__file__).resolve().parent.parent / "data" / "processed" / "bloch_mesh_convergence.json"
MESHES = (8, 48, 96, 128)  # 192 elements needs more than 18 GB of RAM (OOM-killed under a cap; it froze the notebook without one)


def main() -> None:
    """Computes the bands of x0 for each mesh and stores them incrementally (a crash keeps the finished meshes)."""
    out = json.loads(OUT.read_text()) if OUT.exists() else {}
    for n in MESHES:
        if str(n) in out:
            continue
        t0 = time.time()
        r = BlochFloquetAnalyzer().compute_dispersion_relation(65.75, 0.613, 10.42, 14.85, num_k_samples=30, mesh_subdivisions=n)
        b = np.array(r.dispersion_bands_hz)
        out[str(n)] = {"k": [float(x) for x in r.wave_vectors_k], "bands_hz": b.tolist(), "labels": list(r.k_path_labels),
                       "n_complete_gaps": len(r.bandgaps), "seconds": time.time() - t0}
        OUT.write_text(json.dumps(out))
        logger.info("mesh %d: gaps=%d, min kHz=%s, max kHz=%s (%.0f s)", n, len(r.bandgaps), np.round(b.min(1) / 1e3, 1).tolist(),
                    np.round(b.max(1) / 1e3, 1).tolist(), time.time() - t0)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
