"""UC-007: Template-guided structure prediction (`protenix pred --use_template true`).

Uses a job JSON that already carries precomputed `pairedMsaPath` /
`unpairedMsaPath` / `templatesPath` entries (from an earlier `protenix mt`
run), so no fresh MSA or template search is triggered.

Defaults to the protenix_base_default_v1.0.0 checkpoint. --model_name
protenix-v2 is supported but needs authorized weights; see README.md
(its auto-download currently returns HTTP 403, as the checkpoint is gated).

Example:
    python examples/use_case_7_predict_template_guided.py --out_dir ./output/uc7
"""

from __future__ import annotations

import argparse
from pathlib import Path

from _common import DATA_DIR, DEFAULT_MODEL_NAME, load_job_json, run_protenix, write_job_json


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        default=str(DATA_DIR / "examples_with_template" / "example_9fm7.json"),
        help="Job JSON with precomputed templatesPath entries.",
    )
    parser.add_argument("--out_dir", default="./output/uc7_template", help="Output directory.")
    parser.add_argument(
        "--model_name",
        default=DEFAULT_MODEL_NAME,
        help="Model checkpoint name (use 'protenix-v2' if you have authorized weights).",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    jobs = load_job_json(Path(args.input))
    job_path = write_job_json(jobs, out_dir / "input.json")

    run_protenix(
        [
            "pred",
            "-i",
            str(job_path),
            "-o",
            args.out_dir,
            "-n",
            args.model_name,
            "--use_template",
            "true",
        ]
    )
    print(f"Template-guided prediction outputs written to {args.out_dir}")


if __name__ == "__main__":
    main()
