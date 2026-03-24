import json
import os
from datetime import datetime, date
from typing import List, Dict, Optional, Any
from dataclasses import dataclass, asdict
from enum import Enum
import csv


class Priority(str, Enum):
    P1 = "p1"
    P2 = "p2"
    P3 = "p3"


@dataclass
class Task:
    id: int
    description: str
    priority: Priority
    due_date: Optional[date]
    tags: List[str]
    done: bool
    created_at: datetime

    def is_overdue(self) -> bool:
        if self.due_date is None or self.done:
            return False
        return date.today() > self.due_date

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        if self.due_date:
            data["due_date"] = self.due_date.isoformat()
        data["created_at"] = self.created_at.isoformat()
        data["priority"] = self.priority.value
        return data

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Task":
        due_date = (
            date.fromisoformat(data["due_date"]) if data.get("due_date") else None
        )
        return cls(
            id=data["id"],
            description=data["description"],
            priority=Priority(data["priority"]),
            due_date=due_date,
            tags=data.get("tags", []),
            done=data.get("done", False),
            created_at=datetime.fromisoformat(data["created_at"]),
        )


class TaskStore:
    def __init__(self):
        self.tasks: List[Task] = []
        self._next_id: int = 1
        self._ensure_data_dir()
        self._load_tasks()

    def _get_data_path(self) -> str:
        home = os.path.expanduser("~")
        return os.path.join(home, ".todo", "tasks.json")

    def _ensure_data_dir(self) -> None:
        data_path = self._get_data_path()
        os.makedirs(os.path.dirname(data_path), exist_ok=True)

    def _load_tasks(self) -> None:
        data_path = self._get_data_path()
        if os.path.exists(data_path):
            try:
                with open(data_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    # 兼容两种格式：字典格式（带tasks键）和直接列表格式
                    if isinstance(data, dict):
                        tasks_data = data.get("tasks", [])
                    elif isinstance(data, list):
                        tasks_data = data
                    else:
                        tasks_data = []
                    self.tasks = [Task.from_dict(t) for t in tasks_data]
                    if self.tasks:
                        self._next_id = max(t.id for t in self.tasks) + 1
            except (json.JSONDecodeError, ValueError):
                self.tasks = []
                self._next_id = 1

    def _save_tasks(self) -> None:
        data_path = self._get_data_path()
        data = {
            "tasks": [t.to_dict() for t in self.tasks],
            "last_updated": datetime.now().isoformat(),
        }
        with open(data_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def add_task(
        self,
        description: str,
        priority: Priority = Priority.P3,
        due_date: Optional[date] = None,
        tags: Optional[List[str]] = None,
    ) -> Task:
        task = Task(
            id=self._next_id,
            description=description,
            priority=priority,
            due_date=due_date,
            tags=tags or [],
            done=False,
            created_at=datetime.now(),
        )
        self.tasks.append(task)
        self._next_id += 1
        self._save_tasks()
        return task

    def get_task(self, task_id: int) -> Optional[Task]:
        return next((t for t in self.tasks if t.id == task_id), None)

    def list_tasks(
        self,
        priority: Optional[Priority] = None,
        tag: Optional[str] = None,
        done: Optional[bool] = None,
        sort_by: Optional[str] = None,
    ) -> List[Task]:
        filtered = self.tasks

        if priority is not None:
            filtered = [t for t in filtered if t.priority == priority]

        if tag is not None:
            filtered = [t for t in filtered if tag in t.tags]

        if done is not None:
            filtered = [t for t in filtered if t.done == done]

        if sort_by == "due":
            filtered = sorted(
                filtered,
                key=lambda x: (x.due_date is None, x.due_date or date.max),
            )
        elif sort_by == "priority":
            priority_order = {Priority.P1: 0, Priority.P2: 1, Priority.P3: 2}
            filtered = sorted(filtered, key=lambda x: priority_order[x.priority])

        return filtered

    def mark_done(self, task_ids: List[int]) -> List[int]:
        marked = []
        for task in self.tasks:
            if task.id in task_ids and not task.done:
                task.done = True
                marked.append(task.id)
        if marked:
            self._save_tasks()
        return marked

    def delete_task(self, task_ids: List[int]) -> List[int]:
        deleted = []
        new_tasks = []
        for task in self.tasks:
            if task.id in task_ids:
                deleted.append(task.id)
            else:
                new_tasks.append(task)
        self.tasks = new_tasks
        if deleted:
            self._save_tasks()
        return deleted

    def edit_task(
        self,
        task_id: int,
        description: Optional[str] = None,
        priority: Optional[Priority] = None,
        due_date: Optional[date] = None,
        tags: Optional[List[str]] = None,
    ) -> Optional[Task]:
        task = self.get_task(task_id)
        if not task:
            return None

        if description is not None:
            task.description = description
        if priority is not None:
            task.priority = priority
        if due_date is not None:
            task.due_date = due_date
        if tags is not None:
            task.tags = tags

        self._save_tasks()
        return task

    def export_csv(self, file_path: str) -> None:
        with open(file_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(
                [
                    "ID",
                    "Description",
                    "Priority",
                    "Due Date",
                    "Tags",
                    "Done",
                    "Created At",
                    "Overdue",
                ]
            )
            for task in self.tasks:
                writer.writerow(
                    [
                        task.id,
                        task.description,
                        task.priority.value,
                        task.due_date.isoformat() if task.due_date else "",
                        ",".join(task.tags),
                        task.done,
                        task.created_at.isoformat(),
                        task.is_overdue(),
                    ]
                )
