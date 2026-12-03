"""UC-001: Convert a PDB/CIF structure file into a Protenix-compatible input JSON.

Example:
    python examples/use_case_1_tojson_convert.py --input examples/data/7pzb.pdb --out_dir ./output/uc1
"""

from __future__ import annotations

import argparse
from pathlib import Path

from _common import DATA_DIR, run_protenix


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        default=str(DATA_DIR / "7pzb.pdb"),
        help="PDB/CIF file or directory to convert (default: examples/data/7pzb.pdb).",
    )
    parser.add_argument("--out_dir", default="./output/uc1_tojson", help="Output directory.")
    parser.add_argument(
        "--altloc",
        default="first",
        help="Altloc conformation to keep ('first' or a letter like 'A').",
    )
    parser.add_argument(
        "--assembly_id", default=None, help="Biological assembly ID to expand (optional)."
    )
    parser.add_argument(
        "--include_discont_poly_poly_bonds",
        action="store_true",
        help="Keep discontinuous polymer-polymer bonds (e.g. cyclic peptides).",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    Path(args.out_dir).mkdir(parents=True, exist_ok=True)

    cmd = ["json", "--input", args.input, "--out_dir", args.out_dir, "--altloc", args.altloc]
    if args.assembly_id:
        cmd += ["--assembly_id", args.assembly_id]
    if args.include_discont_poly_poly_bonds:
        cmd.append("--include_discont_poly_poly_bonds")

    run_protenix(cmd)
    print(f"Converted JSON(s) written to {args.out_dir}")


if __name__ == "__main__":
    main()
