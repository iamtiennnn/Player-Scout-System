"""Validate and install a complete Team Model handover without changing its bytes."""

from __future__ import annotations

import argparse
import hashlib
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd

from system_app.repository import DataContractError, PlayerRepository
from system_app.schema import ARTIFACT_FILES, FEATURE_COLUMNS


def import_bundle(
    players_path: Path,
    matrix_path: Path,
    profiles_path: Path,
    root: Path,
    *,
    config_path: Path | None = None,
    overwrite: bool = False,
) -> PlayerRepository:
    root = root.resolve()
    if not overwrite and any((root / relative).exists() for relative in ARTIFACT_FILES[:3]):
        raise DataContractError("Bundle đích đã tồn tại; dùng --overwrite hoặc chọn --root mới.")
    if config_path is None and (root / "artifacts/style_config.json").exists():
        raise DataContractError(
            "Đích có style_config.json cũ. Hãy cung cấp --config của cùng lần train "
            "hoặc chọn --root mới."
        )
    sources = dict(zip(ARTIFACT_FILES[:3], (players_path, matrix_path, profiles_path), strict=True))
    content = {relative: path.read_bytes() for relative, path in sources.items()}
    if config_path is not None:
        content["artifacts/style_config.json"] = config_path.read_bytes()
    config = (
        json.loads(content["artifacts/style_config.json"].decode("utf-8-sig"))
        if config_path is not None
        else None
    )
    repository = PlayerRepository(
        pd.read_parquet(io.BytesIO(content[ARTIFACT_FILES[0]])),
        np.load(io.BytesIO(content[ARTIFACT_FILES[1]]), allow_pickle=False),
        json.loads(content[ARTIFACT_FILES[2]].decode("utf-8-sig")),
        config,
    )
    if repository.is_demo:
        raise DataContractError("Đây là bundle Demo, không phải artifact mô hình thật.")
    manifest = {
        "contract_version": "1.0",
        "kind": "model",
        "source": "Team Model handover",
        "players": len(repository),
        "features": len(FEATURE_COLUMNS),
        "clusters": repository.cluster_count,
        "genders": repository.filter_options()["gender"],
        "files_sha256": {
            relative: hashlib.sha256(content[relative]).hexdigest()
            for relative in ARTIFACT_FILES[:3]
        },
    }
    parents = {
        repository.cluster_profile(cluster_id)["parent_cluster"]
        for cluster_id in range(repository.cluster_count)
        if "parent_cluster" in repository.cluster_profile(cluster_id)
    }
    if parents:
        manifest["parent_clusters"] = len(parents)
    content["bundle_info.json"] = (
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    ).encode("utf-8")
    # Stage and validate the complete bundle before replacing any destination file.
    # The app should be stopped while installing; the manifest is installed last.
    root.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".model-import-", dir=root) as temporary:
        stage = Path(temporary)
        for relative, data in content.items():
            path = stage / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        PlayerRepository.load(stage)
        for relative in content:
            destination = root / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            (stage / relative).replace(destination)
    return repository


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--players", type=Path, required=True)
    parser.add_argument("--matrix", type=Path, required=True)
    parser.add_argument("--profiles", type=Path, required=True)
    parser.add_argument("--config", type=Path)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    try:
        repo = import_bundle(
            args.players,
            args.matrix,
            args.profiles,
            args.root,
            config_path=args.config,
            overwrite=args.overwrite,
        )
    except (OSError, ValueError, EOFError) as exc:
        parser.exit(1, f"IMPORT FAILED: {exc}\n")
    print(
        json.dumps(
            {
                "valid": True,
                "root": str(args.root.resolve()),
                "players": len(repo),
                "clusters": repo.cluster_count,
                "metadata_fills": repo.metadata_fills,
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
