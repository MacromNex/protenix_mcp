# Protenix MCP server image.
#
# Mirrors the verified local setup (see README.md / quick_setup.sh): a single
# conda env with kalign/hmmer (bioconda) + the full Python stack (torch, the
# editable `protenix` package, fastmcp), plus the CCD reference data, the
# default model checkpoint, and the PDB-seqres template database baked in so
# the eight use-case tools run without any first-call download.
FROM condaforge/miniforge3:24.11.3-2

ENV DEBIAN_FRONTEND=noninteractive

WORKDIR /app

# ---------------------------------------------------------------------------
# Conda env (Python 3.11 + kalign2/hmmer for MSA/template/RNA search)
# ---------------------------------------------------------------------------
RUN mamba create -y -p /app/env -c bioconda -c conda-forge python=3.11 kalign2 hmmer pip \
    && mamba clean -afy

# ---------------------------------------------------------------------------
# Protenix upstream source, pinned to the commit verified locally
# ---------------------------------------------------------------------------
ARG PROTENIX_COMMIT=85767b811c40ed46e73a9b39519cf6bfca8701ba
RUN for i in 1 2 3; do \
        git clone https://github.com/bytedance/Protenix.git /app/repo/Protenix && break; \
        echo "clone attempt $i failed, retrying..."; rm -rf /app/repo/Protenix; sleep 5; \
    done \
    && cd /app/repo/Protenix \
    && git checkout "$PROTENIX_COMMIT" \
    && rm -rf .git

# ---------------------------------------------------------------------------
# Python dependencies. torch/vision/audio come from the cu126 wheel index (the
# plain PyPI index has no CUDA build); the rest of requirements.txt is pinned
# by upstream and installs as prebuilt wheels (no compiler needed in this
# image, same as the verified local env). fastmcp is pinned to the version
# verified locally; it resolves its own compatible `mcp` (>=2.3.0,<3).
# ---------------------------------------------------------------------------
RUN /app/env/bin/pip install --no-cache-dir \
        torch==2.7.1 torchvision==0.22.1 torchaudio==2.7.1 \
        --index-url https://download.pytorch.org/whl/cu126 \
    && /app/env/bin/pip install --no-cache-dir -r /app/repo/Protenix/requirements.txt \
    && /app/env/bin/pip install --no-cache-dir -e /app/repo/Protenix --no-deps \
    && /app/env/bin/pip install --no-cache-dir fastmcp==4.2.6 loguru==0.8.0 click==8.5.1 \
    && /app/env/bin/python -m pip check

# ---------------------------------------------------------------------------
# PROTENIX_ROOT_DIR data: CCD reference data, default checkpoint, and the
# PDB-seqres template search database, baked in at the exact paths the code
# checks (see repo/Protenix/configs/configs_data.py and runner/template_search.py)
# so convert/predict/template-search tools never hit a first-run download.
# Checksums are the ones verified against this MCP's local protenix_data/.
# ---------------------------------------------------------------------------
RUN mkdir -p /app/protenix_data/checkpoint /app/protenix_data/search_database \
    && for i in 1 2 3; do \
        wget -c -O /app/protenix_data/common.tar.gz \
            https://protenix.tos-cn-beijing.volces.com/common.tar.gz && break; \
        echo "common.tar.gz download attempt $i failed, retrying..."; sleep 5; \
    done \
    && tar -xzf /app/protenix_data/common.tar.gz -C /app/protenix_data \
    && rm /app/protenix_data/common.tar.gz \
    && echo "bb31ae5cf6c8bc669924313077cb4231ee5ffefd3a20118cd14f3ec89f8bb6a5  /app/protenix_data/common/components.cif" | sha256sum -c - \
    && echo "d1cfb71f5993a3ebea7c47877022d7f597bbfbaf86e28a4770e957da6c50cd35  /app/protenix_data/common/components.cif.rdkit_mol.pkl" | sha256sum -c - \
    && echo "7240b17369ccfbbcc86e2d02dc8c9db59f46c32e0420f58889c6c121c60bfef0  /app/protenix_data/common/components.v20240608.cif" | sha256sum -c - \
    && echo "2d6caced2d26c62015115a1d0a50f4106755a300e0c2a2d2b5c101c9038dcbcd  /app/protenix_data/common/components.v20240608.cif.rdkit_mol.pkl" | sha256sum -c - \
    && echo "1ab4af905e75b382eda8dec59917dc3608bee0729e36b9e71baf860bbe86850c  /app/protenix_data/common/clusters-by-entity-40.txt" | sha256sum -c - \
    && echo "a4f3f63ac5d7eebd78b07995cc669b9eccd6f5d8813c9492c9df02868893cf33  /app/protenix_data/common/obsolete_release_date.csv" | sha256sum -c - \
    && echo "2bc08348d0efba438c109bb27be6fa25b611d371c60b8a8da3de387a4a0698ad  /app/protenix_data/common/obsolete_to_successor.json" | sha256sum -c - \
    && echo "8b1ef12ddc01a0d5eb2d388c77ded91aa906eebce7440726c57b6f8d1a3ec142  /app/protenix_data/common/release_date_cache.json" | sha256sum -c - \
    && echo "7f6a70d78c379c1dee4c83def81ad9edf8244bedc2b04f1e339d690c48ceffe8  /app/protenix_data/common/seq_to_pdb_index.json" | sha256sum -c - \
    && for i in 1 2 3; do \
        wget -c -O /app/protenix_data/checkpoint/protenix_base_default_v1.0.0.pt \
            https://protenix.tos-cn-beijing.volces.com/checkpoint/protenix_base_default_v1.0.0.pt && break; \
        echo "checkpoint download attempt $i failed, retrying..."; sleep 5; \
    done \
    && echo "2b7d5a8b30494514fc47fd2271a16260528cdba170ba09cc112fdecd8f85ec04  /app/protenix_data/checkpoint/protenix_base_default_v1.0.0.pt" | sha256sum -c - \
    && for i in 1 2 3; do \
        wget -c -O /app/protenix_data/search_database/pdb_seqres_2022_09_28.fasta \
            https://protenix.tos-cn-beijing.volces.com/search_database/pdb_seqres_2022_09_28.fasta && break; \
        echo "search_database download attempt $i failed, retrying..."; sleep 5; \
    done \
    && echo "1b3bc853322c32f2eea818065b8f569a18d25a52326a8d2c2c3de85752e55fe1  /app/protenix_data/search_database/pdb_seqres_2022_09_28.fasta" | sha256sum -c - \
    && chmod -R a+rX /app/protenix_data

# ---------------------------------------------------------------------------
# C compiler: cuequivariance's fused triangle-multiplicative-update kernel is
# Triton-JIT-compiled at first use (independent of LAYERNORM_TYPE=torch, which
# only bypasses the other, nvcc-dependent fused layernorm kernel). Without a
# C compiler, Triton's CUDA-utils JIT step fails with "Failed to find C
# compiler" and Protenix's own per-sample error handling swallows that into a
# job that reports "completed" with no output files (see
# repo/Protenix/Dockerfile, which installs the same for this reason).
# ---------------------------------------------------------------------------
RUN apt-get update \
    && apt-get install -y --no-install-recommends gcc g++ libc6-dev make \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# ---------------------------------------------------------------------------
# MCP server source
# ---------------------------------------------------------------------------
COPY --chmod=a+rX src/ ./src/
COPY --chmod=a+rX scripts/ ./scripts/
COPY --chmod=a+rX configs/ ./configs/
COPY --chmod=a+rX examples/ ./examples/

# Non-root --user support. Scripts' default out_dir ("./output/...") is
# relative to the cwd (/app), so /app itself must be writable for a new
# top-level dir to be created by an arbitrary UID.
RUN mkdir -p /app/jobs /app/results /app/tmp \
    && chmod a+rwx /app/jobs /app/results /app/tmp /app
ENV HOME=/tmp PYTHONUNBUFFERED=1 MPLCONFIGDIR=/tmp/matplotlib NUMBA_CACHE_DIR=/tmp/numba_cache \
    TORCHINDUCTOR_CACHE_DIR=/tmp/torch_cache PATH=/app/env/bin:$PATH \
    LAYERNORM_TYPE=torch

ENTRYPOINT []
CMD ["/app/env/bin/python", "src/server.py"]
