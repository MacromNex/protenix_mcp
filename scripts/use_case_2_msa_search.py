#!/usr/bin/env python3
"""
Script: use_case_2_msa_search.py
Description: Independent protein MSA search against a hosted MMseqs2 server.

Requires outbound internet access; no local database needed.

Original Use Case: examples/use_case_2_msa_search.py
Dependencies Removed: none (already a thin `protenix msa` CLI wrapper)

Usage:
    python scripts/use_case_2_msa_search.py --input <fasta_or_json> --out_dir <dir>

Example:
    python scripts/use_case_2_msa_search.py \\
        --input ../examples/data/prot.fasta --out_dir ../output/uc2
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Optional, Union

from lib.common import EXAMPLES_DATA_DIR, config_defaults, find_files, run_protenix

from lib.common import emit_result  # noqa: E402

DEFAULT_CONFIG = {
    "msa_server_mode": "protenix",  # "protenix" or "colabfold"
}


def run_msa_search(
    input_file: Union[str, Path],
    out_dir: Union[str, Path],
    config: Optional[dict] = None,
    **kwargs: Any,
) -> dict:
    """
    Search a hosted MMseqs2 MSA server for protein chains in a FASTA or job JSON.

    Args:
        input_file: Protein FASTA or Protenix job JSON.
        out_dir: Directory to write MSA results to.
        config: Overrides for DEFAULT_CONFIG (msa_server_mode).
        **kwargs: Same keys as `config`, take precedence.

    Returns:
        Dict with `output_dir`, `output_files` (.a3m files), and `metadata`.
    """
    input_file = Path(input_file)
    out_dir = Path(out_dir)
    cfg = {**DEFAULT_CONFIG, **(config or {}), **kwargs}

    if not input_file.exists():
        raise FileNotFoundError(f"Input file not found: {input_file}")
    out_dir.mkdir(parents=True, exist_ok=True)

    run_protenix(
        ["msa", "--input", str(input_file), "--out_dir", str(out_dir), "-m", cfg["msa_server_mode"]]
    )

    return {
        "output_dir": str(out_dir),
        "output_files": find_files(out_dir, "*.a3m"),
        "metadata": {"input_file": str(input_file), "config": cfg},
    }


def main() -> dict:
    cfg = config_defaults(DEFAULT_CONFIG)
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--input", "-i", default=str(EXAMPLES_DATA_DIR / "prot.fasta"), help="Protein FASTA or job JSON."
    )
    parser.add_argument("--out_dir", "-o", default="./output/uc2_msa", help="Output directory.")
    parser.add_argument(
        "--msa_server_mode", default=cfg["msa_server_mode"], choices=["protenix", "colabfold"],
        help="Hosted MSA search backend.",
    )
    parser.add_argument("--config", help="JSON file overriding DEFAULT_CONFIG.")
    args = parser.parse_args()

    result = run_msa_search(args.input, args.out_dir, config={"msa_server_mode": args.msa_server_mode})
    print(f"MSA results written to {result['output_dir']}: {result['output_files']}")
    emit_result(result)
    return result


if __name__ == "__main__":
    main()
