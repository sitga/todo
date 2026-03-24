import pytest
from datetime import date, timedelta, datetime
import os
import json
from unittest.mock import patch

from todo_cli.task_store import TaskStore, Priority, Task


class TestTask:
    def test_task_creation(self):
        task = Task(
            id=1,
            description="Test task",
            priority=Priority.P1,
            due_date=date.today(),
            tags=["work", "urgent"],
            done=False,
            created_at=datetime.now(),
        )
        assert task.id == 1
        assert task.description == "Test task"
        assert task.priority == Priority.P1
        assert task.tags == ["work", "urgent"]
        assert not task.done

    def test_task_overdue(self):
        task = Task(
            id=1,
            description="Overdue task",
            priority=Priority.P2,
            due_date=date.today() - timedelta(days=1),
            tags=[],
            done=False,
            created_at=datetime.now(),
        )
        assert task.is_overdue()

        task.done = True
        assert not task.is_overdue()

    def test_task_to_dict(self):
        task = Task(
            id=1,
            description="Test",
            priority=Priority.P3,
            due_date=None,
            tags=["test"],
            done=False,
            created_at=datetime.now(),
        )
        data = task.to_dict()
        assert data["id"] == 1
        assert data["priority"] == "p3"
        assert data["tags"] == ["test"]


class TestTaskStore:
    @pytest.fixture
    def temp_store(self, tmp_path):
        with patch("todo_cli.task_store.TaskStore._get_data_path") as mock_path:
            mock_path.return_value = str(tmp_path / "tasks.json")
            store = TaskStore()
            yield store

    def test_add_task(self, temp_store):
        task = temp_store.add_task("Test task", Priority.P1)
        assert task.id == 1
        assert task.description == "Test task"
        assert task.priority == Priority.P1

        tasks = temp_store.list_tasks()
        assert len(tasks) == 1

    def test_get_task(self, temp_store):
        task = temp_store.add_task("Test task")
        retrieved = temp_store.get_task(task.id)
        assert retrieved is not None
        assert retrieved.id == task.id

        assert temp_store.get_task(999) is None

    def test_list_tasks_filter_priority(self, temp_store):
        temp_store.add_task("Task 1", Priority.P1)
        temp_store.add_task("Task 2", Priority.P2)
        temp_store.add_task("Task 3", Priority.P3)

        p1_tasks = temp_store.list_tasks(priority=Priority.P1)
        assert len(p1_tasks) == 1
        assert p1_tasks[0].priority == Priority.P1

    def test_list_tasks_filter_tag(self, temp_store):
        temp_store.add_task("Task 1", tags=["work"])
        temp_store.add_task("Task 2", tags=["personal"])
        temp_store.add_task("Task 3", tags=["work", "urgent"])

        work_tasks = temp_store.list_tasks(tag="work")
        assert len(work_tasks) == 2

    def test_list_tasks_filter_done(self, temp_store):
        task1 = temp_store.add_task("Task 1")
        task2 = temp_store.add_task("Task 2")
        temp_store.mark_done([task1.id])

        done_tasks = temp_store.list_tasks(done=True)
        assert len(done_tasks) == 1

        pending_tasks = temp_store.list_tasks(done=False)
        assert len(pending_tasks) == 1

    def test_mark_done(self, temp_store):
        task1 = temp_store.add_task("Task 1")
        task2 = temp_store.add_task("Task 2")

        marked = temp_store.mark_done([task1.id, 999])
        assert len(marked) == 1
        assert task1.id in marked

        tasks = temp_store.list_tasks(done=True)
        assert len(tasks) == 1

    def test_delete_task(self, temp_store):
        task1 = temp_store.add_task("Task 1")
        task2 = temp_store.add_task("Task 2")

        deleted = temp_store.delete_task([task1.id, 999])
        assert len(deleted) == 1

        tasks = temp_store.list_tasks()
        assert len(tasks) == 1
        assert tasks[0].id == task2.id

    def test_edit_task(self, temp_store):
        task = temp_store.add_task("Original", Priority.P3, tags=["old"])

        updated = temp_store.edit_task(
            task.id,
            description="Updated",
            priority=Priority.P1,
            tags=["new"],
        )

        assert updated is not None
        assert updated.description == "Updated"
        assert updated.priority == Priority.P1
        assert updated.tags == ["new"]

    def test_persistence(self, temp_store, tmp_path):
        temp_store.add_task("Persistent task", Priority.P2)

        new_store = TaskStore()
        tasks = new_store.list_tasks()
        assert len(tasks) == 1
        assert tasks[0].description == "Persistent task"

    def test_export_csv(self, temp_store, tmp_path):
        temp_store.add_task("Task 1", Priority.P1)
        temp_store.add_task("Task 2", Priority.P2)

        csv_path = str(tmp_path / "export.csv")
        temp_store.export_csv(csv_path)

        assert os.path.exists(csv_path)
        with open(csv_path, "r", encoding="utf-8") as f:
            lines = f.readlines()
            assert len(lines) == 3  # Header + 2 tasks
