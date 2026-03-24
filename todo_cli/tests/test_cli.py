"""CLI 单元测试模块."""

import json
import os
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

import pytest
from typer.testing import CliRunner

from todo_cli.cli import app
from todo_cli.models import Priority, Task, TaskStatus
from todo_cli.task_store import TaskStore
from todo_cli.utils import parse_date, validate_priority


runner = CliRunner()


@pytest.fixture
def temp_data_file():
    """创建临时数据文件."""
    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
        f.write(json.dumps({"tasks": [], "next_id": 1}))
        temp_path = Path(f.name)
    yield temp_path
    # 清理
    if temp_path.exists():
        temp_path.unlink()


@pytest.fixture
def task_store(temp_data_file):
    """创建 TaskStore 实例."""
    return TaskStore(temp_data_file)


@pytest.fixture
def isolated_env():
    """创建隔离的测试环境."""
    with tempfile.TemporaryDirectory() as tmpdir:
        data_file = Path(tmpdir) / "tasks.json"
        # 设置环境变量
        old_env = os.environ.get("TODO_DATA_FILE")
        os.environ["TODO_DATA_FILE"] = str(data_file)
        yield data_file
        # 恢复环境变量
        if old_env is None:
            os.environ.pop("TODO_DATA_FILE", None)
        else:
            os.environ["TODO_DATA_FILE"] = old_env


class TestModels:
    """测试数据模型."""

    def test_task_creation(self):
        """测试任务创建."""
        task = Task(
            id=1,
            description="测试任务",
            priority=Priority.P1,
        )
        assert task.id == 1
        assert task.description == "测试任务"
        assert task.priority == Priority.P1
        assert task.status == TaskStatus.PENDING

    def test_task_mark_done(self):
        """测试标记任务完成."""
        task = Task(id=1, description="测试任务")
        assert task.status == TaskStatus.PENDING
        task.mark_done()
        assert task.status == TaskStatus.DONE
        assert task.completed_at is not None

    def test_task_check_overdue(self):
        """测试检查逾期任务."""
        # 已逾期的任务
        yesterday = datetime.now() - timedelta(days=1)
        task = Task(id=1, description="逾期任务", due_date=yesterday)
        assert task.check_overdue() is True
        assert task.status == TaskStatus.OVERDUE

        # 未逾期的任务
        tomorrow = datetime.now() + timedelta(days=1)
        task2 = Task(id=2, description="未逾期任务", due_date=tomorrow)
        assert task2.check_overdue() is False
        assert task2.status == TaskStatus.PENDING

    def test_task_to_dict(self):
        """测试任务序列化."""
        task = Task(id=1, description="测试任务", priority=Priority.P2)
        data = task.to_dict()
        assert data["id"] == 1
        assert data["description"] == "测试任务"
        assert data["priority"] == "p2"

    def test_task_from_dict(self):
        """测试任务反序列化."""
        data = {
            "id": 1,
            "description": "测试任务",
            "priority": "p1",
            "due_date": None,
            "tags": ["test", "demo"],
            "status": "pending",
            "created_at": datetime.now().isoformat(),
            "completed_at": None,
        }
        task = Task.from_dict(data)
        assert task.id == 1
        assert task.priority == Priority.P1
        assert task.tags == ["test", "demo"]


class TestUtils:
    """测试工具函数."""

    def test_parse_date_valid_formats(self):
        """测试有效的日期格式."""
        # YYYY-MM-DD
        dt = parse_date("2024-12-25")
        assert dt is not None
        assert dt.year == 2024
        assert dt.month == 12
        assert dt.day == 25

        # MM-DD (当前年份)
        dt = parse_date("12-25")
        assert dt is not None
        assert dt.month == 12
        assert dt.day == 25

    def test_parse_date_invalid(self):
        """测试无效的日期格式."""
        assert parse_date("invalid") is None
        assert parse_date("") is None
        assert parse_date("2024/13/45") is None

    def test_validate_priority_valid(self):
        """测试有效的优先级."""
        assert validate_priority("p1") == Priority.P1
        assert validate_priority("P1") == Priority.P1
        assert validate_priority("p2") == Priority.P2
        assert validate_priority("p3") == Priority.P3

    def test_validate_priority_invalid(self):
        """测试无效的优先级."""
        with pytest.raises(ValueError):
            validate_priority("p4")
        with pytest.raises(ValueError):
            validate_priority("high")


class TestTaskStore:
    """测试 TaskStore."""

    def test_add_task(self, task_store):
        """测试添加任务."""
        task = task_store.add(description="测试任务", priority=Priority.P1)
        assert task.id == 1
        assert task.description == "测试任务"
        assert task.priority == Priority.P1

        # 验证ID自增
        task2 = task_store.add(description="任务2")
        assert task2.id == 2

    def test_get_task(self, task_store):
        """测试获取任务."""
        task = task_store.add(description="测试任务")
        retrieved = task_store.get(task.id)
        assert retrieved is not None
        assert retrieved.description == "测试任务"

        # 获取不存在的任务
        assert task_store.get(999) is None

    def test_list_all(self, task_store):
        """测试列出所有任务."""
        task_store.add(description="任务1", priority=Priority.P1)
        task_store.add(description="任务2", priority=Priority.P2)
        task_store.add(description="任务3", priority=Priority.P3)

        tasks = task_store.list_all()
        assert len(tasks) == 3

    def test_list_with_filter(self, task_store):
        """测试带过滤的列表."""
        from todo_cli.models import TaskFilter

        task_store.add(description="高优先级任务", priority=Priority.P1)
        task_store.add(description="中优先级任务", priority=Priority.P2)
        task_store.add(description="带标签任务", tags=["important"])

        # 按优先级过滤
        filter_obj = TaskFilter(priority=Priority.P1)
        tasks = task_store.list_all(filter_obj=filter_obj)
        assert len(tasks) == 1
        assert tasks[0].priority == Priority.P1

        # 按标签过滤
        filter_obj = TaskFilter(tag="important")
        tasks = task_store.list_all(filter_obj=filter_obj)
        assert len(tasks) == 1

    def test_mark_done(self, task_store):
        """测试标记完成."""
        task = task_store.add(description="测试任务")
        assert task.status == TaskStatus.PENDING

        done_tasks, not_found = task_store.mark_done([task.id])
        assert len(done_tasks) == 1
        assert done_tasks[0].status == TaskStatus.DONE
        assert len(not_found) == 0

        # 标记不存在的任务
        done_tasks, not_found = task_store.mark_done([999])
        assert len(done_tasks) == 0
        assert len(not_found) == 1

    def test_delete(self, task_store):
        """测试删除任务."""
        task = task_store.add(description="测试任务")
        assert len(task_store.list_all()) == 1

        deleted_tasks, not_found = task_store.delete([task.id])
        assert len(deleted_tasks) == 1
        assert len(task_store.list_all()) == 0

    def test_edit(self, task_store):
        """测试编辑任务."""
        task = task_store.add(description="原描述", priority=Priority.P2)

        # 编辑描述
        updated = task_store.edit(task.id, description="新描述")
        assert updated is not None
        assert updated.description == "新描述"

        # 编辑优先级
        updated = task_store.edit(task.id, priority=Priority.P1)
        assert updated.priority == Priority.P1

        # 编辑不存在的任务
        assert task_store.edit(999, description="测试") is None

    def test_export_csv(self, task_store, temp_data_file):
        """测试导出CSV."""
        task_store.add(description="任务1", priority=Priority.P1)
        task_store.add(description="任务2", priority=Priority.P2)

        output_path = temp_data_file.parent / "export.csv"
        count = task_store.export_csv(output_path)

        assert count == 2
        assert output_path.exists()

        # 验证CSV内容
        content = output_path.read_text(encoding="utf-8")
        assert "任务1" in content
        assert "任务2" in content

    def test_clear_done(self, task_store):
        """测试清除已完成任务."""
        task1 = task_store.add(description="任务1")
        task2 = task_store.add(description="任务2")

        task_store.mark_done([task1.id])

        cleared = task_store.clear_done()
        assert cleared == 1
        assert len(task_store.list_all()) == 1

    def test_get_stats(self, task_store):
        """测试统计信息."""
        task1 = task_store.add(description="任务1")
        task2 = task_store.add(description="任务2")
        task_store.add(description="任务3")

        task_store.mark_done([task1.id, task2.id])

        stats = task_store.get_stats()
        assert stats["total"] == 3
        assert stats["done"] == 2
        assert stats["pending"] == 1


class TestCLI:
    """测试 CLI 命令."""

    def test_add_command(self, isolated_env):
        """测试 add 命令."""
        result = runner.invoke(app, ["add", "测试任务"])
        assert result.exit_code == 0
        assert "已创建" in result.output

    def test_add_with_options(self, isolated_env):
        """测试 add 命令带选项."""
        result = runner.invoke(
            app,
            ["add", "高优先级任务", "--priority", "p1", "--due", "2024-12-31", "--tag", "work", "--tag", "urgent"],
        )
        assert result.exit_code == 0
        assert "已创建" in result.output

    def test_add_invalid_date(self, isolated_env):
        """测试 add 命令无效日期."""
        result = runner.invoke(app, ["add", "任务", "--due", "invalid"])
        assert result.exit_code == 1
        assert "无效的日期格式" in result.output

    def test_list_command(self, isolated_env):
        """测试 list 命令."""
        # 先添加任务
        runner.invoke(app, ["add", "任务1"])
        runner.invoke(app, ["add", "任务2"])

        result = runner.invoke(app, ["list"])
        assert result.exit_code == 0

    def test_done_command(self, isolated_env):
        """测试 done 命令."""
        # 先添加任务
        runner.invoke(app, ["add", "任务"])

        # 标记完成
        result = runner.invoke(app, ["done", "1", "--yes"])
        assert result.exit_code == 0
        assert "已完成" in result.output

    def test_delete_command(self, isolated_env):
        """测试 delete 命令."""
        # 先添加任务
        runner.invoke(app, ["add", "任务"])

        # 删除任务
        result = runner.invoke(app, ["delete", "1", "--yes"])
        assert result.exit_code == 0
        assert "已删除" in result.output

    def test_edit_command(self, isolated_env):
        """测试 edit 命令."""
        # 先添加任务
        runner.invoke(app, ["add", "原任务"])

        # 编辑任务
        result = runner.invoke(app, ["edit", "1", "--desc", "新任务"])
        assert result.exit_code == 0
        assert "已更新" in result.output

    def test_stats_command(self, isolated_env):
        """测试 stats 命令."""
        result = runner.invoke(app, ["stats"])
        assert result.exit_code == 0
        assert "任务统计" in result.output


class TestIntegration:
    """集成测试."""

    def test_full_workflow(self, isolated_env):
        """测试完整工作流程."""
        # 1. 添加多个任务
        runner.invoke(app, ["add", "任务1", "-p", "p1"])
        runner.invoke(app, ["add", "任务2", "-p", "p2"])
        runner.invoke(app, ["add", "任务3", "-p", "p3"])

        # 2. 列出任务
        result = runner.invoke(app, ["list"])
        assert "任务1" in result.output
        assert "任务2" in result.output
        assert "任务3" in result.output

        # 3. 标记任务1完成
        runner.invoke(app, ["done", "1", "--yes"])

        # 4. 编辑任务2
        runner.invoke(app, ["edit", "2", "--desc", "更新的任务2"])

        # 5. 删除任务3
        runner.invoke(app, ["delete", "3", "--yes"])

        # 6. 查看统计
        result = runner.invoke(app, ["stats"])
        assert result.exit_code == 0

        # 7. 验证最终状态
        result = runner.invoke(app, ["list"])
        assert "任务1" in result.output  # 已完成
        assert "更新的任务2" in result.output  # 已编辑
        assert "任务3" not in result.output  # 已删除
