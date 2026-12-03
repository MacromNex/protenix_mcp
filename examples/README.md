# Examples Index

Run any script with the MCP's own conda env interpreter, e.g.:
```bash
../env/bin/python use_case_5_predict_basic.py --out_dir ../output/uc5
```
(or `./env/bin/python examples/use_case_5_predict_basic.py ...` from the MCP root).

See `../reports/step3_use_cases.md` for full details on each use case, and
`../README.md` for environment setup and known limitations (notably `protenix-v2`
checkpoint access).

| Script | Use case |
|--------|----------|
| `use_case_1_tojson_convert.py` | Convert PDB/CIF to a Protenix input JSON |
| `use_case_2_msa_search.py` | Independent protein MSA search |
| `use_case_3_msa_template_search.py` | MSA + template search |
| `use_case_4_full_preprocessing_prep.py` | Full preprocessing (MSA + template + RNA MSA) |
| `use_case_5_predict_basic.py` | Basic structure prediction |
| `use_case_6_predict_multi_entity.py` | Protein+DNA+RNA+ligand+ion+covalent-bond+PTM complex |
| `use_case_7_predict_template_guided.py` | Template-guided prediction |
| `use_case_8_predict_rna_msa.py` | RNA MSA-guided prediction |

`_common.py` is a shared helper module (not a use case itself): it locates the `protenix`
CLI, sets the required environment variables (`PROTENIX_ROOT_DIR`, `LAYERNORM_TYPE`, `PATH`),
and rewrites `./examples/...`-relative paths embedded in copied job JSONs to `data/`.

## `data/` contents

| Path | Description |
|------|-------------|
| `7pzb.pdb`, `2lwu.cif` | Structure files for `tojson` conversion |
| `dimer.fasta`, `prot.fasta` | Protein FASTA files for MSA search |
| `input.json` | Single protein chain job |
| `example_without_msa.json` | Protein+DNA+ligand job needing MSA/template search |
| `example_constraint_msa.json` | Antibody-antigen job with precomputed MSA |
| `ligands/` | SMILES (`.smi`) and SDF ligand files |
| `examples_with_template/` | Job JSON + precomputed `.a3m`/`.hhr` templates |
| `examples_with_rna_msa/` | Job JSON + precomputed RNA `.a3m` MSA |
| `example_with_json_template/` | Additional antibody job JSON examples |

All copied verbatim from the upstream `repo/Protenix/examples/` (Apache 2.0).
