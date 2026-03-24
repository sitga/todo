"""Task data model and persistence layer."""

import json
import os
from dataclasses import dataclass, field, asdict
from datetime import datetime, date
from typing import Optional, List
from pathlib import Path


@dataclass
class Task:
    """Task data model."""
    id: int
    description: str
    priority: str = "p2"
    due: Optional[str] = None
    tags: List[str] = field(default_factory=list)
    done: bool = False
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    completed_at: Optional[str] = None

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Task":
        return cls(**data)

    def is_overdue(self) -> bool:
        if self.done or not self.due:
            return False
        try:
            due_date = datetime.strptime(self.due, "%Y-%m-%d").date()
            return due_date < date.today()
        except ValueError:
            return False


class TaskStore:
    """Task persistence manager."""

    DEFAULT_PATH = Path.home() / ".todo" / "tasks.json"
    VALID_PRIORITIES = {"p1", "p2", "p3"}

    def __init__(self, storage_path: Optional[Path] = None):
        self.storage_path = storage_path or self.DEFAULT_PATH
        self._ensure_storage()

    def _ensure_storage(self) -> None:
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        if not self.storage_path.exists():
            self._save_tasks([])

    def _load_tasks(self) -> List[Task]:
        try:
            with open(self.storage_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict) and "tasks" in data:
                    data = data["tasks"]
                normalized = []
                for item in data:
                    if "due_date" in item:
                        item["due"] = item.pop("due_date")
                    item.setdefault("due", None)
                    item.setdefault("tags", [])
                    item.setdefault("done", False)
                    item.setdefault("completed_at", None)
                    normalized.append(item)
                return [Task.from_dict(item) for item in normalized]
        except (json.JSONDecodeError, FileNotFoundError):
            return []

    def _save_tasks(self, tasks: List[Task]) -> None:
        with open(self.storage_path, "w", encoding="utf-8") as f:
            json.dump([t.to_dict() for t in tasks], f, ensure_ascii=False, indent=2)

    def _get_next_id(self, tasks: List[Task]) -> int:
        if not tasks:
            return 1
        return max(t.id for t in tasks) + 1

    def add_task(
        self,
        description: str,
        priority: str = "p2",
        due: Optional[str] = None,
        tags: Optional[List[str]] = None,
    ) -> Task:
        if priority not in self.VALID_PRIORITIES:
            raise ValueError(f"Invalid priority: {priority}. Must be one of {self.VALID_PRIORITIES}")
        
        if due:
            try:
                datetime.strptime(due, "%Y-%m-%d")
            except ValueError:
                raise ValueError(f"Invalid date format: {due}. Use YYYY-MM-DD format.")

        tasks = self._load_tasks()
        task = Task(
            id=self._get_next_id(tasks),
            description=description,
            priority=priority,
            due=due,
            tags=tags or [],
        )
        tasks.append(task)
        self._save_tasks(tasks)
        return task

    def list_tasks(
        self,
        priority: Optional[str] = None,
        tag: Optional[str] = None,
        done: Optional[bool] = None,
        sort_by: Optional[str] = None,
    ) -> List[Task]:
        tasks = self._load_tasks()

        if priority:
            tasks = [t for t in tasks if t.priority == priority]
        if tag:
            tasks = [t for t in tasks if tag in t.tags]
        if done is not None:
            tasks = [t for t in tasks if t.done == done]

        if sort_by == "due":
            tasks.sort(key=lambda t: t.due or "9999-99-99")
        elif sort_by == "priority":
            priority_order = {"p1": 0, "p2": 1, "p3": 2}
            tasks.sort(key=lambda t: priority_order.get(t.priority, 1))

        return tasks

    def mark_done(self, task_ids: List[int]) -> List[Task]:
        tasks = self._load_tasks()
        updated = []
        for task in tasks:
            if task.id in task_ids:
                task.done = True
                task.completed_at = datetime.now().isoformat()
                updated.append(task)
        self._save_tasks(tasks)
        return updated

    def delete_tasks(self, task_ids: List[int]) -> List[Task]:
        tasks = self._load_tasks()
        deleted = [t for t in tasks if t.id in task_ids]
        tasks = [t for t in tasks if t.id not in task_ids]
        self._save_tasks(tasks)
        return deleted

    def edit_task(
        self,
        task_id: int,
        description: Optional[str] = None,
        priority: Optional[str] = None,
        due: Optional[str] = None,
        tags: Optional[List[str]] = None,
    ) -> Optional[Task]:
        if priority and priority not in self.VALID_PRIORITIES:
            raise ValueError(f"Invalid priority: {priority}. Must be one of {self.VALID_PRIORITIES}")
        
        if due:
            try:
                datetime.strptime(due, "%Y-%m-%d")
            except ValueError:
                raise ValueError(f"Invalid date format: {due}. Use YYYY-MM-DD format.")

        tasks = self._load_tasks()
        for task in tasks:
            if task.id == task_id:
                if description is not None:
                    task.description = description
                if priority is not None:
                    task.priority = priority
                if due is not None:
                    task.due = due if due else None
                if tags is not None:
                    task.tags = tags
                self._save_tasks(tasks)
                return task
        return None

    def get_task(self, task_id: int) -> Optional[Task]:
        tasks = self._load_tasks()
        for task in tasks:
            if task.id == task_id:
                return task
        return None

    def export_csv(self, filepath: str) -> None:
        import csv
        tasks = self._load_tasks()
        with open(filepath, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["id", "description", "priority", "due", "tags", "done", "created_at", "completed_at"])
            for task in tasks:
                writer.writerow([
                    task.id,
                    task.description,
                    task.priority,
                    task.due or "",
                    ",".join(task.tags),
                    task.done,
                    task.created_at,
                    task.completed_at or "",
                ])
