"""数据模型定义模块."""

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field, field_validator


class Priority(str, Enum):
    """任务优先级枚举."""

    P1 = "p1"  # 高优先级
    P2 = "p2"  # 中优先级
    P3 = "p3"  # 低优先级


class TaskStatus(str, Enum):
    """任务状态枚举."""

    PENDING = "pending"
    DONE = "done"
    OVERDUE = "overdue"


class Task(BaseModel):
    """任务数据模型."""

    id: int = Field(description="任务唯一标识")
    description: str = Field(min_length=1, max_length=500, description="任务描述")
    priority: Priority = Field(default=Priority.P2, description="任务优先级")
    due_date: Optional[datetime] = Field(default=None, description="截止日期")
    tags: list[str] = Field(default_factory=list, description="标签列表")
    status: TaskStatus = Field(default=TaskStatus.PENDING, description="任务状态")
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")
    completed_at: Optional[datetime] = Field(default=None, description="完成时间")

    @field_validator("tags", mode="before")
    @classmethod
    def validate_tags(cls, v):
        """验证标签格式."""
        if v is None:
            return []
        if isinstance(v, str):
            return [tag.strip().lower() for tag in v.split(",") if tag.strip()]
        return [str(tag).strip().lower() for tag in v if tag]

    def mark_done(self) -> None:
        """标记任务为完成状态."""
        self.status = TaskStatus.DONE
        self.completed_at = datetime.now()

    def check_overdue(self) -> bool:
        """检查任务是否逾期."""
        if self.status == TaskStatus.DONE:
            return False
        if self.due_date is None:
            return False
        if datetime.now() > self.due_date:
            self.status = TaskStatus.OVERDUE
            return True
        return False

    def to_dict(self) -> dict:
        """转换为字典格式（用于JSON序列化）."""
        return {
            "id": self.id,
            "description": self.description,
            "priority": self.priority.value,
            "due_date": self.due_date.isoformat() if self.due_date else None,
            "tags": self.tags,
            "status": self.status.value,
            "created_at": self.created_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Task":
        """从字典创建任务对象."""
        return cls(
            id=data["id"],
            description=data["description"],
            priority=Priority(data["priority"]),
            due_date=datetime.fromisoformat(data["due_date"]) if data.get("due_date") else None,
            tags=data.get("tags", []),
            status=TaskStatus(data.get("status", "pending")),
            created_at=datetime.fromisoformat(data["created_at"]),
            completed_at=datetime.fromisoformat(data["completed_at"]) if data.get("completed_at") else None,
        )


class TaskFilter(BaseModel):
    """任务过滤器模型."""

    priority: Optional[Priority] = Field(default=None, description="按优先级过滤")
    tag: Optional[str] = Field(default=None, description="按标签过滤")
    done: Optional[bool] = Field(default=None, description="按完成状态过滤")
    overdue_only: bool = Field(default=False, description="仅显示逾期任务")
