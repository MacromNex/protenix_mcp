# Protenix MCP

**AlphaFold3-style biomolecular structure prediction via Docker**

An MCP (Model Context Protocol) server wrapping [Protenix](https://github.com/bytedance/Protenix), ByteDance's open-source, trainable reproduction of AlphaFold 3. The `protenix_base_default_v1.0.0` checkpoint and the CCD reference data are baked into the image:
- Structure prediction for protein, DNA, RNA, ligands (CCD code, SMILES or structure file), ions, covalent bonds and residue modifications
- Template-guided and RNA-MSA-guided prediction
- Protein MSA search, template search and full input preprocessing (`protenix msa`/`mt`/`prep`)
- PDB/CIF to Protenix input JSON conversion (`protenix json`)
- Background job versions of every use case, plus job tracking

## Quick Start with Docker

### Approach 1: Pull Pre-built Image from GitHub
```bash
docker pull ghcr.io/macromnex/protenix_mcp:latest
claude mcp add protenix -- docker run -i --rm --user `id -u`:`id -g` --gpus all --ipc=host -v `pwd`:`pwd` ghcr.io/macromnex/protenix_mcp:latest
```

### Approach 2: Build Docker Image Locally
```bash
git clone https://github.com/MacromNex/protenix_mcp.git
cd protenix_mcp
docker build -t protenix_v2_mcp:latest .
claude mcp add protenix -- docker run -i --rm --user `id -u`:`id -g` --gpus all --ipc=host -v `pwd`:`pwd` protenix_v2_mcp:latest
```

**Note:** Run from your project directory; `` `pwd` `` is mounted so the server can read your inputs and write outputs.
Use absolute paths under that directory for input and output files.
The image (~16 GB) includes the `protenix_base_default_v1.0.0` checkpoint, the CCD reference data and the PDB seqres template database. MSA search calls a hosted MMseqs2 server, so the container needs outbound network access when `use_msa` is true.

**Requirements:**
- Docker with GPU support (`nvidia-docker` or Docker with NVIDIA runtime)
- Claude Code installed

**About the Docker Flags:**
- `-i` — Interactive mode for Claude Code
- `--rm` — Automatically remove container after exit
- `` --user `id -u`:`id -g` `` — Runs the container as your current user, so output files are owned by you (not root)
- `--gpus all` — Grants access to all available GPUs
- `--ipc=host` — Uses host IPC namespace for better performance
- `-v` — Mounts your project directory so the container can access your data

---

## Verify Installation

After adding the MCP server, you can verify it's working:

```bash
# List registered MCP servers
claude mcp list

# You should see 'protenix' in the output
```

In Claude Code, you can now use all 21 Protenix tools:
- `predict_structure` — Predict a biomolecular structure from a Protenix job JSON (GPU)
- `predict_multi_entity_complex` — Build and predict a protein + DNA + RNA + ligand + ion complex (GPU)
- `predict_structure_with_templates` — Predict a structure guided by precomputed structural templates (GPU)
- `predict_structure_with_rna_msa` — Predict a structure guided by a precomputed RNA MSA (GPU)
- `convert_structure_to_json` — Convert a PDB/CIF structure file into a Protenix input job JSON
- `search_protein_msa` — Search a hosted MMseqs2 server for protein MSAs and write .a3m files
- `search_msa_and_templates` — Run protein MSA search followed by structural template search
- `preprocess_inputs_full` — Run full input preprocessing: protein MSA + template + RNA MSA search
- `submit_structure_prediction` — Submit a biomolecular structure prediction as a background GPU job
- `submit_multi_entity_complex_prediction` — Submit the multi-entity complex prediction as a background GPU job
- `submit_template_guided_prediction` — Submit a template-guided structure prediction as a background GPU job
- `submit_rna_msa_guided_prediction` — Submit an RNA MSA-guided structure prediction as a background GPU job
- `submit_structure_to_json_conversion` — Submit PDB/CIF to Protenix-JSON conversion as a background job
- `submit_protein_msa_search` — Submit a hosted protein MSA search as a background job
- `submit_msa_and_template_search` — Submit MSA + structural template search as a background job
- `submit_full_preprocessing` — Submit full preprocessing (protein MSA + template + RNA MSA) as a job
- `get_job_status` — Get the status of a submitted job
- `get_job_result` — Get the result of a finished job
- `get_job_log` — Get the tail of a job's log
- `cancel_job` — Request cancellation of a running job
- `list_jobs` — List submitted jobs, most recent first

---

## Next Steps

- **Detailed documentation**: See [detail.md](detail.md) for comprehensive guides on:
  - Local setup with conda (alternative to Docker)
  - Reference data download and disk requirements
  - Using the gated `protenix-v2` checkpoint
  - Verified use cases and directory structure
  - Known installation issues

---

## Usage Examples

Once registered, you can use the Protenix tools directly in Claude Code:

### Example 1: Protein–DNA complex prediction

```
Run submit_structure_prediction on /path/to/complex.json with out_dir /path/to/results/protenix/, use_msa true and seeds 101,102. Track the job until it completes and report the pLDDT and ipTM for each seed.
```

### Example 2: Preprocess, then predict

```
Use preprocess_inputs_full on /path/to/input.json with out_dir /path/to/prep/ to add MSAs and templates, then run predict_structure on the prepared JSON and compare its confidence with a use_msa false run.
```

### Example 3: From a PDB entry to a prediction

```
Convert /path/to/7pzb.pdb to a Protenix input JSON with convert_structure_to_json, then submit a structure prediction from it and show me the output CIF paths when it finishes.
```

---

## Troubleshooting

**Docker not found?**
```bash
docker --version  # Install Docker if missing
```

**GPU not accessible?**
- Ensure NVIDIA Docker runtime is installed
- Check with `docker run --gpus all ubuntu nvidia-smi`

**Claude Code not found?**
```bash
# Install Claude Code
npm install -g @anthropic-ai/claude-code
```

**A prediction "succeeds" but writes no output files?**
- Check `get_job_log`, and the `ERR/` directory under your `out_dir`. The fused CUDA kernels compile on first use and need a C compiler; the image installs gcc/g++ for this, but a local (non-Docker) install may not have one on `PATH`.

**Low pLDDT on the bundled demo input?**
- The demo runs with `use_msa false` and is expected to score around 34. Set `use_msa true` for real predictions.

**Want the `protenix-v2` checkpoint?**
- Those weights are proprietary and not redistributable, so they are not in this image. See [detail.md](detail.md).

---

## License

Based on [Protenix](https://github.com/bytedance/Protenix) — Apache-2.0 (code and the baked `protenix_base_default_v1.0.0` weights). The separate `protenix-v2` checkpoint is proprietary and is not included.
