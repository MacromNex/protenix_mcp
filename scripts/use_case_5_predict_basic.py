#!/usr/bin/env python3
"""
Script: use_case_5_predict_basic.py
Description: Basic biomolecular structure prediction (`protenix pred`).

By default MSA search is disabled (use_msa=False) so this runs offline and fast;
pass use_msa=True to enable the hosted MSA search (requires internet) for a more
accurate prediction.

Defaults to the protenix_base_default_v1.0.0 checkpoint, which downloads freely.
model_name="protenix-v2" is supported but needs authorized weights placed at
$PROTENIX_ROOT_DIR/checkpoint/protenix-v2.pt (its auto-download currently returns
HTTP 403, as the checkpoint is gated) -- see README.md.

Original Use Case: examples/use_case_5_predict_basic.py
Dependencies Removed: none (already a thin `protenix pred` CLI wrapper)

Usage:
    python scripts/use_case_5_predict_basic.py --input <job_json> --out_dir <dir>

Example:
    python scripts/use_case_5_predict_basic.py \\
        --input ../examples/data/input.json --out_dir ../output/uc5
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Optional, Union

from lib.common import DEFAULT_MODEL_NAME, EXAMPLES_DATA_DIR, config_defaults, find_files, run_protenix

from lib.common import emit_result  # noqa: E402

DEFAULT_CONFIG = {
    "model_name": DEFAULT_MODEL_NAME,
    "seeds": "101",
    "use_msa": False,
    "dtype": "bf16",  # "bf16" or "fp32"
}


def run_predict_basic(
    input_file: Union[str, Path],
    out_dir: Union[str, Path],
    config: Optional[dict] = None,
    **kwargs: Any,
) -> dict:
    """
    Predict a biomolecular structure from a Protenix job JSON.

    Args:
        input_file: Protenix job JSON.
        out_dir: Directory to write prediction outputs to.
        config: Overrides for DEFAULT_CONFIG (model_name, seeds, use_msa, dtype).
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

    cmd = [
        "pred", "-i", str(input_file), "-o", str(out_dir),
        "-n", cfg["model_name"], "-s", str(cfg["seeds"]), "-d", cfg["dtype"],
        "--use_msa", "true" if cfg["use_msa"] else "false",
    ]
    run_protenix(cmd)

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
        "--input", "-i", default=str(EXAMPLES_DATA_DIR / "input.json"), help="Protenix job JSON."
    )
    parser.add_argument("--out_dir", "-o", default="./output/uc5_predict", help="Output directory.")
    parser.add_argument(
        "--model_name", default=cfg["model_name"],
        help="Model checkpoint name (use 'protenix-v2' if you have authorized weights).",
    )
    parser.add_argument("--seeds", default=cfg["seeds"], help="Comma-separated random seeds.")
    parser.add_argument(
        "--use_msa", action="store_true", default=cfg["use_msa"],
        help="Enable hosted MSA search (needs internet).",
    )
    parser.add_argument("--dtype", default=cfg["dtype"], choices=["bf16", "fp32"], help="Inference dtype.")
    parser.add_argument("--config", help="JSON file overriding DEFAULT_CONFIG.")
    args = parser.parse_args()

    config = {
        "model_name": args.model_name, "seeds": args.seeds, "use_msa": args.use_msa, "dtype": args.dtype,
    }
    result = run_predict_basic(args.input, args.out_dir, config=config)
    print(f"Prediction outputs written to {result['output_dir']}: {result['output_files']}")
    emit_result(result)
    return result


if __name__ == "__main__":
    main()
