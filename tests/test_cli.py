"""Tests for CLI module."""

import pytest
from typer.testing import CliRunner
from pathlib import Path
import tempfile
import json

from todo_cli.cli import app
from todo_cli.task_store import TaskStore

runner = CliRunner()


@pytest.fixture
def temp_storage(monkeypatch):
    with tempfile.TemporaryDirectory() as tmpdir:
        storage_path = Path(tmpdir) / "tasks.json"
        store = TaskStore(storage_path)
        import todo_cli.cli as cli_module
        cli_module.store = store
        yield store


class TestAddCommand:
    def test_add_task_basic(self, temp_storage):
        result = runner.invoke(app, ["add", "Test task"])
        assert result.exit_code == 0
        assert "Task added" in result.stdout

    def test_add_task_with_priority(self, temp_storage):
        result = runner.invoke(app, ["add", "Test task", "-p", "p1"])
        assert result.exit_code == 0
        tasks = temp_storage.list_tasks()
        assert tasks[0].priority == "p1"

    def test_add_task_with_due(self, temp_storage):
        result = runner.invoke(app, ["add", "Test task", "--due", "2024-12-31"])
        assert result.exit_code == 0
        tasks = temp_storage.list_tasks()
        assert tasks[0].due == "2024-12-31"

    def test_add_task_with_tags(self, temp_storage):
        result = runner.invoke(app, ["add", "Test task", "-t", "work", "-t", "urgent"])
        assert result.exit_code == 0
        tasks = temp_storage.list_tasks()
        assert "work" in tasks[0].tags
        assert "urgent" in tasks[0].tags

    def test_add_task_invalid_priority(self, temp_storage):
        result = runner.invoke(app, ["add", "Test task", "-p", "p4"])
        assert result.exit_code == 1
        assert "Invalid priority" in result.output


class TestListCommand:
    def test_list_empty(self, temp_storage):
        result = runner.invoke(app, ["list"])
        assert result.exit_code == 0
        assert "No tasks found" in result.stdout

    def test_list_tasks(self, temp_storage):
        temp_storage.add_task(description="Task 1")
        temp_storage.add_task(description="Task 2")
        result = runner.invoke(app, ["list"])
        assert result.exit_code == 0
        assert "Task 1" in result.stdout
        assert "Task 2" in result.stdout

    def test_list_filter_priority(self, temp_storage):
        temp_storage.add_task(description="Task 1", priority="p1")
        temp_storage.add_task(description="Task 2", priority="p2")
        result = runner.invoke(app, ["list", "-p", "p1"])
        assert result.exit_code == 0
        assert "Task 1" in result.stdout
        assert "Task 2" not in result.stdout

    def test_list_filter_tag(self, temp_storage):
        temp_storage.add_task(description="Task 1", tags=["work"])
        temp_storage.add_task(description="Task 2", tags=["personal"])
        result = runner.invoke(app, ["list", "--tag", "work"])
        assert result.exit_code == 0
        assert "Task 1" in result.stdout

    def test_list_sort_by_due(self, temp_storage):
        temp_storage.add_task(description="Task A", due="2024-12-31")
        temp_storage.add_task(description="Task B", due="2024-01-01")
        result = runner.invoke(app, ["list", "--sort-by", "due"])
        assert result.exit_code == 0


class TestDoneCommand:
    def test_mark_done(self, temp_storage):
        temp_storage.add_task(description="Task 1")
        result = runner.invoke(app, ["done", "1", "-y"])
        assert result.exit_code == 0
        assert "Marked" in result.stdout
        tasks = temp_storage.list_tasks()
        assert tasks[0].done is True

    def test_mark_done_multiple(self, temp_storage):
        temp_storage.add_task(description="Task 1")
        temp_storage.add_task(description="Task 2")
        temp_storage.add_task(description="Task 3")
        result = runner.invoke(app, ["done", "1", "3", "-y"])
        assert result.exit_code == 0
        tasks = temp_storage.list_tasks()
        done_tasks = [t for t in tasks if t.done]
        assert len(done_tasks) == 2


class TestDeleteCommand:
    def test_delete_task(self, temp_storage):
        temp_storage.add_task(description="Task 1")
        result = runner.invoke(app, ["delete", "1", "-y"])
        assert result.exit_code == 0
        assert "Deleted" in result.stdout
        tasks = temp_storage.list_tasks()
        assert len(tasks) == 0

    def test_delete_multiple(self, temp_storage):
        temp_storage.add_task(description="Task 1")
        temp_storage.add_task(description="Task 2")
        temp_storage.add_task(description="Task 3")
        result = runner.invoke(app, ["delete", "1", "3", "-y"])
        assert result.exit_code == 0
        tasks = temp_storage.list_tasks()
        assert len(tasks) == 1


class TestEditCommand:
    def test_edit_description(self, temp_storage):
        temp_storage.add_task(description="Original")
        result = runner.invoke(app, ["edit", "1", "-d", "Updated"])
        assert result.exit_code == 0
        assert "Task updated" in result.stdout
        task = temp_storage.get_task(1)
        assert task.description == "Updated"

    def test_edit_priority(self, temp_storage):
        temp_storage.add_task(description="Task")
        result = runner.invoke(app, ["edit", "1", "-p", "p1"])
        assert result.exit_code == 0
        task = temp_storage.get_task(1)
        assert task.priority == "p1"

    def test_edit_due(self, temp_storage):
        temp_storage.add_task(description="Task")
        result = runner.invoke(app, ["edit", "1", "--due", "2024-12-31"])
        assert result.exit_code == 0
        task = temp_storage.get_task(1)
        assert task.due == "2024-12-31"

    def test_edit_nonexistent(self, temp_storage):
        result = runner.invoke(app, ["edit", "999", "-d", "Updated"])
        assert result.exit_code == 1


class TestExportCommand:
    def test_export_csv(self, temp_storage):
        temp_storage.add_task(description="Task 1")
        temp_storage.add_task(description="Task 2")
        
        with tempfile.NamedTemporaryFile(suffix=".csv", delete=False) as f:
            csv_path = f.name
        
        result = runner.invoke(app, ["export", "-o", csv_path])
        assert result.exit_code == 0
        assert "exported" in result.stdout
        
        Path(csv_path).unlink()


class TestVersionCommand:
    def test_version(self):
        result = runner.invoke(app, ["version"])
        assert result.exit_code == 0
        assert "todo-cli version" in result.stdout
