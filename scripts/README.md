# MCP Scripts

Clean, self-contained scripts extracted from `examples/` for MCP tool wrapping (Step 6).

## Design Notes

Protenix exposes its full functionality through a CLI (`protenix json/msa/mt/prep/pred`),
so there was no deep repo-internal Python API to extract or inline -- every script here is
already a thin, dependency-minimal `subprocess` wrapper around that CLI. What Step 5 added
on top of `examples/`:
- A `run_<name>(...)` function per script with explicit parameters and a structured
  `{output_dir, output_files, metadata}` return value (instead of only printing to stdout),
  ready to be wrapped as an MCP tool in Step 6.
- Defaults externalized to `configs/*.json`, loadable via `--config` (precedence:
  explicit CLI flag > `--config` file > script's `DEFAULT_CONFIG`).
- Shared helpers moved to `scripts/lib/common.py` (CLI invocation, job JSON I/O,
  config loading, recursive result-file discovery) instead of being duplicated per script.

## Scripts

| Script | Description | Repo Dependent | Config |
|--------|-------------|-----------------|--------|
| `use_case_1_tojson_convert.py` | Convert PDB/CIF to Protenix input JSON | No (CLI only) | `configs/use_case_1_config.json` |
| `use_case_2_msa_search.py` | Independent protein MSA search | No (CLI only) | `configs/use_case_2_config.json` |
| `use_case_3_msa_template_search.py` | MSA + template search | No (CLI only) | `configs/use_case_3_config.json` |
| `use_case_4_full_preprocessing_prep.py` | Full preprocessing (MSA + template + RNA MSA) | No (CLI only) | `configs/use_case_4_config.json` |
| `use_case_5_predict_basic.py` | Basic structure prediction | No (CLI only) | `configs/use_case_5_config.json` |
| `use_case_6_predict_multi_entity.py` | Protein+DNA+RNA+ligand+ion+bond+PTM complex | No (CLI only) | `configs/use_case_6_config.json` |
| `use_case_7_predict_template_guided.py` | Template-guided prediction | No (CLI only) | `configs/use_case_7_config.json` |
| `use_case_8_predict_rna_msa.py` | RNA MSA-guided prediction | No (CLI only) | `configs/use_case_8_config.json` |

"No (CLI only)" means the script never imports Protenix Python internals; it only locates
and shells out to `env/bin/protenix` (see `lib/common.py::run_protenix`).

## Usage

Run with the MCP's own conda env interpreter from the MCP root (or `scripts/` -- both work,
since `--out_dir`/`--input` default to relative paths resolved from the current directory):

```bash
# From the MCP root
./env/bin/python scripts/use_case_5_predict_basic.py --input examples/data/input.json --out_dir ./output/uc5

# With a custom config file
./env/bin/python scripts/use_case_5_predict_basic.py --out_dir ./output/uc5 --config configs/use_case_5_config.json
```

Each script also exposes `main() -> dict`, returning the same structured result it prints.

## Shared Library

`scripts/lib/common.py`:

| Function | Description |
|----------|--------------|
| `run_protenix(args, protenix_root_dir=None)` | Shells out to `env/bin/protenix`, setting `PROTENIX_ROOT_DIR`, `LAYERNORM_TYPE`, `PATH`. |
| `load_job_json(path)` / `write_job_json(jobs, path)` | Read/write a Protenix job JSON; `load_job_json` rewrites bundled `./examples/...` demo paths to `examples/data/`. |
| `find_files(root, pattern)` | Recursively glob a directory for result-file discovery (`.cif`, `.json`, `.a3m`). |
| `load_config(config_path, defaults)` / `config_defaults(defaults)` | JSON config loading/merging for the `--config` flag. |

## For MCP Wrapping (Step 6)

Each script exports a `run_<name>()` function ready to be wrapped:

```python
from scripts.use_case_5_predict_basic import run_predict_basic

# In MCP tool:
@mcp.tool()
def predict_structure(input_file: str, output_dir: str, model_name: str = None):
    return run_predict_basic(input_file, output_dir, config={"model_name": model_name} if model_name else None)
```
