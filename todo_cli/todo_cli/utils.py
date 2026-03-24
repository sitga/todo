"""工具函数模块."""

from datetime import datetime
from typing import Optional

from rich.console import Console
from rich.table import Table

from .models import Priority, Task, TaskStatus

console = Console()


def parse_date(date_str: str) -> Optional[datetime]:
    """解析日期字符串.

    支持的格式:
    - YYYY-MM-DD
    - YYYY/MM/DD
    - YYYY.MM.DD
    - MM-DD
    - MM/DD

    Args:
        date_str: 日期字符串

    Returns:
        datetime对象，解析失败返回None
    """
    if not date_str:
        return None

    formats = [
        "%Y-%m-%d",
        "%Y/%m/%d",
        "%Y.%m.%d",
        "%m-%d",
        "%m/%d",
    ]

    for fmt in formats:
        try:
            dt = datetime.strptime(date_str, fmt)
            # 如果是 MM-DD 或 MM/DD 格式，补全为当前年份
            if fmt in ("%m-%d", "%m/%d"):
                current_year = datetime.now().year
                dt = dt.replace(year=current_year)
            return dt.replace(hour=23, minute=59, second=59)
        except ValueError:
            continue

    return None


def format_date(dt: Optional[datetime]) -> str:
    """格式化日期显示.

    Args:
        dt: datetime对象

    Returns:
        格式化后的日期字符串
    """
    if not dt:
        return "-"
    return dt.strftime("%m-%d")


def get_priority_style(priority: Priority) -> str:
    """获取优先级对应的样式.

    Args:
        priority: 优先级

    Returns:
        Rich样式字符串
    """
    styles = {
        Priority.P1: "bold red",
        Priority.P2: "bold yellow",
        Priority.P3: "bold green",
    }
    return styles.get(priority, "white")


def get_priority_emoji(priority: Priority) -> str:
    """获取优先级对应的表情符号.

    Args:
        priority: 优先级

    Returns:
        表情符号
    """
    emojis = {
        Priority.P1: "🔴",
        Priority.P2: "🟡",
        Priority.P3: "🟢",
    }
    return emojis.get(priority, "⚪")


def get_status_emoji(status: TaskStatus) -> str:
    """获取状态对应的表情符号.

    Args:
        status: 任务状态

    Returns:
        表情符号
    """
    emojis = {
        TaskStatus.PENDING: "⭕",
        TaskStatus.DONE: "✅",
        TaskStatus.OVERDUE: "⚠️",
    }
    return emojis.get(status, "⭕")


def format_tags(tags: list[str]) -> str:
    """格式化标签显示.

    Args:
        tags: 标签列表

    Returns:
        格式化后的标签字符串
    """
    if not tags:
        return "-"
    return ", ".join(f"[cyan]#{tag}[/cyan]" for tag in tags)


def create_task_table(tasks: list[Task], title: str = "任务列表") -> Table:
    """创建任务表格.

    Args:
        tasks: 任务列表
        title: 表格标题

    Returns:
        Rich表格对象
    """
    table = Table(title=title, show_header=True, header_style="bold magenta")

    table.add_column("ID", style="dim", width=4, justify="center")
    table.add_column("状态", width=4, justify="center")
    table.add_column("优先级", width=6, justify="center")
    table.add_column("截止日期", width=8, justify="center")
    table.add_column("描述", min_width=30)
    table.add_column("标签", width=15)

    for task in tasks:
        status_emoji = get_status_emoji(task.status)
        priority_emoji = get_priority_emoji(task.priority)
        due_str = format_date(task.due_date)

        # 逾期任务高亮显示
        if task.status == TaskStatus.OVERDUE:
            due_str = f"[red]{due_str}[/red]"

        table.add_row(
            str(task.id),
            status_emoji,
            f"{priority_emoji} {task.priority.value}",
            due_str,
            task.description,
            format_tags(task.tags),
        )

    return table


def print_success(message: str) -> None:
    """打印成功消息.

    Args:
        message: 消息内容
    """
    console.print(f"[green]✓ {message}[/green]")


def print_error(message: str) -> None:
    """打印错误消息.

    Args:
        message: 消息内容
    """
    console.print(f"[red]✗ {message}[/red]")


def print_warning(message: str) -> None:
    """打印警告消息.

    Args:
        message: 消息内容
    """
    console.print(f"[yellow]⚠ {message}[/yellow]")


def print_info(message: str) -> None:
    """打印信息消息.

    Args:
        message: 消息内容
    """
    console.print(f"[blue]ℹ {message}[/blue]")


def confirm_action(message: str) -> bool:
    """确认操作.

    Args:
        message: 确认提示消息

    Returns:
        用户是否确认
    """
    response = console.input(f"[yellow]{message} (y/n): [/yellow]").strip().lower()
    return response in ("y", "yes", "是")


def validate_priority(value: str) -> Priority:
    """验证并转换优先级字符串.

    Args:
        value: 优先级字符串

    Returns:
        Priority枚举值

    Raises:
        ValueError: 无效的优先级值
    """
    try:
        return Priority(value.lower())
    except ValueError:
        valid_values = ", ".join([p.value for p in Priority])
        raise ValueError(f"无效的优先级 '{value}'，有效值为: {valid_values}")
