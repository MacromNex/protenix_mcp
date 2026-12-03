"""UC-005: Basic biomolecular structure prediction (`protenix pred`).

By default MSA search is disabled (--use_msa false) so the example runs
offline and fast; pass --use_msa to enable the hosted MSA search (requires
internet) for a more accurate prediction.

Defaults to the protenix_base_default_v1.0.0 checkpoint, which downloads
freely. The protenix-v2 model requested by this MCP's use-case brief can be
selected with --model_name protenix-v2, but ByteDance currently serves that
checkpoint under a gated/proprietary license (the auto-download URL returns
HTTP 403) -- see README.md for how to supply authorized protenix-v2 weights.

Example:
    python examples/use_case_5_predict_basic.py --input examples/data/input.json --out_dir ./output/uc5
"""

from __future__ import annotations

import argparse
from pathlib import Path

from _common import DATA_DIR, DEFAULT_MODEL_NAME, run_protenix


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        default=str(DATA_DIR / "input.json"),
        help="Protenix job JSON (default: examples/data/input.json, a single protein chain).",
    )
    parser.add_argument("--out_dir", default="./output/uc5_predict", help="Output directory.")
    parser.add_argument(
        "--model_name",
        default=DEFAULT_MODEL_NAME,
        help="Model checkpoint name (use 'protenix-v2' if you have authorized weights).",
    )
    parser.add_argument("--seeds", default="101", help="Comma-separated random seeds.")
    parser.add_argument(
        "--use_msa", action="store_true", help="Enable hosted MSA search (needs internet)."
    )
    parser.add_argument("--dtype", default="bf16", choices=["bf16", "fp32"], help="Inference dtype.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    Path(args.out_dir).mkdir(parents=True, exist_ok=True)

    cmd = [
        "pred",
        "-i",
        args.input,
        "-o",
        args.out_dir,
        "-n",
        args.model_name,
        "-s",
        args.seeds,
        "-d",
        args.dtype,
        "--use_msa",
        "true" if args.use_msa else "false",
    ]
    run_protenix(cmd)
    print(f"Prediction outputs written to {args.out_dir}")


if __name__ == "__main__":
    main()
