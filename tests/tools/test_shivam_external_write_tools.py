from openjarvis.tools.asana_create_task import AsanaCreateTaskTool
from openjarvis.tools.dropbox_upload import DropboxUploadTextFileTool


def test_external_write_tools_require_confirmation():
    assert AsanaCreateTaskTool().spec.requires_confirmation is True
    assert DropboxUploadTextFileTool().spec.requires_confirmation is True


def test_dropbox_upload_rejects_paths_and_unsupported_extensions():
    tool = DropboxUploadTextFileTool()
    assert not tool.execute(filename="../secret.txt", content="x").success
    assert not tool.execute(filename="report.exe", content="x").success
    assert not tool.execute(filename="notes.md", content="x" * 1_000_001).success


def test_asana_task_requires_workspace_and_valid_due_date():
    tool = AsanaCreateTaskTool()
    assert not tool.execute(name="Task", workspace="", due_on="2026-13-40").success
    assert not tool.execute(name="", workspace="workspace-1").success
