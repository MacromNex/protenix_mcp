"""Shared helpers for the Protenix MCP example scripts."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

EXAMPLES_DIR = Path(__file__).resolve().parent
DATA_DIR = EXAMPLES_DIR / "data"
MCP_ROOT = EXAMPLES_DIR.parent
PROTENIX_BIN = MCP_ROOT / "env" / "bin" / "protenix"
DEFAULT_PROTENIX_ROOT_DIR = MCP_ROOT / "protenix_data"

# protenix-v2 is requested by name throughout these examples, but its
# checkpoint URL (protenix/web_service/dependency_url.py) returns HTTP 403:
# the weights are proprietary/gated by the Protenix team, unlike the other
# checkpoints (e.g. protenix_base_default_v1.0.0), which download freely.
# These scripts default to the freely downloadable model so they run
# out of the box; pass --model_name protenix-v2 once you have obtained
# authorized weights and placed them at
# $PROTENIX_ROOT_DIR/checkpoint/protenix-v2.pt (see README.md).
DEFAULT_MODEL_NAME = "protenix_base_default_v1.0.0"

_PATH_KEYS = (
    "precomputed_msa_dir",
    "pairedMsaPath",
    "unpairedMsaPath",
    "templatesPath",
)
_REPO_EXAMPLES_PREFIX = re.compile(r"^\./examples/(.+)")


def _rewrite_path(value: Any) -> Any:
    if not isinstance(value, str):
        return value
    match = _REPO_EXAMPLES_PREFIX.match(value)
    if match:
        return str(DATA_DIR / match.group(1))
    return value


def _walk(node: Any) -> Any:
    if isinstance(node, dict):
        return {
            key: (_rewrite_path(val) if key in _PATH_KEYS else _walk(val))
            for key, val in node.items()
        }
    if isinstance(node, list):
        return [_walk(item) for item in node]
    return node


def load_job_json(json_path: Path) -> list[dict]:
    """Load a Protenix job JSON, rewriting bundled './examples/...' paths to examples/data."""
    return _walk(json.loads(json_path.read_text()))


def write_job_json(jobs: list[dict], out_path: Path) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(jobs, indent=2))
    return out_path


def run_protenix(args: list[str]) -> None:
    """Run the `protenix` CLI from the MCP's conda env and stream its output."""
    if not PROTENIX_BIN.exists():
        sys.exit(
            f"protenix CLI not found at {PROTENIX_BIN}. "
            "Run this script with the MCP's env interpreter, e.g.:\n"
            f"  {MCP_ROOT / 'env' / 'bin' / 'python'} {sys.argv[0]} ..."
        )
    cmd = [str(PROTENIX_BIN), *args]
    env = os.environ.copy()
    # Put the env's bin/ first on PATH so shutil.which() finds kalign/hmmer
    # (bundled in this conda env) for template and RNA MSA search.
    env["PATH"] = f"{PROTENIX_BIN.parent}{os.pathsep}{env.get('PATH', '')}"
    env.setdefault("PROTENIX_ROOT_DIR", str(DEFAULT_PROTENIX_ROOT_DIR))
    # Avoid JIT-compiling the fused CUDA layernorm kernel, which needs nvcc
    # (not installed in this conda env); native PyTorch layernorm works fine.
    env.setdefault("LAYERNORM_TYPE", "torch")
    print(f"+ PROTENIX_ROOT_DIR={env['PROTENIX_ROOT_DIR']} {' '.join(cmd)}")
    subprocess.run(cmd, check=True, env=env)
