# Protenix MCP

[Protenix](https://github.com/bytedance/Protenix) is ByteDance's open-source, trainable
reproduction of AlphaFold 3 for biomolecular structure prediction: protein, DNA, RNA,
ligands (CCD code, SMILES, or structure file), ions, covalent bonds, and residue
modifications, with support for template-guided and MSA-guided inference. This MCP wraps
the Protenix CLI (`protenix pred`/`json`/`msa`/`mt`/`prep`) for use as an MCP tool server.

## Quick Start

### Prerequisites
- Conda or Mamba (mamba recommended; used below)
- Python 3.11 (Protenix requires `>=3.11`)
- NVIDIA GPU with CUDA driver (verified on 2x A100-40GB, driver 580.173.02); GPU inference
  only -- no CPU fallback was tested
- Outbound internet access (checkpoint/MSA-server/CCD-data downloads)

### Installation

The following commands were tested and verified to work on this host (no `sudo`/`apt`
access, so `kalign`/`hmmer` are installed via bioconda into the env instead of system-wide):

```bash
cd tool-mcps/protenix_v2_mcp

# 1. Create the conda environment (Python 3.11 + kalign/hmmer for template & RNA-MSA search)
mamba create -p ./env -c bioconda -c conda-forge python=3.11 kalign2 hmmer pip -y

# 2. Install Protenix's Python dependencies (torch 2.7.1+cu126, cuequivariance, deepspeed, rdkit, ...)
./env/bin/pip install -r repo/Protenix/requirements.txt

# 3. Editable-install Protenix itself to register the `protenix` CLI entry point
./env/bin/pip install -e repo/Protenix --no-deps

# 4. MCP server dependencies
./env/bin/pip install --force-reinstall --no-cache-dir fastmcp
./env/bin/pip install loguru click

# 5. One-time CCD reference data download (~475 MB; needed for any ligand/ion/
#    residue-modification input -- NOT the full search_database.tar.gz, which is ~30 GB)
mkdir -p protenix_data && cd protenix_data
wget -c https://protenix.tos-cn-beijing.volces.com/common.tar.gz
tar -xzvf common.tar.gz && rm common.tar.gz
cd ..
```

Full details, exact versions, and issues encountered are in `reports/step3_environment.md`.

### Running the examples

All example scripts in `examples/` call the `protenix` CLI via `examples/_common.py`, which
automatically sets:
- `PROTENIX_ROOT_DIR=./protenix_data` (checkpoints, CCD data, auto-downloaded search DBs)
- `LAYERNORM_TYPE=torch` (avoids a `nvcc`-dependent JIT kernel compile; see Troubleshooting)
- `PATH` prefixed with `./env/bin` (so `kalign`/`hmmer` are found)

Run them with the env's own interpreter:
```bash
./env/bin/python examples/use_case_5_predict_basic.py --out_dir ./output/uc5
```

## Verified Use Cases

All 8 scripts below were run end-to-end on this host and produced real outputs
(`.cif` structures, confidence scores, or updated job JSONs). See
`reports/step3_use_cases.md` for full details.

| Script | Description | Example Command |
|--------|-------------|------------------|
| `examples/use_case_1_tojson_convert.py` | Convert PDB/CIF → Protenix input JSON | `./env/bin/python examples/use_case_1_tojson_convert.py` |
| `examples/use_case_2_msa_search.py` | Protein MSA search (hosted MMseqs2) | `./env/bin/python examples/use_case_2_msa_search.py` |
| `examples/use_case_3_msa_template_search.py` | MSA + template search (`protenix mt`) | `./env/bin/python examples/use_case_3_msa_template_search.py` |
| `examples/use_case_4_full_preprocessing_prep.py` | Full preprocessing (`protenix prep`) | `./env/bin/python examples/use_case_4_full_preprocessing_prep.py` |
| `examples/use_case_5_predict_basic.py` | Basic structure prediction | `./env/bin/python examples/use_case_5_predict_basic.py` |
| `examples/use_case_6_predict_multi_entity.py` | Protein+DNA+RNA+ligand+ion+bond+PTM complex | `./env/bin/python examples/use_case_6_predict_multi_entity.py --ligand_mode smiles` |
| `examples/use_case_7_predict_template_guided.py` | Template-guided prediction | `./env/bin/python examples/use_case_7_predict_template_guided.py` |
| `examples/use_case_8_predict_rna_msa.py` | RNA MSA-guided prediction | `./env/bin/python examples/use_case_8_predict_rna_msa.py` |

## Installed Packages

Key packages in `./env` (full list in `reports/step3_environment.md`):
- torch==2.7.1+cu126, torchvision==0.22.1, torchaudio==2.7.1
- cuequivariance-torch==0.8.0, deepspeed==0.17.5, triton==3.3.1
- rdkit==2025.9.3, biopython==1.85, biotite==1.4.0, pdbeccdutils==1.0.0
- protenix==2.0.0 (editable, from `repo/Protenix`)
- fastmcp==4.2.6, loguru==0.8.0, click==8.5.1
- kalign2==2.04, hmmer==3.4 (conda packages, not pip)

## Directory Structure

```
./
├── README.md                # This file
├── env/                      # Main conda environment (Python 3.11)
├── protenix_data/            # PROTENIX_ROOT_DIR: CCD data, checkpoints, search DBs (gitignored-scale, not for commit)
├── src/                      # MCP server source code (added in a later step)
├── examples/
│   ├── _common.py            # Shared CLI-invocation helper for all use_case_*.py scripts
│   ├── use_case_*.py          # 8 standalone, runnable use-case scripts
│   └── data/                  # Demo input data (PDB/CIF, FASTA, job JSONs, ligands)
├── reports/                  # Setup reports (step3_environment.md, step3_use_cases.md)
└── repo/Protenix/             # Original ByteDance/Protenix repository (Apache 2.0)
```

## Troubleshooting

### Known Issues

- **No `sudo`/`apt` access on this host**: `docs/training_inference_instructions.md`
  recommends `apt-get install kalign hmmer`. Resolved by installing `kalign2`/`hmmer`
  from the `bioconda` channel directly into `./env` instead (functionally identical).
- **`ModuleNotFoundError: No module named 'fast_layer_norm_cuda_v2'` / JIT compile failure
  when running `protenix` for the first time**: Protenix's default fused CUDA layernorm
  kernel is JIT-compiled with `nvcc` on first use, but this host only has the NVIDIA
  driver/runtime, not the CUDA `nvcc` toolchain. Fixed by setting `LAYERNORM_TYPE=torch`,
  which falls back to native PyTorch layernorm (see `docs/kernels.md` in the Protenix repo).
  All example scripts set this automatically.
- **`AssertionError: hmmsearch binary path should not be None`** when calling `protenix mt`/
  `prep` directly (not via `mamba activate`): `shutil.which("hmmsearch")` only searches
  `$PATH`, and the conda env's `bin/` isn't on `$PATH` unless activated. Fixed by prepending
  `./env/bin` to `$PATH` in the subprocess environment (done automatically in
  `examples/_common.py`).
- **`protenix mt`/`prep` write their updated JSON next to the *input* file**, not
  `--out_dir` (upstream behavior). The example scripts work around this by copying the
  input JSON into `--out_dir` first.

### Using the `protenix-v2` model

This MCP's use-case brief specifically asks for `protenix pred` with the `protenix-v2`
model. All 8 example scripts accept `--model_name protenix-v2` and are fully compatible
with it, but **its checkpoint download currently returns HTTP 403 Forbidden**
(`https://protenix.tos-cn-beijing.volces.com/checkpoint/protenix-v2.pt`), confirmed
independently with `curl`/`wget`. This matches the upstream README's notice:

> "The model weights of Protenix-v2 are proprietary and confidential information of the
> rights holder... not released under any open-source license, and may not be
> reproduced, distributed, sublicensed, disclosed, or otherwise transferred to any third
> party... without the express prior written consent of the rights holder."

All other checkpoints (`protenix_base_default_v1.0.0`, `protenix_mini_default_v0.5.0`,
etc.) download freely (HTTP 200) and are otherwise functionally equivalent (MSA/Template/
RNA-MSA support), so all example scripts default to `protenix_base_default_v1.0.0` for
verification. **If you obtain authorized `protenix-v2` weights** (e.g. through ByteDance's
[Protenix Web Server](https://protenix-server.com) or by direct request to the Protenix
team), place the `.pt` file at:
```
protenix_data/checkpoint/protenix-v2.pt
```
and pass `--model_name protenix-v2` to any example script -- no other changes are needed.

### Disk space for auto-downloaded data

- CCD reference data (`common.tar.gz`): ~475 MB, downloaded once during setup (step 5 above).
- PDB-seqres template search database: ~233 MB, auto-downloaded the first time a fresh
  template search runs (`protenix mt`, or `pred --use_template true` without a precomputed
  `templatesPath`).
- RNA MSA search databases (NT-RNA ~81 GB, RNAcentral ~14 GB, Rfam ~228 MB): **not**
  downloaded by any example script by default, since they are disproportionately large for
  routine use. UC-004 (`use_case_4_full_preprocessing_prep.py`) only triggers this if run
  with `--force_fresh_rna_search` (loudly warns before doing so).
- Model checkpoints: 134 MB (tiny) to 1.5 GB (base) each, auto-downloaded to
  `protenix_data/checkpoint/` on first use of a given `--model_name`.

## Notes

- Protenix's own code is Apache 2.0 licensed; only the `protenix-v2` checkpoint *weights*
  are gated/proprietary (see above) -- this does not affect the rest of the pipeline.
- `examples/_common.py::load_job_json()` rewrites any `./examples/...`-relative path
  embedded in a copied job JSON (e.g. `precomputed_msa_dir`, `templatesPath`) to the
  corresponding path under `examples/data/`, so the bundled demo job JSONs work regardless
  of the script's current working directory.
