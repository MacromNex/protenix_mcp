"""Shared helpers for the Protenix MCP scripts: CLI invocation and job JSON I/O.

Protenix exposes its full functionality through a CLI (`protenix json/msa/mt/prep/pred`),
so these scripts call it via subprocess rather than importing repo internals.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Optional

LIB_DIR = Path(__file__).resolve().parent
SCRIPTS_DIR = LIB_DIR.parent
MCP_ROOT = SCRIPTS_DIR.parent
EXAMPLES_DATA_DIR = MCP_ROOT / "examples" / "data"
PROTENIX_BIN = MCP_ROOT / "env" / "bin" / "protenix"
DEFAULT_PROTENIX_ROOT_DIR = MCP_ROOT / "protenix_data"

# protenix-v2 is requested by name in this MCP's use-case brief, but its checkpoint
# URL (protenix/web_service/dependency_url.py) returns HTTP 403: the weights are
# proprietary/gated by the Protenix team, unlike protenix_base_default_v1.0.0, which
# downloads freely. Scripts default to it so they run out of the box; pass
# model_name="protenix-v2" once you have authorized weights placed at
# $PROTENIX_ROOT_DIR/checkpoint/protenix-v2.pt (see README.md).
DEFAULT_MODEL_NAME = "protenix_base_default_v1.0.0"

# Bundled example job JSONs (copied verbatim from the upstream repo) embed
# "./examples/..." relative paths pointing at the repo's own examples directory.
# Rewrite those to this MCP's examples/data/ so the bundled demo data is self-contained.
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
        return str(EXAMPLES_DATA_DIR / match.group(1))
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
    return _walk(json.loads(Path(json_path).read_text()))


def write_job_json(jobs: list[dict], out_path: Path) -> Path:
    """Write a job JSON, creating parent directories as needed."""
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(jobs, indent=2))
    return out_path


def run_protenix(args: list[str], protenix_root_dir: Path | str | None = None) -> None:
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
    env.setdefault("PROTENIX_ROOT_DIR", str(protenix_root_dir or DEFAULT_PROTENIX_ROOT_DIR))
    # Avoid JIT-compiling the fused CUDA layernorm kernel, which needs nvcc
    # (not installed in this conda env); native PyTorch layernorm works fine.
    env.setdefault("LAYERNORM_TYPE", "torch")
    print(f"+ PROTENIX_ROOT_DIR={env['PROTENIX_ROOT_DIR']} {' '.join(cmd)}")
    subprocess.run(cmd, check=True, env=env)


def find_files(root: Path | str, pattern: str) -> list[str]:
    """Recursively glob `root` for `pattern`, returning sorted string paths."""
    return sorted(str(p) for p in Path(root).rglob(pattern))


def load_config(config_path: Path | str | None, defaults: dict) -> dict:
    """Merge a JSON config file (if given) over `defaults`. Unknown keys are ignored."""
    if not config_path:
        return dict(defaults)
    overrides = json.loads(Path(config_path).read_text())
    return {**defaults, **{k: v for k, v in overrides.items() if not k.startswith("_")}}


def config_defaults(defaults: dict) -> dict:
    """Pre-parse a `--config` flag out of sys.argv and merge it over `defaults`.

    Use the result as argparse `default=` values so precedence is:
    explicit CLI flag > --config file > DEFAULT_CONFIG.
    """
    pre = argparse.ArgumentParser(add_help=False)
    pre.add_argument("--config")
    pre_args, _ = pre.parse_known_args()
    return load_config(pre_args.config, defaults)


def emit_result(result: dict, result_json: Optional[str] = None) -> None:
    """Print the result as JSON and, if asked, persist it for the job manager.

    The MCP job manager sets $PROTENIX_RESULT_PATH to <job_dir>/result.json and
    reads the file back in get_job_result(). With neither `result_json` nor that
    variable set, this is just a print, so the scripts stay usable standalone.
    """
    text = json.dumps(result, indent=2)
    print(text)
    target = result_json or os.environ.get("PROTENIX_RESULT_PATH")
    if target:
        Path(target).parent.mkdir(parents=True, exist_ok=True)
        Path(target).write_text(text)
