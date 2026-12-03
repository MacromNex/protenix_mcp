# Configs

One JSON file per `scripts/use_case_*.py`, holding its `DEFAULT_CONFIG` values in editable
form. Pass one with `--config`:

```bash
./env/bin/python scripts/use_case_5_predict_basic.py --out_dir ./output/uc5 --config configs/use_case_5_config.json
```

Precedence: an explicit CLI flag (e.g. `--model_name`) overrides the `--config` file, which
overrides the script's hardcoded `DEFAULT_CONFIG`. Keys starting with `_` (e.g.
`_description`, `_source`) are metadata and ignored when loading.

| File | Script |
|------|--------|
| `use_case_1_config.json` | `use_case_1_tojson_convert.py` |
| `use_case_2_config.json` | `use_case_2_msa_search.py` |
| `use_case_3_config.json` | `use_case_3_msa_template_search.py` |
| `use_case_4_config.json` | `use_case_4_full_preprocessing_prep.py` |
| `use_case_5_config.json` | `use_case_5_predict_basic.py` |
| `use_case_6_config.json` | `use_case_6_predict_multi_entity.py` |
| `use_case_7_config.json` | `use_case_7_predict_template_guided.py` |
| `use_case_8_config.json` | `use_case_8_predict_rna_msa.py` |
