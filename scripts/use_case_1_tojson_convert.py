#!/usr/bin/env python3
"""
Script: use_case_1_tojson_convert.py
Description: Convert a PDB/CIF structure file into a Protenix-compatible input JSON.

Original Use Case: examples/use_case_1_tojson_convert.py
Dependencies Removed: none (already a thin `protenix json` CLI wrapper)

Usage:
    python scripts/use_case_1_tojson_convert.py --input <pdb_or_cif> --out_dir <dir>

Example:
    python scripts/use_case_1_tojson_convert.py \\
        --input ../examples/data/7pzb.pdb --out_dir ../output/uc1
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Optional, Union

from lib.common import EXAMPLES_DATA_DIR, config_defaults, find_files, run_protenix

from lib.common import emit_result  # noqa: E402

DEFAULT_CONFIG = {
    "altloc": "first",
    "assembly_id": None,
    "include_discont_poly_poly_bonds": False,
}


def run_tojson_convert(
    input_file: Union[str, Path],
    out_dir: Union[str, Path],
    config: Optional[dict] = None,
    **kwargs: Any,
) -> dict:
    """
    Convert a PDB/CIF structure file (or directory of them) to Protenix input JSON(s).

    Args:
        input_file: PDB/CIF file or directory to convert.
        out_dir: Directory to write the converted JSON(s) to.
        config: Overrides for DEFAULT_CONFIG (altloc, assembly_id, include_discont_poly_poly_bonds).
        **kwargs: Same keys as `config`, take precedence.

    Returns:
        Dict with `output_dir`, `output_files` (converted JSONs), and `metadata`.
    """
    input_file = Path(input_file)
    out_dir = Path(out_dir)
    cfg = {**DEFAULT_CONFIG, **(config or {}), **kwargs}

    if not input_file.exists():
        raise FileNotFoundError(f"Input file not found: {input_file}")
    out_dir.mkdir(parents=True, exist_ok=True)

    cmd = ["json", "--input", str(input_file), "--out_dir", str(out_dir), "--altloc", cfg["altloc"]]
    if cfg["assembly_id"]:
        cmd += ["--assembly_id", cfg["assembly_id"]]
    if cfg["include_discont_poly_poly_bonds"]:
        cmd.append("--include_discont_poly_poly_bonds")

    run_protenix(cmd)

    return {
        "output_dir": str(out_dir),
        "output_files": find_files(out_dir, "*.json"),
        "metadata": {"input_file": str(input_file), "config": cfg},
    }


def main() -> dict:
    cfg = config_defaults(DEFAULT_CONFIG)
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--input", "-i", default=str(EXAMPLES_DATA_DIR / "7pzb.pdb"), help="PDB/CIF file or directory."
    )
    parser.add_argument("--out_dir", "-o", default="./output/uc1_tojson", help="Output directory.")
    parser.add_argument("--altloc", default=cfg["altloc"], help="Altloc to keep ('first' or a letter).")
    parser.add_argument("--assembly_id", default=cfg["assembly_id"], help="Biological assembly ID to expand.")
    parser.add_argument(
        "--include_discont_poly_poly_bonds", action="store_true",
        default=cfg["include_discont_poly_poly_bonds"], help="Keep discontinuous polymer bonds.",
    )
    parser.add_argument("--config", help="JSON file overriding DEFAULT_CONFIG.")
    args = parser.parse_args()

    config = {
        "altloc": args.altloc,
        "assembly_id": args.assembly_id,
        "include_discont_poly_poly_bonds": args.include_discont_poly_poly_bonds,
    }
    result = run_tojson_convert(args.input, args.out_dir, config=config)
    print(f"Converted JSON(s) written to {result['output_dir']}: {result['output_files']}")
    emit_result(result)
    return result


if __name__ == "__main__":
    main()
