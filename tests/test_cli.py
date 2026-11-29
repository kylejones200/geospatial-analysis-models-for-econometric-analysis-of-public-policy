"""End-to-end CLI runs on the synthetic grid, with the CES download mocked."""

from __future__ import annotations

import logging

from geopolicy import cli, data


def test_cli_run_logs_results_and_writes_maps(data_dir, tmp_path, caplog):
    caplog.set_level(logging.INFO)
    figures = tmp_path / "figures"
    output_log = tmp_path / "logs" / "output.log"
    args = ["--data-dir", str(data_dir), "--figure-dir", str(figures), "--top-n", "3"]
    assert cli.main([*args, "--output-log", str(output_log)]) == 0
    text = output_log.read_text(encoding="utf-8")
    assert "tracts: 36; tracts missing a score input: 0" in text
    assert "Moran's I (PM2.5): " in text
    assert "Top tracts for fleet-EV community impact:" in text
    assert text == "".join(f"{record.getMessage()}\n" for record in caplog.records)
    for name in ("population_density.png", "pollution_levels.png", "priority_areas.png"):
        assert (figures / name).stat().st_size > 0


def test_cli_fetch_rebuilds_layers(tmp_path, synthetic_ces, caplog, monkeypatch):
    caplog.set_level(logging.INFO)
    monkeypatch.setattr(data, "read_ces_shapefile", lambda cache_dir: synthetic_ces)
    out = tmp_path / "data"
    args = ["fetch", "--data-dir", str(out), "--output-log", str(tmp_path / "o.log")]
    assert cli.main(args) == 0
    assert "wrote 36 San Diego tracts" in caplog.text
    assert data.has_all_layers(out)


def test_cli_run_fetches_when_layers_are_missing(tmp_path, synthetic_ces, monkeypatch):
    monkeypatch.setattr(data, "read_ces_shapefile", lambda cache_dir: synthetic_ces)
    args = ["--data-dir", str(tmp_path / "data"), "--no-figures"]
    assert cli.main([*args, "--output-log", str(tmp_path / "o.log")]) == 0
    assert "Moran's I (PM2.5): " in (tmp_path / "o.log").read_text(encoding="utf-8")
