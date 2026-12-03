"""MCP server for Protenix.

Exposes the eight verified use cases of Protenix, an open-source reproduction
of AlphaFold3 for biomolecular structure prediction, each in a synchronous
form (blocks until the script exits) and a ``submit_*`` form that returns a
job id, plus the usual job management tools.

Every tool shells out to the matching ``scripts/use_case_*.py``, which in turn
drives the ``protenix`` CLI from this MCP's own conda env
(``env/bin/protenix``, resolved in ``scripts/lib/common.py``). Tool defaults
mirror each script's ``DEFAULT_CONFIG``, which is also what
``configs/use_case_<N>_config.json`` holds; the ``--config`` flag is
deliberately not exposed, because the tools always pass their parameters
explicitly and an explicit flag outranks a config file, so a config file
passed here would be silently ignored for most keys.

Use cases 2, 3 and 4 require outbound network access (hosted MMseqs2 MSA
server, and for 3/4 an auto-downloaded template / RNA search database).

Upstream: https://github.com/bytedance/Protenix
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Literal, Optional

from fastmcp import FastMCP

SCRIPT_DIR = Path(__file__).resolve().parent
MCP_ROOT = SCRIPT_DIR.parent
SCRIPTS_DIR = MCP_ROOT / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))
sys.path.insert(0, str(SCRIPTS_DIR))

from jobs.manager import job_manager  # noqa: E402

try:
    from loguru import logger
except ImportError:  # pragma: no cover
    import logging

    logger = logging.getLogger(__name__)

logger.info(f"Protenix MCP server starting (scripts={SCRIPTS_DIR})")

mcp = FastMCP("Protenix")

MsaServerMode = Literal["protenix", "colabfold"]
Dtype = Literal["bf16", "fp32"]
LigandMode = Literal["ccd", "smiles", "sdf"]
JobState = Literal["pending", "running", "completed", "failed", "cancelled"]

# The directory is named protenix_v2, but the protenix-v2 checkpoint is gated:
# its auto-download URL returns HTTP 403. Every script therefore defaults to
# protenix_base_default_v1.0.0, the 1.4 GB checkpoint present under
# protenix_data/checkpoint/.
DEFAULT_MODEL_NAME = "protenix_base_default_v1.0.0"

# Measured on this host (2x A100-PCIE-40GB): PDB -> JSON conversion ~10 s, a
# basic no-MSA prediction of the bundled demo input ~63 s. The ceiling is set
# well above those so that larger complexes, extra seeds, a first-run
# checkpoint download, and the hosted MSA / template searches of use cases 2-4
# still complete synchronously; anything slower belongs on the submit_* path.
SYNC_TIMEOUT = 1800.0


# ==============================================================================
# Job management
# ==============================================================================

@mcp.tool()
def get_job_status(job_id: str) -> dict:
    """Get the status of a submitted job.

    Args:
        job_id: Job ID returned by a submit_* tool.
    """
    return job_manager.get_job_status(job_id)


@mcp.tool()
def get_job_result(job_id: str) -> dict:
    """Get the result of a finished job.

    Args:
        job_id: Job ID of a completed job.
    """
    return job_manager.get_job_result(job_id)


@mcp.tool()
def get_job_log(job_id: str, tail: int = 50) -> dict:
    """Get the tail of a job's log.

    Args:
        job_id: Job ID to inspect.
        tail: Number of trailing lines to return (0 for the whole log).
    """
    return job_manager.get_job_log(job_id, tail=tail)


@mcp.tool()
def cancel_job(job_id: str) -> dict:
    """Request cancellation of a running job.

    Args:
        job_id: Job ID to cancel.
    """
    return job_manager.cancel_job(job_id)


@mcp.tool()
def list_jobs(status: Optional[JobState] = None) -> dict:
    """List submitted jobs, most recent first.

    Args:
        status: Optional filter: pending, running, completed, failed, cancelled.
    """
    return job_manager.list_jobs(status=status)


# ==============================================================================
# Synchronous tools
# ==============================================================================

@mcp.tool()
def convert_structure_to_json(
    input_file: Optional[str] = None,
    out_dir: str = "./output/uc1_tojson",
    altloc: str = "first",
    assembly_id: Optional[str] = None,
    include_discont_poly_poly_bonds: bool = False,
) -> dict:
    """Convert a PDB/CIF structure file into a Protenix input job JSON.

    Runs `protenix json`. CPU only, a few seconds for a single structure.
    The resulting JSON is what every predict_* tool consumes.

    Args:
        input_file: PDB/CIF file, or a directory of them. Defaults to the
            bundled examples/data/7pzb.pdb.
        out_dir: Directory to write the converted JSON(s) to. Relative paths
            resolve against the MCP root.
        altloc: Alternate-location indicator to keep: "first" or a specific
            letter (e.g. "A").
        assembly_id: Biological assembly ID to expand. Unset keeps the
            asymmetric unit as deposited.
        include_discont_poly_poly_bonds: Keep discontinuous polymer-polymer
            bonds instead of dropping them.
    """
    return job_manager.run_sync(
        "use_case_1_tojson_convert.py",
        {"input": input_file, "out_dir": out_dir, "altloc": altloc,
         "assembly_id": assembly_id,
         "include_discont_poly_poly_bonds": include_discont_poly_poly_bonds},
        timeout_seconds=SYNC_TIMEOUT,
    )


@mcp.tool()
def search_protein_msa(
    input_file: Optional[str] = None,
    out_dir: str = "./output/uc2_msa",
    msa_server_mode: MsaServerMode = "protenix",
) -> dict:
    """Search a hosted MMseqs2 server for protein MSAs and write .a3m files.

    Runs `protenix msa`. REQUIRES OUTBOUND NETWORK ACCESS; no local database is
    needed. Runtime is dominated by the remote server's queue, so for anything
    beyond a single short chain prefer submit_protein_msa_search.

    Args:
        input_file: Protein FASTA, or a Protenix job JSON. Defaults to the
            bundled examples/data/prot.fasta.
        out_dir: Directory to write the MSA results to. Relative paths resolve
            against the MCP root.
        msa_server_mode: Hosted MSA backend: "protenix" or "colabfold".
    """
    return job_manager.run_sync(
        "use_case_2_msa_search.py",
        {"input": input_file, "out_dir": out_dir, "msa_server_mode": msa_server_mode},
        timeout_seconds=SYNC_TIMEOUT,
    )


@mcp.tool()
def search_msa_and_templates(
    input_file: Optional[str] = None,
    out_dir: str = "./output/uc3_msatemplate",
    msa_server_mode: MsaServerMode = "protenix",
    seqres_database_path: Optional[str] = None,
) -> dict:
    """Run protein MSA search followed by structural template search.

    Runs `protenix mt`, writing an augmented job JSON with `templatesPath` set,
    ready for predict_structure_with_templates.

    REQUIRES OUTBOUND NETWORK ACCESS. On the first run, and unless
    `seqres_database_path` points at an existing copy, this downloads the
    PDB-seqres template database (a few hundred MB) into
    $PROTENIX_ROOT_DIR/search_database; that first call can exceed the
    synchronous timeout, so prefer submit_msa_and_template_search for it.

    Args:
        input_file: Job JSON to add MSA + template information to. Defaults to
            the bundled examples/data/example_without_msa.json.
        out_dir: Directory to write search results and the updated job JSON to.
            The input is copied here first so the CLI's "-update-msa" /
            "-final-updated" JSONs do not pollute the source directory.
        msa_server_mode: Hosted MSA backend: "protenix" or "colabfold".
        seqres_database_path: Path to an already-downloaded pdb_seqres FASTA.
            Set it to skip the auto-download.
    """
    return job_manager.run_sync(
        "use_case_3_msa_template_search.py",
        {"input": input_file, "out_dir": out_dir, "msa_server_mode": msa_server_mode,
         "seqres_database_path": seqres_database_path},
        timeout_seconds=SYNC_TIMEOUT,
    )


@mcp.tool()
def preprocess_inputs_full(
    input_file: Optional[str] = None,
    out_dir: str = "./output/uc4_prep",
    msa_server_mode: MsaServerMode = "protenix",
    force_fresh_rna_search: bool = False,
) -> dict:
    """Run full input preprocessing: protein MSA + template + RNA MSA search.

    Runs `protenix prep`, writing a fully preprocessed job JSON.

    REQUIRES OUTBOUND NETWORK ACCESS. Do not set `force_fresh_rna_search` here:
    it strips the precomputed RNA MSA path and triggers an auto-download of the
    NT-RNA, Rfam and RNAcentral databases (tens of GB), which cannot finish
    inside the synchronous timeout -- use submit_full_preprocessing for that.

    Args:
        input_file: Job JSON to fully preprocess. Defaults to the bundled
            examples/data/examples_with_rna_msa/example_9gmw_2.json, whose RNA
            chain already carries a precomputed MSA.
        out_dir: Directory to write search results and the preprocessed job
            JSON to. The input is copied here first so the CLI's generated
            JSONs do not pollute the source directory.
        msa_server_mode: Hosted MSA backend: "protenix" or "colabfold".
        force_fresh_rna_search: Strip precomputed RNA MSA paths and search them
            from scratch. Downloads tens of GB of databases on first use.
    """
    return job_manager.run_sync(
        "use_case_4_full_preprocessing_prep.py",
        {"input": input_file, "out_dir": out_dir, "msa_server_mode": msa_server_mode,
         "force_fresh_rna_search": force_fresh_rna_search},
        timeout_seconds=SYNC_TIMEOUT,
    )


@mcp.tool()
def predict_structure(
    input_file: Optional[str] = None,
    out_dir: str = "./output/uc5_predict",
    model_name: str = DEFAULT_MODEL_NAME,
    seeds: str = "101",
    use_msa: bool = False,
    dtype: Dtype = "bf16",
) -> dict:
    """Predict a biomolecular structure from a Protenix job JSON (GPU).

    Runs `protenix pred`, producing one CIF structure and one
    summary-confidence JSON per sample per seed.

    MSA search is off by default, so the call runs offline; predictions without
    an MSA have markedly lower confidence (the bundled demo input scores around
    pLDDT 34). Set use_msa=True, or feed a job JSON preprocessed by
    search_protein_msa / search_msa_and_templates, for a meaningful prediction.

    model_name defaults to protenix_base_default_v1.0.0, the checkpoint
    installed with this MCP. "protenix-v2" is accepted but requires authorized
    weights placed at $PROTENIX_ROOT_DIR/checkpoint/protenix-v2.pt: its
    auto-download returns HTTP 403 because the checkpoint is gated.

    Args:
        input_file: Protenix job JSON. Defaults to the bundled
            examples/data/input.json.
        out_dir: Directory to write prediction outputs to.
        model_name: Model checkpoint name.
        seeds: Comma-separated random seeds, e.g. "101" or "101,102".
        use_msa: Enable the hosted MSA search (requires outbound network).
        dtype: Inference dtype: "bf16" or "fp32".
    """
    return job_manager.run_sync(
        "use_case_5_predict_basic.py",
        {"input": input_file, "out_dir": out_dir, "model_name": model_name,
         "seeds": seeds, "use_msa": use_msa, "dtype": dtype},
        timeout_seconds=SYNC_TIMEOUT,
    )


@mcp.tool()
def predict_multi_entity_complex(
    ligand_mode: LigandMode = "ccd",
    out_dir: str = "./output/uc6_multi_entity",
    model_name: str = DEFAULT_MODEL_NAME,
    use_msa: bool = False,
) -> dict:
    """Build and predict a protein + DNA + RNA + ligand + ion complex (GPU).

    Generates a demonstration job JSON exercising the breadth of the Protenix
    input schema -- a protein chain with a PTM, two DNA strands, an RNA strand,
    a ligand, a magnesium ion, and a covalent bond between ligand and ion --
    then runs `protenix pred` on it. Takes no input file; the job is
    constructed by the script.

    Requires the CCD reference data (common.tar.gz) extracted under
    $PROTENIX_ROOT_DIR/common.

    model_name defaults to protenix_base_default_v1.0.0. "protenix-v2" is
    accepted but requires authorized weights at
    $PROTENIX_ROOT_DIR/checkpoint/protenix-v2.pt (gated; auto-download returns
    HTTP 403).

    Args:
        ligand_mode: How the ligand is specified: "ccd" (CCD_ATP), "smiles"
            (read from examples/data/ligands/7wux_smiles.smi), or "sdf"
            (examples/data/ligands/compounds-3d-R.sdf).
        out_dir: Directory to write the generated job JSON and the prediction
            outputs to.
        model_name: Model checkpoint name.
        use_msa: Enable the hosted MSA search (requires outbound network).
    """
    return job_manager.run_sync(
        "use_case_6_predict_multi_entity.py",
        {"ligand_mode": ligand_mode, "out_dir": out_dir, "model_name": model_name,
         "use_msa": use_msa},
        timeout_seconds=SYNC_TIMEOUT,
    )


@mcp.tool()
def predict_structure_with_templates(
    input_file: Optional[str] = None,
    out_dir: str = "./output/uc7_template",
    model_name: str = DEFAULT_MODEL_NAME,
) -> dict:
    """Predict a structure guided by precomputed structural templates (GPU).

    Runs `protenix pred --use_template true` on a job JSON that already carries
    `pairedMsaPath` / `unpairedMsaPath` / `templatesPath` entries, typically
    produced by search_msa_and_templates, so no fresh search is triggered and
    the call runs offline.

    model_name defaults to protenix_base_default_v1.0.0. "protenix-v2" is
    accepted but requires authorized weights at
    $PROTENIX_ROOT_DIR/checkpoint/protenix-v2.pt (gated; auto-download returns
    HTTP 403).

    Args:
        input_file: Job JSON with precomputed templatesPath entries. Defaults
            to the bundled
            examples/data/examples_with_template/example_9fm7.json.
        out_dir: Directory to write prediction outputs to.
        model_name: Model checkpoint name.
    """
    return job_manager.run_sync(
        "use_case_7_predict_template_guided.py",
        {"input": input_file, "out_dir": out_dir, "model_name": model_name},
        timeout_seconds=SYNC_TIMEOUT,
    )


@mcp.tool()
def predict_structure_with_rna_msa(
    input_file: Optional[str] = None,
    out_dir: str = "./output/uc8_rna_msa",
    model_name: str = DEFAULT_MODEL_NAME,
) -> dict:
    """Predict a structure guided by a precomputed RNA MSA (GPU).

    Runs `protenix pred --use_rna_msa true` on a job JSON whose RNA chain
    already carries an `unpairedMsaPath`, typically produced by
    preprocess_inputs_full, so the multi-GB RNA database search is not
    triggered and the call runs offline.

    model_name defaults to protenix_base_default_v1.0.0. "protenix-v2" is
    accepted but requires authorized weights at
    $PROTENIX_ROOT_DIR/checkpoint/protenix-v2.pt (gated; auto-download returns
    HTTP 403).

    Args:
        input_file: Job JSON with a precomputed RNA unpairedMsaPath. Defaults
            to the bundled
            examples/data/examples_with_rna_msa/example_9gmw_2.json.
        out_dir: Directory to write prediction outputs to.
        model_name: Model checkpoint name.
    """
    return job_manager.run_sync(
        "use_case_8_predict_rna_msa.py",
        {"input": input_file, "out_dir": out_dir, "model_name": model_name},
        timeout_seconds=SYNC_TIMEOUT,
    )


# ==============================================================================
# Asynchronous (submit) tools
# ==============================================================================

@mcp.tool()
def submit_structure_to_json_conversion(
    input_file: Optional[str] = None,
    out_dir: str = "./output/uc1_tojson",
    altloc: str = "first",
    assembly_id: Optional[str] = None,
    include_discont_poly_poly_bonds: bool = False,
    job_name: Optional[str] = None,
) -> dict:
    """Submit PDB/CIF to Protenix-JSON conversion as a background job.

    Args:
        input_file: PDB/CIF file, or a directory of them. Defaults to the
            bundled examples/data/7pzb.pdb.
        out_dir: Directory to write the converted JSON(s) to.
        altloc: Alternate-location indicator to keep: "first" or a letter.
        assembly_id: Biological assembly ID to expand.
        include_discont_poly_poly_bonds: Keep discontinuous polymer bonds.
        job_name: Optional label for the job.
    """
    return job_manager.submit_job(
        "use_case_1_tojson_convert.py",
        {"input": input_file, "out_dir": out_dir, "altloc": altloc,
         "assembly_id": assembly_id,
         "include_discont_poly_poly_bonds": include_discont_poly_poly_bonds},
        job_name,
    )


@mcp.tool()
def submit_protein_msa_search(
    input_file: Optional[str] = None,
    out_dir: str = "./output/uc2_msa",
    msa_server_mode: MsaServerMode = "protenix",
    job_name: Optional[str] = None,
) -> dict:
    """Submit a hosted protein MSA search as a background job.

    Requires outbound network access. Preferred over search_protein_msa for
    multi-chain inputs, since the remote server's queue time is unbounded.

    Args:
        input_file: Protein FASTA, or a Protenix job JSON. Defaults to the
            bundled examples/data/prot.fasta.
        out_dir: Directory to write the MSA results to.
        msa_server_mode: Hosted MSA backend: "protenix" or "colabfold".
        job_name: Optional label for the job.
    """
    return job_manager.submit_job(
        "use_case_2_msa_search.py",
        {"input": input_file, "out_dir": out_dir, "msa_server_mode": msa_server_mode},
        job_name,
    )


@mcp.tool()
def submit_msa_and_template_search(
    input_file: Optional[str] = None,
    out_dir: str = "./output/uc3_msatemplate",
    msa_server_mode: MsaServerMode = "protenix",
    seqres_database_path: Optional[str] = None,
    job_name: Optional[str] = None,
) -> dict:
    """Submit MSA + structural template search as a background job.

    Requires outbound network access, and on first use downloads the PDB-seqres
    template database (a few hundred MB). Use this rather than
    search_msa_and_templates for that first run.

    Args:
        input_file: Job JSON to add MSA + template information to. Defaults to
            the bundled examples/data/example_without_msa.json.
        out_dir: Directory to write search results and the updated job JSON to.
        msa_server_mode: Hosted MSA backend: "protenix" or "colabfold".
        seqres_database_path: Path to an already-downloaded pdb_seqres FASTA.
        job_name: Optional label for the job.
    """
    return job_manager.submit_job(
        "use_case_3_msa_template_search.py",
        {"input": input_file, "out_dir": out_dir, "msa_server_mode": msa_server_mode,
         "seqres_database_path": seqres_database_path},
        job_name,
    )


@mcp.tool()
def submit_full_preprocessing(
    input_file: Optional[str] = None,
    out_dir: str = "./output/uc4_prep",
    msa_server_mode: MsaServerMode = "protenix",
    force_fresh_rna_search: bool = False,
    job_name: Optional[str] = None,
) -> dict:
    """Submit full preprocessing (protein MSA + template + RNA MSA) as a job.

    Requires outbound network access. This is the only path on which
    `force_fresh_rna_search` should be set: it downloads the NT-RNA, Rfam and
    RNAcentral databases (tens of GB) on first use and can run for hours.

    Args:
        input_file: Job JSON to fully preprocess. Defaults to the bundled
            examples/data/examples_with_rna_msa/example_9gmw_2.json.
        out_dir: Directory to write search results and the preprocessed job
            JSON to.
        msa_server_mode: Hosted MSA backend: "protenix" or "colabfold".
        force_fresh_rna_search: Strip precomputed RNA MSA paths and search from
            scratch. Downloads tens of GB of databases on first use.
        job_name: Optional label for the job.
    """
    return job_manager.submit_job(
        "use_case_4_full_preprocessing_prep.py",
        {"input": input_file, "out_dir": out_dir, "msa_server_mode": msa_server_mode,
         "force_fresh_rna_search": force_fresh_rna_search},
        job_name,
    )


@mcp.tool()
def submit_structure_prediction(
    input_file: Optional[str] = None,
    out_dir: str = "./output/uc5_predict",
    model_name: str = DEFAULT_MODEL_NAME,
    seeds: str = "101",
    use_msa: bool = False,
    dtype: Dtype = "bf16",
    job_name: Optional[str] = None,
) -> dict:
    """Submit a biomolecular structure prediction as a background GPU job.

    model_name defaults to protenix_base_default_v1.0.0. "protenix-v2" is
    accepted but requires authorized weights at
    $PROTENIX_ROOT_DIR/checkpoint/protenix-v2.pt (gated; auto-download returns
    HTTP 403).

    Args:
        input_file: Protenix job JSON. Defaults to the bundled
            examples/data/input.json.
        out_dir: Directory to write prediction outputs to.
        model_name: Model checkpoint name.
        seeds: Comma-separated random seeds, e.g. "101" or "101,102".
        use_msa: Enable the hosted MSA search (requires outbound network).
        dtype: Inference dtype: "bf16" or "fp32".
        job_name: Optional label for the job.
    """
    return job_manager.submit_job(
        "use_case_5_predict_basic.py",
        {"input": input_file, "out_dir": out_dir, "model_name": model_name,
         "seeds": seeds, "use_msa": use_msa, "dtype": dtype},
        job_name,
    )


@mcp.tool()
def submit_multi_entity_complex_prediction(
    ligand_mode: LigandMode = "ccd",
    out_dir: str = "./output/uc6_multi_entity",
    model_name: str = DEFAULT_MODEL_NAME,
    use_msa: bool = False,
    job_name: Optional[str] = None,
) -> dict:
    """Submit the multi-entity complex prediction as a background GPU job.

    Builds the protein + DNA + RNA + ligand + ion demonstration job JSON (see
    predict_multi_entity_complex) and predicts it.

    Args:
        ligand_mode: How the ligand is specified: "ccd", "smiles", or "sdf".
        out_dir: Directory to write the generated job JSON and the prediction
            outputs to.
        model_name: Model checkpoint name.
        use_msa: Enable the hosted MSA search (requires outbound network).
        job_name: Optional label for the job.
    """
    return job_manager.submit_job(
        "use_case_6_predict_multi_entity.py",
        {"ligand_mode": ligand_mode, "out_dir": out_dir, "model_name": model_name,
         "use_msa": use_msa},
        job_name,
    )


@mcp.tool()
def submit_template_guided_prediction(
    input_file: Optional[str] = None,
    out_dir: str = "./output/uc7_template",
    model_name: str = DEFAULT_MODEL_NAME,
    job_name: Optional[str] = None,
) -> dict:
    """Submit a template-guided structure prediction as a background GPU job.

    Expects a job JSON that already carries precomputed templatesPath entries.

    Args:
        input_file: Job JSON with precomputed templatesPath entries. Defaults
            to the bundled
            examples/data/examples_with_template/example_9fm7.json.
        out_dir: Directory to write prediction outputs to.
        model_name: Model checkpoint name.
        job_name: Optional label for the job.
    """
    return job_manager.submit_job(
        "use_case_7_predict_template_guided.py",
        {"input": input_file, "out_dir": out_dir, "model_name": model_name},
        job_name,
    )


@mcp.tool()
def submit_rna_msa_guided_prediction(
    input_file: Optional[str] = None,
    out_dir: str = "./output/uc8_rna_msa",
    model_name: str = DEFAULT_MODEL_NAME,
    job_name: Optional[str] = None,
) -> dict:
    """Submit an RNA MSA-guided structure prediction as a background GPU job.

    Expects a job JSON whose RNA chain already carries an unpairedMsaPath.

    Args:
        input_file: Job JSON with a precomputed RNA unpairedMsaPath. Defaults
            to the bundled
            examples/data/examples_with_rna_msa/example_9gmw_2.json.
        out_dir: Directory to write prediction outputs to.
        model_name: Model checkpoint name.
        job_name: Optional label for the job.
    """
    return job_manager.submit_job(
        "use_case_8_predict_rna_msa.py",
        {"input": input_file, "out_dir": out_dir, "model_name": model_name},
        job_name,
    )


if __name__ == "__main__":
    mcp.run()
