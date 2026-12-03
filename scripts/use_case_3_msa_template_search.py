#!/usr/bin/env python3
"""
Script: use_case_3_msa_template_search.py
Description: Sequential MSA + structural template search (`protenix mt`), writing
an updated job JSON with `templatesPath` set.

Note: on first run this downloads the PDB-seqres template search database (a few
hundred MB) to $PROTENIX_ROOT_DIR/search_database. Requires outbound internet
access and kalign/hmmer (bundled in this MCP's conda env).

Original Use Case: examples/use_case_3_msa_template_search.py
Dependencies Removed: none (already a thin `protenix mt` CLI wrapper)

Usage:
    python scripts/use_case_3_msa_template_search.py --input <job_json> --out_dir <dir>

Example:
    python scripts/use_case_3_msa_template_search.py \\
        --input ../examples/data/example_without_msa.json --out_dir ../output/uc3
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
    "seqres_database_path": None,  # pre-downloaded pdb_seqres fasta; skips auto-download
}


def run_msa_template_search(
    input_file: Union[str, Path],
    out_dir: Union[str, Path],
    config: Optional[dict] = None,
    **kwargs: Any,
) -> dict:
    """
    Run MSA + template search on a job JSON, writing an augmented copy.

    Args:
        input_file: Job JSON to add MSA + template information to.
        out_dir: Directory to write search results and the updated job JSON to.
        config: Overrides for DEFAULT_CONFIG (msa_server_mode, seqres_database_path).
        **kwargs: Same keys as `config`, take precedence.

    Returns:
        Dict with `output_dir`, `output_files` (updated job JSONs), and `metadata`.
    """
    input_file = Path(input_file)
    out_dir = Path(out_dir)
    cfg = {**DEFAULT_CONFIG, **(config or {}), **kwargs}

    if not input_file.exists():
        raise FileNotFoundError(f"Input file not found: {input_file}")
    out_dir.mkdir(parents=True, exist_ok=True)

    # `protenix mt` writes its "-update-msa"/"-final-updated" JSON next to the input
    # file, not into --out_dir; copy the input into out_dir first so those generated
    # files land alongside the search results instead of polluting the source directory.
    jobs = load_job_json(input_file)
    job_path = write_job_json(jobs, out_dir / "input.json")

    cmd = ["mt", "--input", str(job_path), "--out_dir", str(out_dir), "-m", cfg["msa_server_mode"]]
    if cfg["seqres_database_path"]:
        cmd += ["--seqres_database_path", cfg["seqres_database_path"]]
    run_protenix(cmd)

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
        "--input", "-i", default=str(EXAMPLES_DATA_DIR / "example_without_msa.json"),
        help="Job JSON to add MSA + template information to.",
    )
    parser.add_argument("--out_dir", "-o", default="./output/uc3_msatemplate", help="Output directory.")
    parser.add_argument(
        "--msa_server_mode", default=cfg["msa_server_mode"], choices=["protenix", "colabfold"],
        help="Hosted MSA search backend.",
    )
    parser.add_argument(
        "--seqres_database_path", default=cfg["seqres_database_path"],
        help="Pre-downloaded pdb_seqres fasta (skips auto-download if set).",
    )
    parser.add_argument("--config", help="JSON file overriding DEFAULT_CONFIG.")
    args = parser.parse_args()

    config = {
        "msa_server_mode": args.msa_server_mode,
        "seqres_database_path": args.seqres_database_path,
    }
    result = run_msa_template_search(args.input, args.out_dir, config=config)
    print(f"MSA + template augmented job JSON written under {result['output_dir']}: {result['output_files']}")
    emit_result(result)
    return result


if __name__ == "__main__":
    main()
