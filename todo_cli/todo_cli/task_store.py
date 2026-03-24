"""任务数据存储管理模块."""

import csv
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Optional

from .models import Priority, Task, TaskFilter, TaskStatus


class TaskStore:
    """任务存储管理器，负责任务的持久化和查询."""

    DEFAULT_DATA_DIR = Path.home() / ".todo"
    DEFAULT_DATA_FILE = DEFAULT_DATA_DIR / "tasks.json"

    def __init__(self, data_file: Optional[Path] = None) -> None:
        """初始化存储管理器.

        Args:
            data_file: 自定义数据文件路径，默认使用 ~/.todo/tasks.json
        """
        # 优先使用传入的参数，其次环境变量，最后默认值
        if data_file:
            self.data_file = data_file
        elif os.environ.get("TODO_DATA_FILE"):
            self.data_file = Path(os.environ.get("TODO_DATA_FILE"))
        else:
            self.data_file = self.DEFAULT_DATA_FILE

        self._tasks: list[Task] = []
        self._next_id: int = 1
        self._ensure_data_dir()
        self._load()

    def _ensure_data_dir(self) -> None:
        """确保数据目录存在."""
        self.data_file.parent.mkdir(parents=True, exist_ok=True)

    def _load(self) -> None:
        """从JSON文件加载任务数据."""
        if not self.data_file.exists():
            self._tasks = []
            self._next_id = 1
            return

        try:
            with open(self.data_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                self._tasks = [Task.from_dict(task_data) for task_data in data.get("tasks", [])]
                self._next_id = data.get("next_id", 1)
                # 检查逾期任务
                for task in self._tasks:
                    task.check_overdue()
        except (json.JSONDecodeError, KeyError, ValueError) as e:
            print(f"[yellow]警告: 数据文件损坏，创建新数据库: {e}[/yellow]")
            self._tasks = []
            self._next_id = 1

    def _save(self) -> None:
        """保存任务数据到JSON文件."""
        data = {
            "tasks": [task.to_dict() for task in self._tasks],
            "next_id": self._next_id,
        }
        with open(self.data_file, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def add(self, description: str, priority: Priority = Priority.P2, due_date: Optional[datetime] = None, tags: Optional[list[str]] = None) -> Task:
        """添加新任务.

        Args:
            description: 任务描述
            priority: 任务优先级
            due_date: 截止日期
            tags: 标签列表

        Returns:
            创建的任务对象
        """
        task = Task(
            id=self._next_id,
            description=description,
            priority=priority,
            due_date=due_date,
            tags=tags or [],
        )
        task.check_overdue()
        self._tasks.append(task)
        self._next_id += 1
        self._save()
        return task

    def get(self, task_id: int) -> Optional[Task]:
        """根据ID获取任务.

        Args:
            task_id: 任务ID

        Returns:
            任务对象，不存在则返回None
        """
        for task in self._tasks:
            if task.id == task_id:
                task.check_overdue()
                return task
        return None

    def list_all(self, filter_obj: Optional[TaskFilter] = None, sort_by: str = "id") -> list[Task]:
        """获取任务列表，支持过滤和排序.

        Args:
            filter_obj: 过滤器对象
            sort_by: 排序字段 (id/due/priority/created)

        Returns:
            任务列表
        """
        tasks = self._tasks.copy()

        # 检查逾期状态
        for task in tasks:
            task.check_overdue()

        # 应用过滤器
        if filter_obj:
            if filter_obj.priority:
                tasks = [t for t in tasks if t.priority == filter_obj.priority]
            if filter_obj.tag:
                tasks = [t for t in tasks if filter_obj.tag.lower() in t.tags]
            if filter_obj.done is not None:
                if filter_obj.done:
                    tasks = [t for t in tasks if t.status == TaskStatus.DONE]
                else:
                    tasks = [t for t in tasks if t.status != TaskStatus.DONE]
            if filter_obj.overdue_only:
                tasks = [t for t in tasks if t.status == TaskStatus.OVERDUE]

        # 排序
        if sort_by == "due":
            # 无截止日期的排在最后
            tasks.sort(key=lambda t: (t.due_date is None, t.due_date or datetime.min))
        elif sort_by == "priority":
            priority_order = {Priority.P1: 0, Priority.P2: 1, Priority.P3: 2}
            tasks.sort(key=lambda t: priority_order[t.priority])
        elif sort_by == "created":
            tasks.sort(key=lambda t: t.created_at)
        else:  # 默认按ID排序
            tasks.sort(key=lambda t: t.id)

        return tasks

    def mark_done(self, task_ids: list[int]) -> tuple[list[Task], list[int]]:
        """标记任务为完成.

        Args:
            task_ids: 任务ID列表

        Returns:
            (成功标记的任务列表, 未找到的任务ID列表)
        """
        done_tasks = []
        not_found = []

        for task_id in task_ids:
            task = self.get(task_id)
            if task:
                task.mark_done()
                done_tasks.append(task)
            else:
                not_found.append(task_id)

        if done_tasks:
            self._save()
        return done_tasks, not_found

    def delete(self, task_ids: list[int]) -> tuple[list[Task], list[int]]:
        """删除任务.

        Args:
            task_ids: 任务ID列表

        Returns:
            (成功删除的任务列表, 未找到的任务ID列表)
        """
        deleted_tasks = []
        not_found = []

        for task_id in task_ids:
            task = self.get(task_id)
            if task:
                self._tasks.remove(task)
                deleted_tasks.append(task)
            else:
                not_found.append(task_id)

        if deleted_tasks:
            self._save()
        return deleted_tasks, not_found

    def edit(self, task_id: int, description: Optional[str] = None, priority: Optional[Priority] = None, due_date: Optional[datetime] = None, tags: Optional[list[str]] = None, add_tags: bool = False) -> Optional[Task]:
        """编辑任务.

        Args:
            task_id: 任务ID
            description: 新描述
            priority: 新优先级
            due_date: 新截止日期
            tags: 新标签列表
            add_tags: 是否追加标签而非替换

        Returns:
            更新后的任务对象，不存在则返回None
        """
        task = self.get(task_id)
        if not task:
            return None

        if description is not None:
            task.description = description
        if priority is not None:
            task.priority = priority
        if due_date is not None:
            task.due_date = due_date
        if tags is not None:
            if add_tags:
                task.tags = list(set(task.tags + tags))
            else:
                task.tags = tags

        task.check_overdue()
        self._save()
        return task

    def export_csv(self, output_path: Path, filter_obj: Optional[TaskFilter] = None) -> int:
        """导出任务为CSV文件.

        Args:
            output_path: 输出文件路径
            filter_obj: 过滤器对象

        Returns:
            导出的任务数量
        """
        tasks = self.list_all(filter_obj)

        with open(output_path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            # 写入表头
            writer.writerow(["ID", "描述", "优先级", "截止日期", "标签", "状态", "创建时间", "完成时间"])
            # 写入数据
            for task in tasks:
                writer.writerow([
                    task.id,
                    task.description,
                    task.priority.value,
                    task.due_date.strftime("%Y-%m-%d") if task.due_date else "",
                    ",".join(task.tags),
                    task.status.value,
                    task.created_at.strftime("%Y-%m-%d %H:%M"),
                    task.completed_at.strftime("%Y-%m-%d %H:%M") if task.completed_at else "",
                ])

        return len(tasks)

    def clear_done(self) -> int:
        """清除所有已完成的任务.

        Returns:
            清除的任务数量
        """
        done_tasks = [t for t in self._tasks if t.status == TaskStatus.DONE]
        for task in done_tasks:
            self._tasks.remove(task)
        if done_tasks:
            self._save()
        return len(done_tasks)

    def get_stats(self) -> dict:
        """获取任务统计信息.

        Returns:
            统计信息字典
        """
        total = len(self._tasks)
        pending = len([t for t in self._tasks if t.status == TaskStatus.PENDING])
        done = len([t for t in self._tasks if t.status == TaskStatus.DONE])
        overdue = len([t for t in self._tasks if t.status == TaskStatus.OVERDUE])

        return {
            "total": total,
            "pending": pending,
            "done": done,
            "overdue": overdue,
        }
