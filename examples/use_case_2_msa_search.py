"""UC-002: Independent protein MSA search (`protenix msa`).

Searches a hosted MMseqs2 MSA server (no local database required) and writes
pairing.a3m / non_pairing.a3m files, or an updated job JSON when the input is
a JSON file. Requires outbound internet access.

Example:
    python examples/use_case_2_msa_search.py --input examples/data/prot.fasta --out_dir ./output/uc2
"""

from __future__ import annotations

import argparse
from pathlib import Path

from _common import DATA_DIR, run_protenix


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        default=str(DATA_DIR / "prot.fasta"),
        help="Protein FASTA or job JSON to search MSAs for (default: examples/data/prot.fasta).",
    )
    parser.add_argument("--out_dir", default="./output/uc2_msa", help="Output directory.")
    parser.add_argument(
        "--msa_server_mode",
        default="protenix",
        choices=["protenix", "colabfold"],
        help="Hosted MSA search backend to use.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    Path(args.out_dir).mkdir(parents=True, exist_ok=True)
    run_protenix(
        ["msa", "--input", args.input, "--out_dir", args.out_dir, "-m", args.msa_server_mode]
    )
    print(f"MSA results written to {args.out_dir}")


if __name__ == "__main__":
    main()
