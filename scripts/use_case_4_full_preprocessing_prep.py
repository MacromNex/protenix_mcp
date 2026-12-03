#!/usr/bin/env python3
"""
Script: use_case_4_full_preprocessing_prep.py
Description: Full input preprocessing: protein MSA + template + RNA MSA search
(`protenix prep`).

Pass force_fresh_rna_search=True to strip a precomputed RNA MSA path first and let
`prep` search it from scratch. WARNING: that triggers an auto-download of the
NT-RNA, Rfam and RNAcentral search databases (tens of GB combined).

Original Use Case: examples/use_case_4_full_preprocessing_prep.py
Dependencies Removed: none (already a thin `protenix prep` CLI wrapper)

Usage:
    python scripts/use_case_4_full_preprocessing_prep.py --input <job_json> --out_dir <dir>

Example:
    python scripts/use_case_4_full_preprocessing_prep.py --out_dir ../output/uc4
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Optional, Union

from lib.common import (
    EXAMPLES_DATA_DIR,
    config_defaults,
    find_files,
    load_job_json,
    run_protenix,
    write_job_json,
)

from lib.common import emit_result  # noqa: E402

DEFAULT_CONFIG = {
    "msa_server_mode": "protenix",  # "protenix" or "colabfold"
    "force_fresh_rna_search": False,
}


def run_full_preprocessing_prep(
    input_file: Union[str, Path],
    out_dir: Union[str, Path],
    config: Optional[dict] = None,
    **kwargs: Any,
) -> dict:
    """
    Run full preprocessing (protein MSA + template + RNA MSA search) on a job JSON.

    Args:
        input_file: Job JSON to fully preprocess.
        out_dir: Directory to write search results and the preprocessed job JSON to.
        config: Overrides for DEFAULT_CONFIG (msa_server_mode, force_fresh_rna_search).
        **kwargs: Same keys as `config`, take precedence.

    Returns:
        Dict with `output_dir`, `output_files` (preprocessed job JSONs), and `metadata`.
    """
    input_file = Path(input_file)
    out_dir = Path(out_dir)
    cfg = {**DEFAULT_CONFIG, **(config or {}), **kwargs}

    if not input_file.exists():
        raise FileNotFoundError(f"Input file not found: {input_file}")
    out_dir.mkdir(parents=True, exist_ok=True)

    # `protenix prep` writes its "-update-*"/"-final-updated" JSON next to the input
    # file, not into --out_dir; copy the input into out_dir first so those generated
    # files land alongside the search results instead of polluting the source directory.
    jobs = load_job_json(input_file)
    if cfg["force_fresh_rna_search"]:
        for job in jobs:
            for seq in job.get("sequences", []):
                rna = seq.get("rnaSequence")
                if rna:
                    rna.pop("unpairedMsaPath", None)
    job_path = write_job_json(jobs, out_dir / "input.json")

    run_protenix(["prep", "--input", str(job_path), "--out_dir", str(out_dir), "-m", cfg["msa_server_mode"]])

    updated_jsons = [f for f in find_files(out_dir, "*.json") if Path(f).name != "input.json"]
    return {
        "output_dir": str(out_dir),
        "output_files": updated_jsons,
        "metadata": {"input_file": str(input_file), "config": cfg},
    }


def main() -> dict:
    cfg = config_defaults(DEFAULT_CONFIG)
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--input", "-i", default=str(EXAMPLES_DATA_DIR / "examples_with_rna_msa" / "example_9gmw_2.json"),
        help="Job JSON to fully preprocess.",
    )
    parser.add_argument("--out_dir", "-o", default="./output/uc4_prep", help="Output directory.")
    parser.add_argument(
        "--msa_server_mode", default=cfg["msa_server_mode"], choices=["protenix", "colabfold"],
        help="Hosted MSA search backend.",
    )
    parser.add_argument(
        "--force_fresh_rna_search", action="store_true", default=cfg["force_fresh_rna_search"],
        help="Strip precomputed RNA MSA paths to force a fresh (large) RNA MSA search.",
    )
    parser.add_argument("--config", help="JSON file overriding DEFAULT_CONFIG.")
    args = parser.parse_args()

    if args.force_fresh_rna_search:
        print(
            "WARNING: forcing a fresh RNA MSA search. This downloads the NT-RNA, "
            "Rfam and RNAcentral databases (tens of GB) on first run."
        )
    config = {"msa_server_mode": args.msa_server_mode, "force_fresh_rna_search": args.force_fresh_rna_search}
    result = run_full_preprocessing_prep(args.input, args.out_dir, config=config)
    print(f"Fully preprocessed job JSON written under {result['output_dir']}: {result['output_files']}")
    emit_result(result)
    return result


if __name__ == "__main__":
    main()
