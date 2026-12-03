#!/usr/bin/env python3
"""
Script: use_case_8_predict_rna_msa.py
Description: RNA MSA-guided structure prediction (`protenix pred --use_rna_msa true`).

Uses a job JSON whose RNA chain already carries a precomputed `unpairedMsaPath`
(from an earlier `protenix prep`/RNA MSA search run / use_case_4), so no fresh
(multi-GB) RNA MSA search is triggered.

Original Use Case: examples/use_case_8_predict_rna_msa.py
Dependencies Removed: none (already a thin `protenix pred` CLI wrapper)

Usage:
    python scripts/use_case_8_predict_rna_msa.py --input <job_json> --out_dir <dir>

Example:
    python scripts/use_case_8_predict_rna_msa.py --out_dir ../output/uc8
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Optional, Union

from lib.common import (
    DEFAULT_MODEL_NAME,
    EXAMPLES_DATA_DIR,
    config_defaults,
    find_files,
    load_job_json,
    run_protenix,
    write_job_json,
)

from lib.common import emit_result  # noqa: E402

DEFAULT_CONFIG = {
    "model_name": DEFAULT_MODEL_NAME,
}


def run_predict_rna_msa(
    input_file: Union[str, Path],
    out_dir: Union[str, Path],
    config: Optional[dict] = None,
    **kwargs: Any,
) -> dict:
    """
    Predict a structure using a job JSON with a precomputed RNA MSA.

    Args:
        input_file: Job JSON with a precomputed RNA `unpairedMsaPath`.
        out_dir: Directory to write prediction outputs to.
        config: Overrides for DEFAULT_CONFIG (model_name).
        **kwargs: Same keys as `config`, take precedence.

    Returns:
        Dict with `output_dir`, `output_files` (.cif structures + confidence JSONs),
        and `metadata`.
    """
    input_file = Path(input_file)
    out_dir = Path(out_dir)
    cfg = {**DEFAULT_CONFIG, **(config or {}), **kwargs}

    if not input_file.exists():
        raise FileNotFoundError(f"Input file not found: {input_file}")
    out_dir.mkdir(parents=True, exist_ok=True)

    jobs = load_job_json(input_file)
    job_path = write_job_json(jobs, out_dir / "input.json")

    run_protenix(
        ["pred", "-i", str(job_path), "-o", str(out_dir), "-n", cfg["model_name"], "--use_rna_msa", "true"]
    )

    return {
        "output_dir": str(out_dir),
        "output_files": find_files(out_dir, "*_sample_*.cif") + find_files(out_dir, "*confidence*.json"),
        "metadata": {"input_file": str(input_file), "config": cfg},
    }


def main() -> dict:
    cfg = config_defaults(DEFAULT_CONFIG)
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--input", "-i", default=str(EXAMPLES_DATA_DIR / "examples_with_rna_msa" / "example_9gmw_2.json"),
        help="Job JSON with a precomputed RNA unpairedMsaPath.",
    )
    parser.add_argument("--out_dir", "-o", default="./output/uc8_rna_msa", help="Output directory.")
    parser.add_argument(
        "--model_name", default=cfg["model_name"],
        help="Model checkpoint name (use 'protenix-v2' if you have authorized weights).",
    )
    parser.add_argument("--config", help="JSON file overriding DEFAULT_CONFIG.")
    args = parser.parse_args()

    result = run_predict_rna_msa(args.input, args.out_dir, config={"model_name": args.model_name})
    print(f"RNA MSA-guided prediction outputs written to {result['output_dir']}: {result['output_files']}")
    emit_result(result)
    return result


if __name__ == "__main__":
    main()
