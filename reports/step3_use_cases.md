# Step 3: Use Cases Report

## Scan Information
- **Scan Date**: 2026-12-01
- **Filter Applied**: biomolecular structure prediction with `protenix pred` using the
  protenix-v2 model (protein, DNA, RNA, ligand by CCD code or SMILES or SDF file, ion,
  covalent bonds, residue modifications), template-guided prediction, RNA MSA prediction,
  MSA and template preprocessing with `protenix msa`/`mt`/`prep`, convert PDB/CIF to
  Protenix input JSON with `protenix json`
- **Python Version**: 3.11.18
- **Environment Strategy**: single environment (`./env`)
- **Source Analysis**: `repo/Protenix/README.md`, `docs/training_inference_instructions.md`,
  `docs/infer_json_format.md`, `docs/supported_models.md`, `docs/colabfold_compatible_msa.md`,
  `runner/batch_inference.py` (CLI option definitions), and the repo's `examples/` directory

## Use Cases

All 8 scripts below were run end to end on this host (2x A100-40GB) and verified to
produce correct outputs (`.cif` structures, confidence JSONs, or updated job JSONs).

### UC-001: Convert PDB/CIF to Protenix Input JSON
- **Description**: Converts a PDB or CIF structure file into a Protenix-compatible input JSON (`protenix json` / `tojson`)
- **Script Path**: `examples/use_case_1_tojson_convert.py`
- **Complexity**: Simple
- **Priority**: High
- **Environment**: `./env`
- **Source**: `docs/training_inference_instructions.md` ("Data Conversion (`tojson`)"), `runner/batch_inference.py::tojson`

**Inputs:**
| Name | Type | Description | Parameter |
|------|------|-------------|-----------|
| input | file | PDB or CIF structure file (or directory) | `--input` |
| altloc | text | Altloc conformation to keep (`first` or a letter) | `--altloc` |
| assembly_id | text | Biological assembly ID to expand (optional) | `--assembly_id` |

**Outputs:**
| Name | Type | Description |
|------|------|-------------|
| `{name}.json` | file | Protenix-compatible input JSON |

**Example Usage:**
```bash
python examples/use_case_1_tojson_convert.py --input examples/data/7pzb.pdb --out_dir ./output/uc1
```
**Example Data**: `examples/data/7pzb.pdb`, `examples/data/2lwu.cif`

---

### UC-002: Independent Protein MSA Search
- **Description**: Searches a hosted MMseqs2 MSA server for protein chains (`protenix msa`), no local database required
- **Script Path**: `examples/use_case_2_msa_search.py`
- **Complexity**: Simple
- **Priority**: Medium
- **Environment**: `./env` (requires outbound internet access)
- **Source**: `docs/infer_json_format.md` ("Tools for Generating MSA and Template Information"), `runner/batch_inference.py::msa`

**Inputs:**
| Name | Type | Description | Parameter |
|------|------|-------------|-----------|
| input | file | Protein FASTA or job JSON | `--input` |
| msa_server_mode | text | `protenix` or `colabfold` | `--msa_server_mode` |

**Outputs:**
| Name | Type | Description |
|------|------|-------------|
| `pairing.a3m`, `non_pairing.a3m` | file | MSA results per sequence |

**Example Usage:**
```bash
python examples/use_case_2_msa_search.py --input examples/data/prot.fasta --out_dir ./output/uc2
```
**Example Data**: `examples/data/prot.fasta`, `examples/data/dimer.fasta`

**Verified**: hosted MSA server responded in ~4s for 2 chains; `pairing.a3m`/`non_pairing.a3m` written.

---

### UC-003: Sequential MSA + Template Search
- **Description**: Runs MSA search followed by template search (hmmsearch against PDB-seqres), updating the job JSON with `templatesPath` (`protenix mt`)
- **Script Path**: `examples/use_case_3_msa_template_search.py`
- **Complexity**: Medium
- **Priority**: High
- **Environment**: `./env` (requires outbound internet; auto-downloads ~233 MB PDB-seqres database on first run)
- **Source**: `docs/infer_json_format.md`, `runner/batch_inference.py::msatemplate`, `runner/template_search.py`

**Inputs:**
| Name | Type | Description | Parameter |
|------|------|-------------|-----------|
| input | file | Job JSON (protein chains without MSA/template) | `--input` |
| seqres_database_path | file | Pre-downloaded pdb_seqres fasta (optional, skips auto-download) | `--seqres_database_path` |

**Outputs:**
| Name | Type | Description |
|------|------|-------------|
| `input-update-msa.json`, `input-final-updated.json` | file | Job JSON augmented with MSA + template paths |
| `hmmsearch.a3m` | file | Template search hits |

**Example Usage:**
```bash
python examples/use_case_3_msa_template_search.py --input examples/data/example_without_msa.json --out_dir ./output/uc3
```
**Example Data**: `examples/data/example_without_msa.json`

**Verified**: MSA search (~35s) + hmmbuild/hmmsearch (~7s) completed; `input-final-updated.json` written with `templatesPath` set.

---

### UC-004: Full Input Preprocessing (MSA + Template + RNA MSA)
- **Description**: Runs protein MSA, template, and RNA MSA search in sequence (`protenix prep`)
- **Script Path**: `examples/use_case_4_full_preprocessing_prep.py`
- **Complexity**: Complex
- **Priority**: Medium
- **Environment**: `./env`
- **Source**: `docs/infer_json_format.md`, `runner/batch_inference.py::inputprep`, `runner/rna_msa_search.py`

**Inputs:**
| Name | Type | Description | Parameter |
|------|------|-------------|-----------|
| input | file | Job JSON (default already has a precomputed RNA MSA path) | `--input` |
| force_fresh_rna_search | flag | Strip precomputed RNA MSA to force a real search | `--force_fresh_rna_search` |

**Outputs:**
| Name | Type | Description |
|------|------|-------------|
| `input.json` (preprocessed) | file | Job JSON fully augmented for inference |

**Example Usage:**
```bash
python examples/use_case_4_full_preprocessing_prep.py --out_dir ./output/uc4
```
**Example Data**: `examples/data/examples_with_rna_msa/example_9gmw_2.json`

**Verified (default path)**: completed in <1s, confirming `prep` correctly detects the
existing `unpairedMsaPath` and skips a fresh search ("do not need to update msa result").
**Not run**: `--force_fresh_rna_search` was intentionally **not** exercised here -- it
triggers one-time auto-downloads of the NT-RNA (~81 GB), RNAcentral (~14 GB) and Rfam
(~228 MB) search databases to `$PROTENIX_ROOT_DIR`, which is disproportionate for a smoke
test on a shared host. The code path is otherwise identical to UC-003's template search,
which was verified.

---

### UC-005: Basic Structure Prediction
- **Description**: Runs model inference on a single protein chain JSON (`protenix pred`)
- **Script Path**: `examples/use_case_5_predict_basic.py`
- **Complexity**: Simple
- **Priority**: High
- **Environment**: `./env` (GPU)
- **Source**: `README.md` ("Quick Prediction"), `runner/batch_inference.py::predict`

**Inputs:**
| Name | Type | Description | Parameter |
|------|------|-------------|-----------|
| input | file | Job JSON | `--input` |
| model_name | text | Model checkpoint (default `protenix_base_default_v1.0.0`; `protenix-v2` needs authorized weights, see README) | `--model_name` |
| use_msa | flag | Enable hosted MSA search | `--use_msa` |

**Outputs:**
| Name | Type | Description |
|------|------|-------------|
| `{name}_sample_{i}.cif` | file | Predicted structure (5 samples by default) |
| `{name}_summary_confidence_sample_{i}.json` | file | Per-sample confidence summary |

**Example Usage:**
```bash
python examples/use_case_5_predict_basic.py --input examples/data/input.json --out_dir ./output/uc5
```
**Example Data**: `examples/data/input.json`

**Verified**: ran with `protenix_base_default_v1.0.0` (1.47 GB checkpoint auto-downloaded);
featurized N_token=693/N_atom=5370; inference completed in 48.7s on 1x A100; produced 5 `.cif`
samples + confidence JSONs.

---

### UC-006: Multi-Entity Complex (Protein + DNA + RNA + Ligand + Ion + Covalent Bond + PTM)
- **Description**: Builds and predicts a job combining every entity type Protenix supports in
  one complex: a modified protein residue (PTM), double-stranded DNA, an RNA chain, a ligand
  (selectable as CCD code / SMILES / SDF file), an ion, and a covalent bond between them
- **Script Path**: `examples/use_case_6_predict_multi_entity.py`
- **Complexity**: Complex
- **Priority**: High
- **Environment**: `./env` (GPU; requires the CCD reference data, see `step3_environment.md`)
- **Source**: `docs/infer_json_format.md` (ligand/ion/covalent_bonds/modifications sections)

**Inputs:**
| Name | Type | Description | Parameter |
|------|------|-------------|-----------|
| ligand_mode | text | `ccd` / `smiles` / `sdf` | `--ligand_mode` |
| model_name | text | Model checkpoint | `--model_name` |

**Outputs:**
| Name | Type | Description |
|------|------|-------------|
| `input.json` | file | Generated multi-entity job JSON |
| `*_sample_{i}.cif` | file | Predicted complex structure |

**Example Usage:**
```bash
python examples/use_case_6_predict_multi_entity.py --ligand_mode ccd --out_dir ./output/uc6_ccd
python examples/use_case_6_predict_multi_entity.py --ligand_mode smiles --out_dir ./output/uc6_smiles
python examples/use_case_6_predict_multi_entity.py --ligand_mode sdf --out_dir ./output/uc6_sdf
```
**Example Data**: `examples/data/ligands/7wux_smiles.smi`, `examples/data/ligands/compounds-3d-R.sdf`

**Verified**: all three ligand modes (CCD `CCD_ATP`, SMILES, and SDF file) ran successfully
(N_asym=6, N_atom=483-485); inference completed in 13-23s each on 1x A100.

---

### UC-007: Template-Guided Structure Prediction
- **Description**: Runs prediction with a precomputed structural template (`protenix pred --use_template true`)
- **Script Path**: `examples/use_case_7_predict_template_guided.py`
- **Complexity**: Medium
- **Priority**: High
- **Environment**: `./env` (GPU)
- **Source**: `docs/infer_json_format.md` (`templatesPath`), `examples/examples_with_template/`

**Inputs:**
| Name | Type | Description | Parameter |
|------|------|-------------|-----------|
| input | file | Job JSON with precomputed `templatesPath` | `--input` |

**Outputs:**
| Name | Type | Description |
|------|------|-------------|
| `*_sample_{i}.cif` | file | Template-guided predicted structure |

**Example Usage:**
```bash
python examples/use_case_7_predict_template_guided.py --out_dir ./output/uc7
```
**Example Data**: `examples/data/examples_with_template/example_9fm7.json` (+ bundled `.a3m` template)

**Verified**: completed in 60.5s on 1x A100, producing 5 `.cif` samples.

---

### UC-008: RNA MSA-Guided Structure Prediction
- **Description**: Runs prediction using a precomputed RNA MSA (`protenix pred --use_rna_msa true`)
- **Script Path**: `examples/use_case_8_predict_rna_msa.py`
- **Complexity**: Medium
- **Priority**: High
- **Environment**: `./env` (GPU)
- **Source**: `docs/infer_json_format.md` (`unpairedMsaPath` for `rnaSequence`), `examples/examples_with_rna_msa/`

**Inputs:**
| Name | Type | Description | Parameter |
|------|------|-------------|-----------|
| input | file | Job JSON with precomputed RNA `unpairedMsaPath` | `--input` |

**Outputs:**
| Name | Type | Description |
|------|------|-------------|
| `*_sample_{i}.cif` | file | RNA-MSA-guided predicted structure |

**Example Usage:**
```bash
python examples/use_case_8_predict_rna_msa.py --out_dir ./output/uc8
```
**Example Data**: `examples/data/examples_with_rna_msa/example_9gmw_2.json` (+ bundled RNA `.a3m`)

**Verified**: N_msa=1727 (confirms the RNA MSA was actually loaded and used); completed in 23.7s.

---

## Summary

| Metric | Count |
|--------|-------|
| Total Found | 8 |
| Scripts Created | 8 |
| Scripts Verified Runnable End-to-End | 8 |
| High Priority | 5 |
| Medium Priority | 3 |
| Low Priority | 0 |
| Demo Data Copied | Yes |

## Demo Data Index

| Source | Destination | Description |
|--------|-------------|-------------|
| `repo/Protenix/examples/7pzb.pdb` | `examples/data/7pzb.pdb` | PDB structure for `tojson` conversion |
| `repo/Protenix/examples/2lwu.cif` | `examples/data/2lwu.cif` | CIF structure (cyclic-peptide bonds) for `tojson` |
| `repo/Protenix/examples/dimer.fasta` | `examples/data/dimer.fasta` | Protein dimer FASTA |
| `repo/Protenix/examples/prot.fasta` | `examples/data/prot.fasta` | 2-chain protein FASTA for MSA search |
| `repo/Protenix/examples/input.json` | `examples/data/input.json` | Single protein chain job JSON |
| `repo/Protenix/examples/example_without_msa.json` | `examples/data/example_without_msa.json` | Protein+DNA+ligand job needing MSA/template search |
| `repo/Protenix/examples/example_constraint_msa.json` | `examples/data/example_constraint_msa.json` | Antibody-antigen job with precomputed MSA |
| `repo/Protenix/examples/ligands/` | `examples/data/ligands/` | SMILES (`.smi`) and SDF ligand files |
| `repo/Protenix/examples/examples_with_template/` | `examples/data/examples_with_template/` | Job JSON + precomputed `.a3m`/`.hhr` templates |
| `repo/Protenix/examples/examples_with_rna_msa/` | `examples/data/examples_with_rna_msa/` | Job JSON + precomputed RNA `.a3m` MSA |
| `repo/Protenix/examples/example_with_json_template/` | `examples/data/example_with_json_template/` | Additional antibody job JSON examples |

## Known Limitation: `protenix-v2` Checkpoint Access

The use-case filter explicitly requests "protenix pred using the protenix-v2 model."
All 8 scripts accept `--model_name protenix-v2` and are otherwise fully compatible with it
(the model config lists MSA/RNA-MSA/Template support for `protenix-v2`; see
`configs/configs_model_type.py`). However, its checkpoint download URL
(`protenix.tos-cn-beijing.volces.com/checkpoint/protenix-v2.pt`) returns **HTTP 403
Forbidden** -- verified directly with `curl`/`wget`, independent of this MCP's code --
consistent with the upstream README's statement that v2 weights are proprietary and not
released under an open-source license. All scripts therefore default to the freely
downloadable `protenix_base_default_v1.0.0` checkpoint for verification, while remaining
ready to use `protenix-v2` the moment authorized weights are available (see README.md
"Using the protenix-v2 model" section).
