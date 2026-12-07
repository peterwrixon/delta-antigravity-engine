"""Deterministic seeded rebuild & SHA-256 model_run_manifest.json reproducibility test."""

from __future__ import annotations

import json
from pathlib import Path

from delta_engine.exporter import export_locked_outputs
from delta_engine.fiscal_reconciler import run_full_delta_pipeline
from delta_engine.schemas import load_config_bundle


def test_deterministic_seeded_rebuild_matches_sha256_manifest(tmp_path: Path) -> None:
    cfg = load_config_bundle()

    dir_a = tmp_path / "run_a"
    dir_b = tmp_path / "run_b"

    res_a = run_full_delta_pipeline(cfg, fast_mode=True)
    manifest_a = export_locked_outputs(cfg, res_a, dir_a)

    res_b = run_full_delta_pipeline(cfg, fast_mode=True)
    manifest_b = export_locked_outputs(cfg, res_b, dir_b)

    bytes_a = manifest_a.read_bytes()
    bytes_b = manifest_b.read_bytes()
    assert bytes_a == bytes_b, "Manifest JSON differed between identical deterministic runs!"

    data_a = json.loads(bytes_a.decode("utf-8"))
    assert len(data_a["output_sha256"]) >= 18
    assert len(data_a["input_sha256"]) == 4
    assert len(data_a["source_sha256"]) >= 9

    for fname in data_a["output_sha256"]:
        assert (dir_a / fname).read_bytes() == (dir_b / fname).read_bytes(), f"Output file {fname} was non-deterministic!"
