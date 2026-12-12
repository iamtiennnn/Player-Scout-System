import hashlib
import json

import numpy as np
import pytest

from system_app.import_bundle import import_bundle
from system_app.repository import DataContractError, PlayerRepository


def model_sources(tmp_path, repository):
    source = tmp_path / "source"
    data = source / "data"
    artifacts = source / "artifacts"
    data.mkdir(parents=True)
    artifacts.mkdir()
    frame = repository.players
    profiles = json.loads(json.dumps(repository._profiles))
    for cluster_id, profile in profiles.items():
        profile["name"] = f"Trained style {cluster_id}"
        frame.loc[frame["style_cluster"] == int(cluster_id), "style_label"] = profile["name"]
    frame.loc[0, "team"] = None
    frame.to_parquet(data / "players_clustered.parquet", index=False)
    np.save(data / "style_matrix.npy", repository._matrix, allow_pickle=False)
    (artifacts / "cluster_profiles.json").write_text(
        json.dumps(profiles, ensure_ascii=False), encoding="utf-8"
    )
    return (
        data / "players_clustered.parquet",
        data / "style_matrix.npy",
        artifacts / "cluster_profiles.json",
    )


def test_import_preserves_input_bytes_and_records_manifest(tmp_path, repository):
    sources = model_sources(tmp_path, repository)
    root = tmp_path / "installed"
    imported = import_bundle(*sources, root)
    loaded = PlayerRepository.load(root)
    assert len(loaded) == len(repository)
    assert not loaded.is_demo
    assert imported.metadata_fills["team"] == 1
    assert loaded.get_player("demo-0000")["team"] == "Không rõ CLB"
    manifest = json.loads((root / "bundle_info.json").read_text(encoding="utf-8"))
    for source, relative in zip(sources, manifest["files_sha256"], strict=True):
        assert (root / relative).read_bytes() == source.read_bytes()
        assert manifest["files_sha256"][relative] == hashlib.sha256(source.read_bytes()).hexdigest()


def test_invalid_new_profile_cannot_overwrite_working_bundle(tmp_path, repository):
    sources = model_sources(tmp_path, repository)
    root = tmp_path / "installed"
    import_bundle(*sources, root)
    before = (root / "bundle_info.json").read_bytes()
    sources[2].write_text("{}", encoding="utf-8")
    with pytest.raises(DataContractError):
        import_bundle(*sources, root, overwrite=True)
    assert (root / "bundle_info.json").read_bytes() == before
    assert len(PlayerRepository.load(root)) == len(repository)


def test_existing_bundle_requires_explicit_overwrite(tmp_path, repository):
    sources = model_sources(tmp_path, repository)
    root = tmp_path / "installed"
    import_bundle(*sources, root)
    with pytest.raises(DataContractError, match="overwrite"):
        import_bundle(*sources, root)
