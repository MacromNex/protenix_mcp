#!/usr/bin/env python3
"""
Script: use_case_6_predict_multi_entity.py
Description: Predict a protein + DNA + RNA + ligand + ion complex with a covalent
bond and a residue modification (`protenix pred`), demonstrating the breadth of the
Protenix input schema in one job.

Requires the CCD reference data (`common.tar.gz`, ~475 MB) extracted under
$PROTENIX_ROOT_DIR/common (see README.md). MSA search is disabled by default so the
example runs offline and fast.

Original Use Case: examples/use_case_6_predict_multi_entity.py
Dependencies Removed: none (job-JSON construction + a thin `protenix pred` CLI wrapper)

Usage:
    python scripts/use_case_6_predict_multi_entity.py --ligand_mode <ccd|smiles|sdf> --out_dir <dir>

Example:
    python scripts/use_case_6_predict_multi_entity.py --ligand_mode smiles --out_dir ../output/uc6
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Optional, Union

from lib.common import DEFAULT_MODEL_NAME, EXAMPLES_DATA_DIR, config_defaults, find_files, run_protenix, write_job_json

from lib.common import emit_result  # noqa: E402

DEFAULT_CONFIG = {
    "ligand_mode": "ccd",  # "ccd", "smiles", or "sdf"
    "model_name": DEFAULT_MODEL_NAME,
    "use_msa": False,
}


def build_multi_entity_job(ligand_mode: str, examples_data_dir: Path = EXAMPLES_DATA_DIR) -> list[dict]:
    """Build a job combining protein (with PTM), DNA, RNA, a ligand, an ion, and a covalent bond."""
    if ligand_mode == "ccd":
        ligand = {"ligand": "CCD_ATP", "count": 1}
        ligand_atom = "PA"
    elif ligand_mode == "smiles":
        smiles = (examples_data_dir / "ligands" / "7wux_smiles.smi").read_text().strip()
        ligand = {"ligand": smiles, "count": 1}
        ligand_atom = "0"
    elif ligand_mode == "sdf":
        sdf_path = examples_data_dir / "ligands" / "compounds-3d-R.sdf"
        ligand = {"ligand": f"FILE_{sdf_path}", "count": 1}
        ligand_atom = "0"
    else:
        raise ValueError(f"unknown ligand_mode: {ligand_mode}")

    job = {
        "name": f"uc6_multi_entity_{ligand_mode}",
        "sequences": [
            {
                "proteinChain": {
                    "sequence": "PREACHINGS",
                    "count": 1,
                    "modifications": [{"ptmType": "CCD_HY3", "ptmPosition": 1}],
                }
            },
            {"dnaSequence": {"sequence": "GATTACA", "count": 1}},
            {"dnaSequence": {"sequence": "TGTAATC", "count": 1}},
            {"rnaSequence": {"sequence": "GUAC", "count": 1}},
            {"ligand": ligand},
            {"ion": {"ion": "MG", "count": 1}},
        ],
        "covalent_bonds": [
            {
                "entity1": "5", "copy1": 1, "position1": "1", "atom1": ligand_atom,
                "entity2": "6", "copy2": 1, "position2": "1", "atom2": "MG",
            }
        ],
    }
    return [job]


def run_predict_multi_entity(
    out_dir: Union[str, Path],
    config: Optional[dict] = None,
    **kwargs: Any,
) -> dict:
    """
    Build and predict a multi-entity complex job.

    Args:
        out_dir: Directory to write the generated job JSON and prediction outputs to.
        config: Overrides for DEFAULT_CONFIG (ligand_mode, model_name, use_msa).
        **kwargs: Same keys as `config`, take precedence.

    Returns:
        Dict with `output_dir`, `output_files` (generated job JSON + .cif structures +
        confidence JSONs), and `metadata`.
    """
    out_dir = Path(out_dir)
    cfg = {**DEFAULT_CONFIG, **(config or {}), **kwargs}
    out_dir.mkdir(parents=True, exist_ok=True)

    job = build_multi_entity_job(cfg["ligand_mode"])
    job_path = write_job_json(job, out_dir / "input.json")

    run_protenix(
        [
            "pred", "-i", str(job_path), "-o", str(out_dir), "-n", cfg["model_name"],
            "--use_msa", "true" if cfg["use_msa"] else "false",
        ]
    )

    output_files = [str(job_path)] + find_files(out_dir, "*_sample_*.cif") + find_files(out_dir, "*confidence*.json")
    return {
        "output_dir": str(out_dir),
        "output_files": output_files,
        "metadata": {"config": cfg},
    }


def main() -> dict:
    cfg = config_defaults(DEFAULT_CONFIG)
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--ligand_mode", default=cfg["ligand_mode"], choices=["ccd", "smiles", "sdf"],
        help="How the ligand is specified in the generated job JSON.",
    )
    parser.add_argument("--out_dir", "-o", default="./output/uc6_multi_entity", help="Output directory.")
    parser.add_argument(
        "--model_name", default=cfg["model_name"],
        help="Model checkpoint name (use 'protenix-v2' if you have authorized weights).",
    )
    parser.add_argument(
        "--use_msa", action="store_true", default=cfg["use_msa"],
        help="Enable hosted MSA search (needs internet).",
    )
    parser.add_argument("--config", help="JSON file overriding DEFAULT_CONFIG.")
    args = parser.parse_args()

    config = {"ligand_mode": args.ligand_mode, "model_name": args.model_name, "use_msa": args.use_msa}
    result = run_predict_multi_entity(args.out_dir, config=config)
    print(f"Prediction outputs written to {result['output_dir']}: {result['output_files']}")
    emit_result(result)
    return result


if __name__ == "__main__":
    main()
