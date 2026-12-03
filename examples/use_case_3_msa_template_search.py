"""UC-003: Sequential MSA + template search, and write the updated job JSON (`protenix mt`).

Note: on first run this downloads the PDB-seqres template search database
(a few hundred MB) to $PROTENIX_ROOT_DIR/search_database (or ~/search_database
if that variable is unset). Requires outbound internet access and kalign/hmmer
(bundled in this MCP's conda env).

Example:
    python examples/use_case_3_msa_template_search.py \\
        --input examples/data/example_without_msa.json --out_dir ./output/uc3
"""

from __future__ import annotations

import argparse
from pathlib import Path

from _common import DATA_DIR, load_job_json, run_protenix, write_job_json


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        default=str(DATA_DIR / "example_without_msa.json"),
        help="Job JSON to add MSA + template information to.",
    )
    parser.add_argument("--out_dir", default="./output/uc3_msatemplate", help="Output directory.")
    parser.add_argument(
        "--msa_server_mode",
        default="protenix",
        choices=["protenix", "colabfold"],
        help="Hosted MSA search backend to use.",
    )
    parser.add_argument(
        "--seqres_database_path",
        default=None,
        help="Path to a pre-downloaded pdb_seqres fasta (skips auto-download if set).",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    # `protenix mt` writes its "-update-msa"/"-final-updated" JSON next to the
    # input file, not into --out_dir; copy the input into out_dir first so
    # those generated files land alongside the search results instead of
    # polluting examples/data.
    jobs = load_job_json(Path(args.input))
    job_path = write_job_json(jobs, out_dir / "input.json")

    cmd = [
        "mt",
        "--input",
        str(job_path),
        "--out_dir",
        args.out_dir,
        "-m",
        args.msa_server_mode,
    ]
    if args.seqres_database_path:
        cmd += ["--seqres_database_path", args.seqres_database_path]

    run_protenix(cmd)
    print(f"MSA + template augmented job JSON written under {args.out_dir}")


if __name__ == "__main__":
    main()
