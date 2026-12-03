"""UC-006: Predict a protein + DNA + RNA + ligand + ion complex with covalent bonds
and residue modifications (`protenix pred`).

Demonstrates the full breadth of the Protenix input schema in one job:
  * proteinChain with a post-translational modification (ptmType)
  * double-stranded DNA with a base modification
  * a short RNA chain
  * a ligand, specified as a CCD code, a SMILES string, or an SDF file (--ligand_mode)
  * an ion
  * a covalent bond between the ligand and the ion

Requires the CCD reference data (`common.tar.gz`, ~475 MB) to be extracted
under $PROTENIX_ROOT_DIR/common (see README.md); MSA search is disabled
(--use_msa false) by default so the example runs offline and fast.

Defaults to the protenix_base_default_v1.0.0 checkpoint. --model_name
protenix-v2 is supported but needs authorized weights; see README.md
(its auto-download currently returns HTTP 403, as the checkpoint is gated).

Example:
    python examples/use_case_6_predict_multi_entity.py --ligand_mode smiles --out_dir ./output/uc6
"""

from __future__ import annotations

import argparse
from pathlib import Path

from _common import DATA_DIR, DEFAULT_MODEL_NAME, run_protenix, write_job_json


def build_job(ligand_mode: str) -> list[dict]:
    if ligand_mode == "ccd":
        ligand = {"ligand": "CCD_ATP", "count": 1}
        ligand_atom = "PA"
    elif ligand_mode == "smiles":
        smiles = (DATA_DIR / "ligands" / "7wux_smiles.smi").read_text().strip()
        ligand = {"ligand": smiles, "count": 1}
        ligand_atom = "0"
    elif ligand_mode == "sdf":
        sdf_path = DATA_DIR / "ligands" / "compounds-3d-R.sdf"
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
                "entity1": "5",
                "copy1": 1,
                "position1": "1",
                "atom1": ligand_atom,
                "entity2": "6",
                "copy2": 1,
                "position2": "1",
                "atom2": "MG",
            }
        ],
    }
    return [job]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--ligand_mode",
        default="ccd",
        choices=["ccd", "smiles", "sdf"],
        help="How the ligand is specified in the generated job JSON.",
    )
    parser.add_argument("--out_dir", default="./output/uc6_multi_entity", help="Output directory.")
    parser.add_argument(
        "--model_name",
        default=DEFAULT_MODEL_NAME,
        help="Model checkpoint name (use 'protenix-v2' if you have authorized weights).",
    )
    parser.add_argument(
        "--use_msa", action="store_true", help="Enable hosted MSA search (needs internet)."
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    job = build_job(args.ligand_mode)
    job_path = write_job_json(job, out_dir / "input.json")

    run_protenix(
        [
            "pred",
            "-i",
            str(job_path),
            "-o",
            args.out_dir,
            "-n",
            args.model_name,
            "--use_msa",
            "true" if args.use_msa else "false",
        ]
    )
    print(f"Prediction outputs written to {args.out_dir}")


if __name__ == "__main__":
    main()
