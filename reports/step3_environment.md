# Step 3: Environment Setup Report

## Python Version Detection
- **Detected Python Requirement**: `python_requires=">=3.11"` (repo/Protenix/setup.py)
- **Strategy**: Single environment (Python 3.11 >= 3.10, no legacy environment needed)

## Package Manager
- **Available Managers**: mamba (preferred), conda
- **Selected Manager**: mamba
- **Location**: `/home/xux/miniforge3/condabin/mamba`

## Main MCP Environment
- **Location**: `./env`
- **Python Version**: 3.11.18
- **GPU**: 2x NVIDIA A100-PCIE-40GB, driver 580.173.02, CUDA 13.0 (torch uses bundled CUDA 12.6 libs)
- **System tools bundled in env**: `kalign2` 2.04, `hmmer` 3.4 (from bioconda; no sudo/apt access on this host, so these could not be installed system-wide and are installed into the conda env instead)

## Dependencies Installed

### Core (Protenix `requirements.txt`)
- torch==2.7.1 (+cu126), torchvision==0.22.1, torchaudio==2.7.1
- cuequivariance==0.14.0, cuequivariance-torch==0.8.0, cuequivariance-ops-torch-cu12==0.8.0
- deepspeed==0.17.5, triton==3.3.1
- rdkit==2025.9.3, biopython==1.85, biotite==1.4.0, gemmi==0.6.7
- pdbeccdutils==1.0.0, modelcif==1.4, fair-esm==2.0.0
- scikit-learn==1.7.1, scikit-learn-extra==0.3.0, scipy==1.17.1
- pandas==2.3.1, numpy==2.4.6, PyYAML==6.0.4
- matplotlib==3.10.5, ipywidgets==8.1.7, py3Dmol==2.5.2
- ml_collections==1.1.0, protobuf==6.31.1, icecream==2.1.7, ipdb==0.13.13, wandb==0.21.1
- `protenix==2.0.0` (editable install of `repo/Protenix`, registers the `protenix` CLI entry point)

### MCP server dependencies
- fastmcp==4.2.6 (force-reinstalled per instructions)
- loguru==0.8.0
- click==8.5.1

### CCD reference data (not a pip package, required for ligand/ion/modification inference)
- `common.tar.gz` (~475 MB) downloaded from `https://protenix.tos-cn-beijing.volces.com/common.tar.gz`
  and extracted to `./protenix_data/common/` (contains `components.cif` and
  `components.cif.rdkit_mol.pkl`, the CCD reference conformer database). Without this,
  any ligand/ion/modification lookup raises `FileNotFoundError`.

## Installation Commands Used

```bash
# 1. Package manager detection
if command -v mamba &> /dev/null; then PKG_MGR="mamba"; else PKG_MGR="conda"; fi

# 2. Environment creation, including kalign/hmmer from bioconda
#    (no sudo/apt access on this host; `apt install kalign hmmer`
#    from docs/training_inference_instructions.md was not an option)
mamba create -p ./env -c bioconda -c conda-forge python=3.11 kalign2 hmmer pip -y

# 3. Core Protenix dependencies
./env/bin/pip install -r repo/Protenix/requirements.txt

# 4. Editable install of Protenix itself, to register the `protenix` CLI
./env/bin/pip install -e repo/Protenix --no-deps

# 5. MCP server dependencies (force clean fastmcp install, per instructions)
./env/bin/pip install --force-reinstall --no-cache-dir fastmcp
./env/bin/pip install loguru click

# 6. One-time CCD reference data download (~475 MB; required for ligand/ion/
#    modification inference -- NOT the full `search_database.tar.gz`, which is ~30 GB)
mkdir -p protenix_data
cd protenix_data
wget -c https://protenix.tos-cn-beijing.volces.com/common.tar.gz
tar -xzvf common.tar.gz && rm common.tar.gz
```

## Verification Status
- [x] Main environment (`./env`) functional
- [x] `torch.cuda.is_available()` → `True`
- [x] `protenix --help` lists all 5 subcommands (`json`, `msa`, `mt`, `pred`, `prep`)
- [x] `kalign`/`hmmsearch`/`hmmbuild`/`nhmmer` resolve from the env's `bin/`
- [x] All 8 use-case scripts in `examples/` run end to end (see `step3_use_cases.md`)
- [x] Full structure prediction verified on GPU (protein, protein+DNA+RNA+ligand+ion+covalent-bond+PTM,
      template-guided, RNA-MSA-guided), producing `.cif` structures and confidence JSONs

## Issues Resolved

1. **No sudo/apt access for `kalign`/`hmmer`**: docs recommend `apt-get install kalign hmmer`;
   installed `kalign2`/`hmmer` from bioconda into `./env` instead (works identically, and is also
   how the official `docs/docker_installation.md` effectively ends up bundling them).
2. **`fast_layer_norm_cuda_v2` JIT compile failure**: the default fused CUDA layernorm kernel
   is JIT-compiled via `nvcc` on first use, but this host has the NVIDIA driver/runtime only
   (no `nvcc` toolchain installed). Fixed by setting `LAYERNORM_TYPE=torch` (falls back to
   native PyTorch layernorm; see `docs/kernels.md`). The default `triatt_kernel`/`trimul_kernel`
   (`cuequivariance`) use prebuilt wheels and are unaffected. All example scripts set this env
   var automatically via `examples/_common.py`.
3. **`protenix-v2` checkpoint is gated**: its auto-download URL
   (`protenix/web_service/dependency_url.py`) returns **HTTP 403 Forbidden** -- confirmed with
   `curl`/`wget` independent of the CLI, and consistent with the upstream README's notice that
   "The model weights of Protenix-v2 are proprietary and confidential ... not released under
   any open-source license." All other checkpoints (`protenix_base_default_v1.0.0`,
   `protenix_mini_default_v0.5.0`, etc.) download with HTTP 200. Example scripts default to
   `protenix_base_default_v1.0.0` for this reason, while still accepting
   `--model_name protenix-v2` for anyone with authorized access to the weights (place the
   `.pt` file at `$PROTENIX_ROOT_DIR/checkpoint/protenix-v2.pt`). See README.md.
4. **pip dependency warning**: installing `fastmcp` afterwards bumps `numpy` 2.4.1→2.4.6 and
   `PyYAML` 6.0.2→6.0.4 relative to Protenix's pin, producing a pip resolver warning. Both are
   patch-level bumps; all 8 use-case scripts were verified working with the bumped versions,
   so no further action was taken (same tradeoff made in `alphafold3_mcp`'s setup).
5. **`protenix mt`/`prep` write generated JSON next to the *input* file**, not `--out_dir`
   (upstream `update_infer_json`/`preprocess_input` behavior). Worked around in the example
   scripts (UC-003, UC-004) by copying the input JSON into `--out_dir` first, so generated
   `-update-msa`/`-final-updated` files land there instead of polluting `examples/data/`.

## Environment Variables Used by Examples (set automatically in `examples/_common.py`)
```bash
export PROTENIX_ROOT_DIR=<mcp_root>/protenix_data   # CCD data, downloaded checkpoints, search DBs
export LAYERNORM_TYPE=torch                          # avoid nvcc-dependent JIT kernel compile
export PATH=<mcp_root>/env/bin:$PATH                 # so shutil.which() finds kalign/hmmer
```

## Activation Commands
```bash
# Main MCP environment
mamba activate ./env
# OR invoke the env's binaries directly, e.g.:
./env/bin/protenix pred -i examples/data/input.json -o ./output -n protenix_base_default_v1.0.0
```

## Notes
- Protenix code is Apache 2.0 licensed; only the `protenix-v2` *checkpoint weights* are
  proprietary/gated (see Issue 3 above). This affects weight availability, not code licensing.
- `protenix_data/search_database/pdb_seqres_2022_09_28.fasta` (~233 MB) auto-downloads the
  first time `protenix mt`/`pred --use_template true` runs a fresh template search.
  The much larger RNA-MSA-search databases (NT-RNA ~81 GB, RNAcentral ~14 GB, Rfam ~228 MB)
  are deliberately **not** downloaded automatically by any example script; UC-004 only does so
  if explicitly asked via `--force_fresh_rna_search` (with a loud warning).
