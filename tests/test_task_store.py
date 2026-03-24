"""Tests for task_store module."""

import pytest
import json
import tempfile
from pathlib import Path
from datetime import datetime, timedelta

from todo_cli.task_store import Task, TaskStore


class TestTask:
    def test_task_creation(self):
        task = Task(id=1, description="Test task")
        assert task.id == 1
        assert task.description == "Test task"
        assert task.priority == "p2"
        assert task.done is False
        assert task.tags == []

    def test_task_to_dict(self):
        task = Task(id=1, description="Test", priority="p1", tags=["work"])
        data = task.to_dict()
        assert data["id"] == 1
        assert data["description"] == "Test"
        assert data["priority"] == "p1"
        assert data["tags"] == ["work"]

    def test_task_from_dict(self):
        data = {
            "id": 1,
            "description": "Test",
            "priority": "p1",
            "due": "2024-12-31",
            "tags": ["work"],
            "done": False,
            "created_at": "2024-01-01T00:00:00",
            "completed_at": None,
        }
        task = Task.from_dict(data)
        assert task.id == 1
        assert task.description == "Test"
        assert task.priority == "p1"
        assert task.due == "2024-12-31"

    def test_is_overdue_no_due_date(self):
        task = Task(id=1, description="Test")
        assert task.is_overdue() is False

    def test_is_overdue_future_date(self):
        future = (datetime.now() + timedelta(days=7)).strftime("%Y-%m-%d")
        task = Task(id=1, description="Test", due=future)
        assert task.is_overdue() is False

    def test_is_overdue_past_date(self):
        past = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
        task = Task(id=1, description="Test", due=past)
        assert task.is_overdue() is True

    def test_is_overdue_completed_task(self):
        past = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
        task = Task(id=1, description="Test", due=past, done=True)
        assert task.is_overdue() is False


class TestTaskStore:
    @pytest.fixture
    def temp_store(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            storage_path = Path(tmpdir) / "tasks.json"
            yield TaskStore(storage_path)

    def test_add_task(self, temp_store):
        task = temp_store.add_task(description="Test task")
        assert task.id == 1
        assert task.description == "Test task"
        assert task.priority == "p2"

    def test_add_task_with_priority(self, temp_store):
        task = temp_store.add_task(description="Test", priority="p1")
        assert task.priority == "p1"

    def test_add_task_invalid_priority(self, temp_store):
        with pytest.raises(ValueError, match="Invalid priority"):
            temp_store.add_task(description="Test", priority="p4")

    def test_add_task_with_due_date(self, temp_store):
        task = temp_store.add_task(description="Test", due="2024-12-31")
        assert task.due == "2024-12-31"

    def test_add_task_invalid_due_date(self, temp_store):
        with pytest.raises(ValueError, match="Invalid date format"):
            temp_store.add_task(description="Test", due="2024/12/31")

    def test_list_tasks(self, temp_store):
        temp_store.add_task(description="Task 1")
        temp_store.add_task(description="Task 2")
        tasks = temp_store.list_tasks()
        assert len(tasks) == 2

    def test_list_tasks_filter_priority(self, temp_store):
        temp_store.add_task(description="Task 1", priority="p1")
        temp_store.add_task(description="Task 2", priority="p2")
        tasks = temp_store.list_tasks(priority="p1")
        assert len(tasks) == 1
        assert tasks[0].priority == "p1"

    def test_list_tasks_filter_tag(self, temp_store):
        temp_store.add_task(description="Task 1", tags=["work"])
        temp_store.add_task(description="Task 2", tags=["personal"])
        tasks = temp_store.list_tasks(tag="work")
        assert len(tasks) == 1
        assert "work" in tasks[0].tags

    def test_list_tasks_filter_done(self, temp_store):
        temp_store.add_task(description="Task 1")
        temp_store.add_task(description="Task 2")
        temp_store.mark_done([1])
        tasks = temp_store.list_tasks(done=True)
        assert len(tasks) == 1
        assert tasks[0].done is True

    def test_list_tasks_sort_by_due(self, temp_store):
        temp_store.add_task(description="Task 1", due="2024-12-31")
        temp_store.add_task(description="Task 2", due="2024-01-01")
        tasks = temp_store.list_tasks(sort_by="due")
        assert tasks[0].due == "2024-01-01"
        assert tasks[1].due == "2024-12-31"

    def test_list_tasks_sort_by_priority(self, temp_store):
        temp_store.add_task(description="Task 1", priority="p3")
        temp_store.add_task(description="Task 2", priority="p1")
        temp_store.add_task(description="Task 3", priority="p2")
        tasks = temp_store.list_tasks(sort_by="priority")
        assert tasks[0].priority == "p1"
        assert tasks[1].priority == "p2"
        assert tasks[2].priority == "p3"

    def test_mark_done(self, temp_store):
        temp_store.add_task(description="Task 1")
        temp_store.add_task(description="Task 2")
        completed = temp_store.mark_done([1])
        assert len(completed) == 1
        assert completed[0].done is True
        assert completed[0].completed_at is not None

    def test_mark_done_multiple(self, temp_store):
        temp_store.add_task(description="Task 1")
        temp_store.add_task(description="Task 2")
        temp_store.add_task(description="Task 3")
        completed = temp_store.mark_done([1, 3])
        assert len(completed) == 2

    def test_delete_task(self, temp_store):
        temp_store.add_task(description="Task 1")
        temp_store.add_task(description="Task 2")
        deleted = temp_store.delete_tasks([1])
        assert len(deleted) == 1
        tasks = temp_store.list_tasks()
        assert len(tasks) == 1
        assert tasks[0].id == 2

    def test_delete_multiple_tasks(self, temp_store):
        temp_store.add_task(description="Task 1")
        temp_store.add_task(description="Task 2")
        temp_store.add_task(description="Task 3")
        deleted = temp_store.delete_tasks([1, 3])
        assert len(deleted) == 2
        tasks = temp_store.list_tasks()
        assert len(tasks) == 1

    def test_edit_task_description(self, temp_store):
        temp_store.add_task(description="Original")
        task = temp_store.edit_task(1, description="Updated")
        assert task.description == "Updated"

    def test_edit_task_priority(self, temp_store):
        temp_store.add_task(description="Task")
        task = temp_store.edit_task(1, priority="p1")
        assert task.priority == "p1"

    def test_edit_task_due(self, temp_store):
        temp_store.add_task(description="Task")
        task = temp_store.edit_task(1, due="2024-12-31")
        assert task.due == "2024-12-31"

    def test_edit_task_tags(self, temp_store):
        temp_store.add_task(description="Task", tags=["old"])
        task = temp_store.edit_task(1, tags=["new", "tags"])
        assert task.tags == ["new", "tags"]

    def test_edit_nonexistent_task(self, temp_store):
        task = temp_store.edit_task(999, description="Test")
        assert task is None

    def test_get_task(self, temp_store):
        temp_store.add_task(description="Test task")
        task = temp_store.get_task(1)
        assert task is not None
        assert task.description == "Test task"

    def test_get_nonexistent_task(self, temp_store):
        task = temp_store.get_task(999)
        assert task is None

    def test_export_csv(self, temp_store):
        temp_store.add_task(description="Task 1", priority="p1", tags=["work"])
        temp_store.add_task(description="Task 2", priority="p2")
        
        with tempfile.NamedTemporaryFile(suffix=".csv", delete=False) as f:
            csv_path = f.name
        
        try:
            temp_store.export_csv(csv_path)
            with open(csv_path, "r", encoding="utf-8") as f:
                content = f.read()
            assert "id,description,priority" in content
            assert "Task 1" in content
            assert "Task 2" in content
        finally:
            Path(csv_path).unlink()
