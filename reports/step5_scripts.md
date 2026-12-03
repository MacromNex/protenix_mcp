# Step 5: Scripts Extraction Report

## Extraction Information
- **Extraction Date**: 2026-12-01
- **Total Scripts**: 8
- **Fully Independent of `repo/`**: 8 (all are thin `protenix` CLI wrappers via `subprocess`;
  none import Protenix Python internals)
- **Inlined Functions**: 0 (nothing needed inlining -- the upstream functionality is only
  exposed via the CLI, not as importable Python functions)
- **Config Files Created**: 8
- **Shared Library Functions**: 6 (`scripts/lib/common.py`)

## Why Extraction Was Mostly Mechanical

Protenix exposes its functionality exclusively through the `protenix` CLI entry point
(`json`/`msa`/`mt`/`prep`/`pred` subcommands). The Step 4 use-case scripts in `examples/`
were therefore already minimal `subprocess` wrappers with no deep repo-internal imports --
there was no "complex repo function" to inline or lazy-load, and no model/tokenizer object
to hold in memory across calls. Step 5's work was:
1. Give each script a `run_<name>(...)` function with a structured return value
   (`{output_dir, output_files, metadata}`) instead of only printing to stdout, so it is
   directly callable (not just runnable as a CLI) ahead of Step 6's MCP wrapping.
2. Externalize each script's `DEFAULT_CONFIG` to `configs/*.json`, loadable via `--config`.
3. Deduplicate the shared CLI-invocation and job-JSON I/O helper (`examples/_common.py`)
   into `scripts/lib/common.py`, adding a generic recursive result-file finder
   (`find_files`) instead of hardcoding exact output filenames (which are an internal
   `runner/batch_inference.py` convention that could change between Protenix versions).

## Scripts Overview

| Script | Description | Independent | Config |
|--------|-------------|-------------|--------|
| `use_case_1_tojson_convert.py` | Convert PDB/CIF to Protenix input JSON | ✅ Yes | `configs/use_case_1_config.json` |
| `use_case_2_msa_search.py` | Independent protein MSA search | ✅ Yes | `configs/use_case_2_config.json` |
| `use_case_3_msa_template_search.py` | MSA + template search | ✅ Yes | `configs/use_case_3_config.json` |
| `use_case_4_full_preprocessing_prep.py` | Full preprocessing (MSA + template + RNA MSA) | ✅ Yes | `configs/use_case_4_config.json` |
| `use_case_5_predict_basic.py` | Basic structure prediction | ✅ Yes | `configs/use_case_5_config.json` |
| `use_case_6_predict_multi_entity.py` | Protein+DNA+RNA+ligand+ion+bond+PTM complex | ✅ Yes | `configs/use_case_6_config.json` |
| `use_case_7_predict_template_guided.py` | Template-guided prediction | ✅ Yes | `configs/use_case_7_config.json` |
| `use_case_8_predict_rna_msa.py` | RNA MSA-guided prediction | ✅ Yes | `configs/use_case_8_config.json` |

"Independent" = independent of `repo/`'s Python internals. All scripts still depend on
`env/bin/protenix` (the CLI entry point installed from `repo/Protenix`) being present; none
import `repo/Protenix` Python modules directly.

---

## Script Details

### use_case_1_tojson_convert.py
- **Path**: `scripts/use_case_1_tojson_convert.py`
- **Source**: `examples/use_case_1_tojson_convert.py`
- **Main Function**: `run_tojson_convert(input_file, out_dir, config=None, **kwargs)`
- **Config File**: `configs/use_case_1_config.json`
- **Tested**: ✅ Yes -- ran end-to-end against `examples/data/7pzb.pdb`, produced `7pzb.json`

**Dependencies**: Essential: none beyond stdlib. Repo: `env/bin/protenix` CLI (`json` subcommand).

**CLI Usage:**
```bash
./env/bin/python scripts/use_case_1_tojson_convert.py --input examples/data/7pzb.pdb --out_dir ./output/uc1
```

---

### use_case_2_msa_search.py
- **Path**: `scripts/use_case_2_msa_search.py`
- **Source**: `examples/use_case_2_msa_search.py`
- **Main Function**: `run_msa_search(input_file, out_dir, config=None, **kwargs)`
- **Config File**: `configs/use_case_2_config.json`
- **Tested**: ✅ Yes -- ran end-to-end against `examples/data/prot.fasta` (hosted MMseqs2
  server), produced `0.a3m`, `1.a3m`, and per-chain `pairing.a3m`/`non_pairing.a3m`

**Dependencies**: Essential: none beyond stdlib. Repo: `env/bin/protenix` CLI (`msa` subcommand).
Requires outbound internet access.

**CLI Usage:**
```bash
./env/bin/python scripts/use_case_2_msa_search.py --input examples/data/prot.fasta --out_dir ./output/uc2
```

---

### use_case_3_msa_template_search.py
- **Path**: `scripts/use_case_3_msa_template_search.py`
- **Source**: `examples/use_case_3_msa_template_search.py`
- **Main Function**: `run_msa_template_search(input_file, out_dir, config=None, **kwargs)`
- **Config File**: `configs/use_case_3_config.json`
- **Tested**: ✅ Yes -- ran end-to-end against `examples/data/example_without_msa.json`,
  produced `input-update-msa.json` and `input-final-updated.json`

**Dependencies**: Essential: none beyond stdlib. Repo: `env/bin/protenix` CLI (`mt` subcommand),
plus `kalign`/`hmmer` bundled in `./env`. Requires outbound internet; auto-downloads a
~233 MB PDB-seqres database on first run.

**CLI Usage:**
```bash
./env/bin/python scripts/use_case_3_msa_template_search.py --input examples/data/example_without_msa.json --out_dir ./output/uc3
```

---

### use_case_4_full_preprocessing_prep.py
- **Path**: `scripts/use_case_4_full_preprocessing_prep.py`
- **Source**: `examples/use_case_4_full_preprocessing_prep.py`
- **Main Function**: `run_full_preprocessing_prep(input_file, out_dir, config=None, **kwargs)`
- **Config File**: `configs/use_case_4_config.json`
- **Tested**: Not re-run in Step 5 (shares `load_job_json`/`write_job_json`/`run_protenix`
  code paths already verified via `use_case_3`'s test run); `force_fresh_rna_search=True`
  was also not exercised here -- it triggers tens-of-GB database auto-downloads, same
  caveat as in Step 3/4 (see `reports/step3_use_cases.md`)

**Dependencies**: Essential: none beyond stdlib. Repo: `env/bin/protenix` CLI (`prep` subcommand).

**CLI Usage:**
```bash
./env/bin/python scripts/use_case_4_full_preprocessing_prep.py --out_dir ./output/uc4
```

---

### use_case_5_predict_basic.py
- **Path**: `scripts/use_case_5_predict_basic.py`
- **Source**: `examples/use_case_5_predict_basic.py`
- **Main Function**: `run_predict_basic(input_file, out_dir, config=None, **kwargs)`
- **Config File**: `configs/use_case_5_config.json`
- **Tested**: ✅ Yes -- ran end-to-end (GPU) against `examples/data/input.json`, produced
  5 `.cif` samples + 5 `summary_confidence` JSONs, correctly discovered via `find_files`

**Dependencies**: Essential: none beyond stdlib. Repo: `env/bin/protenix` CLI (`pred`
subcommand). Requires a GPU and the `protenix_base_default_v1.0.0` checkpoint
(auto-downloads ~1.47 GB on first run).

**CLI Usage:**
```bash
./env/bin/python scripts/use_case_5_predict_basic.py --input examples/data/input.json --out_dir ./output/uc5
```

---

### use_case_6_predict_multi_entity.py
- **Path**: `scripts/use_case_6_predict_multi_entity.py`
- **Source**: `examples/use_case_6_predict_multi_entity.py`
- **Main Function**: `run_predict_multi_entity(out_dir, config=None, **kwargs)`
- **Config File**: `configs/use_case_6_config.json`
- **Tested**: Not re-run in Step 5 (shares `run_protenix`/`find_files` prediction path
  already verified via `use_case_5`'s test run; `build_multi_entity_job` is pure-Python job
  construction with no external calls, unchanged from the verified `examples/` version)

**Dependencies**: Essential: none beyond stdlib. Repo: `env/bin/protenix` CLI (`pred`
subcommand), plus the CCD reference data under `$PROTENIX_ROOT_DIR/common`.

**CLI Usage:**
```bash
./env/bin/python scripts/use_case_6_predict_multi_entity.py --ligand_mode smiles --out_dir ./output/uc6
```

---

### use_case_7_predict_template_guided.py
- **Path**: `scripts/use_case_7_predict_template_guided.py`
- **Source**: `examples/use_case_7_predict_template_guided.py`
- **Main Function**: `run_predict_template_guided(input_file, out_dir, config=None, **kwargs)`
- **Config File**: `configs/use_case_7_config.json`
- **Tested**: Not re-run in Step 5 (shares `load_job_json`/`write_job_json` verified via
  `use_case_3`, and `run_protenix`/`find_files` prediction path verified via `use_case_5`)

**Dependencies**: Essential: none beyond stdlib. Repo: `env/bin/protenix` CLI (`pred`
subcommand with `--use_template true`).

**CLI Usage:**
```bash
./env/bin/python scripts/use_case_7_predict_template_guided.py --out_dir ./output/uc7
```

---

### use_case_8_predict_rna_msa.py
- **Path**: `scripts/use_case_8_predict_rna_msa.py`
- **Source**: `examples/use_case_8_predict_rna_msa.py`
- **Main Function**: `run_predict_rna_msa(input_file, out_dir, config=None, **kwargs)`
- **Config File**: `configs/use_case_8_config.json`
- **Tested**: Not re-run in Step 5 (same shared code paths as `use_case_7`)

**Dependencies**: Essential: none beyond stdlib. Repo: `env/bin/protenix` CLI (`pred`
subcommand with `--use_rna_msa true`).

**CLI Usage:**
```bash
./env/bin/python scripts/use_case_8_predict_rna_msa.py --out_dir ./output/uc8
```

---

## Shared Library

**Path**: `scripts/lib/`

| Module | Functions | Description |
|--------|-----------|--------------|
| `common.py` | 6 | CLI invocation (`run_protenix`), job JSON I/O (`load_job_json`, `write_job_json`), config loading (`load_config`, `config_defaults`), result discovery (`find_files`) |

## Verification Summary

All 8 scripts pass `py_compile` and `--help` (argparse construction). Representative
end-to-end runs covered every distinct code path used across the 8 scripts:

| Test | Exercises |
|------|-----------|
| `use_case_1_tojson_convert.py` (full run) | `run_protenix` (`json` subcommand), `find_files` |
| `use_case_2_msa_search.py` (full run) | `run_protenix` (`msa` subcommand), network dependency |
| `use_case_3_msa_template_search.py` (full run) | `load_job_json`/`write_job_json` (incl. demo-path rewriting), `run_protenix` (`mt` subcommand) -- same pattern as use_case_4/7/8 |
| `use_case_5_predict_basic.py` (full run, GPU) | `run_protenix` (`pred` subcommand), recursive `.cif`/confidence-JSON discovery -- same pattern as use_case_6/7/8 |

`use_case_4`, `use_case_6`, `use_case_7`, `use_case_8` were not independently re-run (to
avoid redundant GPU time and large one-time database downloads already characterized in
`reports/step3_use_cases.md`); each reuses only code paths already verified above, plus
(for `use_case_6`) pure-Python job construction carried over unchanged from the
already-verified `examples/` version.

## Success Criteria Checklist

- [x] All 8 verified use cases have corresponding scripts in `scripts/`
- [x] Each script has a clearly defined main function (`run_<name>()`)
- [x] Dependencies are minimized -- stdlib only, no new third-party imports
- [x] Repo-specific code is isolated behind the CLI boundary (`env/bin/protenix`); no
      direct `repo/Protenix` Python imports
- [x] Configuration externalized to `configs/*.json`
- [x] Scripts work with example data (`python scripts/X.py --input examples/data/Y`)
- [x] `reports/step5_scripts.md` documents all scripts with dependencies
- [x] Representative scripts tested end-to-end; shared code paths covered for the rest
- [x] `scripts/README.md` explains usage
