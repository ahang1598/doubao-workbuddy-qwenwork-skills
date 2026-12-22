"""Validate the internal video-tool plugin at the ingestion boundary."""

from pathlib import Path
from shutil import copytree

from plugins.app.availability import app_id_groups_required_for_plugin_availability
from plugins.package.marketplace import normalize_and_load_imported_plugin_package
from plugins.package.validation import validate_plugin_dir
from plugins.release.local_executor import requires_local_executor


def test_package_is_valid_for_internal_ingestion(tmp_path: Path) -> None:
    root = copytree(Path(__file__).parents[1], tmp_path / "plugin")

    result = validate_plugin_dir(root)

    assert not result.has_errors(), result.notices


def test_workspace_import_requires_the_sheep_connector(tmp_path: Path) -> None:
    root = copytree(Path(__file__).parents[1], tmp_path / "plugin")

    loaded = normalize_and_load_imported_plugin_package(root)

    assert loaded.plugin_model.publication_policy == "INTERNAL_ONLY"
    assert loaded.package.app_ids == ["connector_openai_video_tool"]
    assert [skill.name for skill in loaded.package.skills] == ["video-understanding"]
    assert not requires_local_executor(loaded.package)
    assert app_id_groups_required_for_plugin_availability(
        app_ids=loaded.package.app_ids,
        app_manifest=loaded.package.app_manifest,
    ) == [["connector_openai_video_tool"]]
