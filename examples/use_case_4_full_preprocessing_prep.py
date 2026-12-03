"""UC-004: Full input preprocessing: protein MSA + template + RNA MSA search (`protenix prep`).

By default this runs against a job JSON that already has `unpairedMsaPath` set
for its RNA chain, so `prep` only (re)does the protein MSA/template search.

Pass --force_fresh_rna_search to strip the precomputed RNA MSA path first and
let `prep` search it from scratch. WARNING: that triggers an auto-download of
the NT-RNA, Rfam and RNAcentral search databases (tens of GB combined) to
$PROTENIX_ROOT_DIR, and only makes sense if you have the disk space and time
for it.

Example:
    python examples/use_case_4_full_preprocessing_prep.py \\
        --input examples/data/examples_with_rna_msa/example_9gmw_2.json --out_dir ./output/uc4
"""

from __future__ import annotations

import argparse
from pathlib import Path

from _common import DATA_DIR, load_job_json, run_protenix, write_job_json


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        default=str(DATA_DIR / "examples_with_rna_msa" / "example_9gmw_2.json"),
        help="Job JSON to fully preprocess.",
    )
    parser.add_argument("--out_dir", default="./output/uc4_prep", help="Output directory.")
    parser.add_argument(
        "--msa_server_mode",
        default="protenix",
        choices=["protenix", "colabfold"],
        help="Hosted MSA search backend to use.",
    )
    parser.add_argument(
        "--force_fresh_rna_search",
        action="store_true",
        help="Strip precomputed RNA MSA paths to force a fresh (large) RNA MSA search.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    # `protenix prep` writes its "-update-*"/"-final-updated" JSON next to the
    # input file, not into --out_dir; copy the input into out_dir first so
    # those generated files land alongside the search results instead of
    # polluting examples/data.
    jobs = load_job_json(Path(args.input))
    if args.force_fresh_rna_search:
        print(
            "WARNING: forcing a fresh RNA MSA search. This downloads the NT-RNA, "
            "Rfam and RNAcentral databases (tens of GB) on first run."
        )
        for job in jobs:
            for seq in job.get("sequences", []):
                rna = seq.get("rnaSequence")
                if rna:
                    rna.pop("unpairedMsaPath", None)
    job_path = write_job_json(jobs, out_dir / "input.json")

    run_protenix(
        ["prep", "--input", str(job_path), "--out_dir", args.out_dir, "-m", args.msa_server_mode]
    )
    print(f"Fully preprocessed job JSON written under {args.out_dir}")


if __name__ == "__main__":
    main()
