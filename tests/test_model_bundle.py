"""Integration checks against the actual Team Model bundle shipped with the app."""

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
from streamlit.testing.v1 import AppTest

import system_app.app as app_module
from system_app.matcher import PlayerMatcher
from system_app.repository import PlayerRepository
from system_app.schema import FEATURE_COLUMNS

ROOT = Path(__file__).resolve().parents[1]


def test_actual_model_bundle_preserves_input_bytes_and_matches_profiles():
    manifest = json.loads((ROOT / "bundle_info.json").read_text(encoding="utf-8"))
    repository = PlayerRepository.load(ROOT)
    assert not repository.is_demo
    assert len(repository) == manifest["players"]
    assert repository.cluster_count == manifest["clusters"]
    for relative, expected in manifest["files_sha256"].items():
        assert hashlib.sha256((ROOT / relative).read_bytes()).hexdigest() == expected
    raw = pd.read_parquet(ROOT / "data/players_clustered.parquet")
    assert repository.metadata_fills["team"] == int(raw["team"].isna().sum())
    np.testing.assert_array_equal(
        repository.players[list(FEATURE_COLUMNS)].to_numpy(), raw[list(FEATURE_COLUMNS)].to_numpy()
    )
    payload = PlayerMatcher(repository).match("209331", top_n=5)
    target = payload["target_player"]
    assert target["name"] == "Mohamed Salah"
    profile = repository.cluster_profile(target["style_cluster"])
    assert target["style_label"] == profile["name"]
    assert payload["total_matched"] == profile["player_count"] - 1
    assert len(payload["results"]) == 5
    assert all(player["style_cluster"] == target["style_cluster"] for player in payload["results"])
    assert "DEMO" not in target["style_label"]


def test_app_defaults_to_model_and_search_uses_trained_clusters(monkeypatch):
    monkeypatch.setenv("SCOUT_ARTIFACT_ROOT", str(ROOT))
    app_module.load_matcher.clear()
    app = AppTest.from_file(str(ROOT / "streamlit_app.py")).run(timeout=30)
    assert not app.exception
    assert not app.error and not app.warning
    assert app.radio(key="data_source").value == "Dữ liệu mô hình"
    app.text_input(key="player_search").set_value("Salah").run(timeout=20)
    assert not app.exception
    assert app.selectbox(key="target_player_id").value == "209331"
    profile = PlayerRepository.load(ROOT).cluster_profile(3)
    assert app.dataframe[0].value["style_label"].eq(profile["name"]).all()
    assert any("Nhóm cha #1" in caption.value for caption in app.caption)
    app.slider(key="filter_top_n").set_value(3).run(timeout=20)
    assert not app.exception
    assert app.selectbox(key="target_player_id").value == "209331"
    assert len(app.dataframe[0].value) == 3
    assert len(app.dataframe[1].value) == 29
