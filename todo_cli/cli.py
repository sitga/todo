import typer
from datetime import date
from typing import List, Optional
from rich.console import Console
from rich.table import Table
from rich.theme import Theme

from .task_store import TaskStore, Priority, Task

custom_theme = Theme(
    {
        "p1": "bold red",
        "p2": "bold yellow",
        "p3": "bold green",
        "overdue": "bold red reverse",
        "done": "dim",
    }
)

app = typer.Typer(
    name="todo",
    help="轻量个人任务管理 CLI 工具",
    add_completion=False,
)
console = Console(theme=custom_theme)
store = TaskStore()


def validate_priority(value: Optional[str]) -> Optional[Priority]:
    if value is None:
        return None
    try:
        return Priority(value.lower())
    except ValueError:
        raise typer.BadParameter("优先级只能是 p1, p2, p3")


def validate_date(value: Optional[str]) -> Optional[date]:
    if value is None:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise typer.BadParameter("日期格式必须是 YYYY-MM-DD")


@app.command()
def add(
    description: str = typer.Argument(..., help="任务描述"),
    priority: Optional[str] = typer.Option(
        None, "--priority", "-p", help="优先级 (p1, p2, p3)"
    ),
    due: Optional[str] = typer.Option(
        None, "--due", "-d", help="截止日期 (YYYY-MM-DD)"
    ),
    tag: Optional[List[str]] = typer.Option(
        None, "--tag", "-t", help="分类标签（可多次使用）"
    ),
):
    """添加新任务"""
    prio = validate_priority(priority) or Priority.P3
    due_date = validate_date(due)
    tags = tag or []

    task = store.add_task(description, prio, due_date, tags)
    console.print(f"[green]✓ 任务已添加，ID: {task.id}[/green]")


@app.command(name="list")
def list_tasks(
    priority: Optional[str] = typer.Option(
        None, "--priority", "-p", help="按优先级过滤"
    ),
    tag: Optional[str] = typer.Option(None, "--tag", "-t", help="按标签过滤"),
    done: Optional[bool] = typer.Option(None, "--done", help="按完成状态过滤"),
    sort_by: Optional[str] = typer.Option(
        None, "--sort-by", "-s", help="排序方式 (due/priority)"
    ),
    show_all: bool = typer.Option(
        False, "--all", "-a", help="显示所有任务（包括已完成）"
    ),
):
    """列出任务"""
    prio = validate_priority(priority)
    filter_done = done if done is not None else (None if show_all else False)

    tasks = store.list_tasks(priority=prio, tag=tag, done=filter_done, sort_by=sort_by)

    if not tasks:
        console.print("[yellow]没有找到符合条件的任务[/yellow]")
        return

    table = Table(show_header=True, header_style="bold magenta")
    table.add_column("ID", style="dim", width=6)
    table.add_column("状态", width=8)
    table.add_column("优先级", width=10)
    table.add_column("描述", min_width=20)
    table.add_column("截止日期", width=12)
    table.add_column("标签", width=15)

    for task in tasks:
        status = "✅" if task.done else "⚠️" if task.is_overdue() else "○"
        priority_style = task.priority.value

        description_text = task.description
        if task.done:
            description_text = f"[s]{description_text}[/s]"

        due_text = task.due_date.isoformat() if task.due_date else ""
        if task.is_overdue():
            due_text = f"[overdue]{due_text}[/overdue]"

        tags_text = ",".join(task.tags)

        table.add_row(
            str(task.id),
            status,
            f"[{priority_style}]{task.priority.value}[/{priority_style}]",
            description_text,
            due_text,
            tags_text,
        )

    console.print(table)


@app.command()
def done(
    task_ids: List[int] = typer.Argument(..., help="任务 ID 列表"),
    force: bool = typer.Option(False, "--force", "-f", help="跳过确认提示"),
):
    """标记任务为完成"""
    if not force:
        id_list = ", ".join(map(str, task_ids))
        confirm = typer.confirm(f"确定要标记任务 {id_list} 为完成吗？")
        if not confirm:
            console.print("[yellow]操作已取消[/yellow]")
            return

    marked = store.mark_done(task_ids)
    if marked:
        console.print(f"[green]✓ 已标记 {len(marked)} 个任务为完成[/green]")
    else:
        console.print("[yellow]没有找到可标记的任务[/yellow]")


@app.command()
def delete(
    task_ids: List[int] = typer.Argument(..., help="任务 ID 列表"),
    force: bool = typer.Option(False, "--force", "-f", help="跳过确认提示"),
):
    """删除任务"""
    if not force:
        id_list = ", ".join(map(str, task_ids))
        confirm = typer.confirm(f"确定要删除任务 {id_list} 吗？")
        if not confirm:
            console.print("[yellow]操作已取消[/yellow]")
            return

    deleted = store.delete_task(task_ids)
    if deleted:
        console.print(f"[green]✓ 已删除 {len(deleted)} 个任务[/green]")
    else:
        console.print("[yellow]没有找到可删除的任务[/yellow]")


@app.command()
def edit(
    task_id: int = typer.Argument(..., help="任务 ID"),
    description: Optional[str] = typer.Option(
        None, "--description", "-d", help="新的任务描述"
    ),
    priority: Optional[str] = typer.Option(
        None, "--priority", "-p", help="新的优先级 (p1, p2, p3)"
    ),
    due: Optional[str] = typer.Option(None, "--due", help="新的截止日期"),
    tag: Optional[List[str]] = typer.Option(None, "--tag", "-t", help="新的标签列表"),
    clear_tags: bool = typer.Option(False, "--clear-tags", help="清除所有标签"),
):
    """编辑已有任务"""
    task = store.get_task(task_id)
    if not task:
        console.print(f"[red]✗ 任务 {task_id} 不存在[/red]")
        raise typer.Exit(1)

    new_priority = validate_priority(priority)
    new_due = validate_date(due)
    new_tags = tag if tag is not None else (task.tags if not clear_tags else [])

    updated_task = store.edit_task(
        task_id=task_id,
        description=description,
        priority=new_priority,
        due_date=new_due,
        tags=new_tags,
    )

    if updated_task:
        console.print(f"[green]✓ 任务 {task_id} 已更新[/green]")
    else:
        console.print(f"[red]✗ 更新任务失败[/red]")


@app.command()
def export(
    output: str = typer.Argument("tasks.csv", help="输出文件路径"),
):
    """导出任务为 CSV 格式"""
    store.export_csv(output)
    console.print(f"[green]✓ 任务已导出到: {output}[/green]")


def main():
    app()


if __name__ == "__main__":
    main()
