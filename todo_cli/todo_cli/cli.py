"""Typer CLI 主入口模块."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Annotated, List, Optional

import typer
from rich.console import Console

from .models import Priority, TaskFilter
from .task_store import TaskStore
from .utils import (
    confirm_action,
    create_task_table,
    parse_date,
    print_error,
    print_info,
    print_success,
    print_warning,
    validate_priority,
)

app = typer.Typer(
    name="todo",
    help="轻量级个人任务管理 CLI 工具",
    no_args_is_help=True,
    add_completion=True,
)
console = Console()


def get_store(data_file: Optional[Path] = None) -> TaskStore:
    """获取 TaskStore 实例."""
    return TaskStore(data_file)


@app.command()
def add(
    description: Annotated[str, typer.Argument(help="任务描述")],
    priority: Annotated[
        Priority,
        typer.Option("--priority", "-p", help="任务优先级 (p1/p2/p3)", case_sensitive=False),
    ] = Priority.P2,
    due: Annotated[Optional[str], typer.Option("--due", "-d", help="截止日期 (YYYY-MM-DD 或 MM-DD)")] = None,
    tag: Annotated[Optional[List[str]], typer.Option("--tag", "-t", help="标签 (可多次使用)")] = None,
) -> None:
    """添加新任务."""
    store = get_store()

    # 解析日期
    due_date = None
    if due:
        due_date = parse_date(due)
        if not due_date:
            print_error(f"无效的日期格式: {due}")
            raise typer.Exit(1)

    # 创建任务
    task = store.add(
        description=description,
        priority=priority,
        due_date=due_date,
        tags=tag or [],
    )

    print_success(f"任务 #{task.id} 已创建: {task.description}")

    if task.due_date:
        print_info(f"截止日期: {task.due_date.strftime('%Y-%m-%d')}")
    if task.tags:
        print_info(f"标签: {', '.join(task.tags)}")


@app.command()
def list(
    priority: Annotated[
        Optional[str],
        typer.Option("--priority", "-p", help="按优先级过滤 (p1/p2/p3)"),
    ] = None,
    tag: Annotated[Optional[str], typer.Option("--tag", "-t", help="按标签过滤")] = None,
    done: Annotated[
        Optional[bool],
        typer.Option("--done/--undone", help="按完成状态过滤"),
    ] = None,
    overdue: Annotated[bool, typer.Option("--overdue", help="仅显示逾期任务")] = False,
    sort_by: Annotated[
        str,
        typer.Option("--sort-by", "-s", help="排序方式 (id/due/priority/created)"),
    ] = "id",
) -> None:
    """列出所有任务."""
    store = get_store()

    # 验证并转换优先级
    filter_priority = None
    if priority:
        try:
            filter_priority = validate_priority(priority)
        except ValueError as e:
            print_error(str(e))
            raise typer.Exit(1)

    # 验证排序字段
    valid_sort_fields = ("id", "due", "priority", "created")
    if sort_by not in valid_sort_fields:
        print_error(f"无效的排序字段 '{sort_by}'，有效值为: {', '.join(valid_sort_fields)}")
        raise typer.Exit(1)

    # 构建过滤器
    filter_obj = TaskFilter(
        priority=filter_priority,
        tag=tag,
        done=done,
        overdue_only=overdue,
    )

    # 获取任务列表
    tasks = store.list_all(filter_obj=filter_obj, sort_by=sort_by)

    if not tasks:
        if overdue:
            print_info("没有逾期任务！")
        elif done is True:
            print_info("没有已完成的任务。")
        elif done is False:
            print_info("没有待办任务。")
        else:
            print_info("暂无任务，使用 'todo add' 添加新任务。")
        return

    # 显示任务表格
    title = "任务列表"
    if overdue:
        title = "⚠️ 逾期任务"
    elif done is True:
        title = "✅ 已完成任务"
    elif done is False:
        title = "⭕ 待办任务"

    table = create_task_table(tasks, title=title)
    console.print(table)
    console.print(f"\n[dim]共 {len(tasks)} 个任务[/dim]")


@app.command()
def done(
    task_ids: Annotated[List[int], typer.Argument(help="任务ID列表")],
    yes: Annotated[bool, typer.Option("--yes", "-y", help="跳过确认")] = False,
) -> None:
    """标记任务为完成."""
    if not task_ids:
        print_error("请提供至少一个任务ID")
        raise typer.Exit(1)

    store = get_store()

    # 显示将要标记的任务
    tasks_to_mark = []
    for task_id in task_ids:
        task = store.get(task_id)
        if task:
            tasks_to_mark.append(task)
        else:
            print_warning(f"任务 #{task_id} 不存在")

    if not tasks_to_mark:
        print_error("没有找到有效的任务")
        raise typer.Exit(1)

    # 显示任务列表
    console.print("\n[yellow]将要标记为完成的任务:[/yellow]")
    for task in tasks_to_mark:
        console.print(f"  #{task.id}: {task.description}")

    # 确认
    if not yes:
        if not confirm_action("确认标记这些任务为完成?"):
            print_info("操作已取消")
            raise typer.Exit(0)

    # 执行标记
    done_tasks, not_found = store.mark_done([t.id for t in tasks_to_mark])

    for task in done_tasks:
        print_success(f"任务 #{task.id} 已完成: {task.description}")

    if not_found:
        for task_id in not_found:
            print_warning(f"任务 #{task_id} 不存在")


@app.command()
def delete(
    task_ids: Annotated[List[int], typer.Argument(help="任务ID列表")],
    yes: Annotated[bool, typer.Option("--yes", "-y", help="跳过确认")] = False,
) -> None:
    """删除任务."""
    if not task_ids:
        print_error("请提供至少一个任务ID")
        raise typer.Exit(1)

    store = get_store()

    # 显示将要删除的任务
    tasks_to_delete = []
    for task_id in task_ids:
        task = store.get(task_id)
        if task:
            tasks_to_delete.append(task)
        else:
            print_warning(f"任务 #{task_id} 不存在")

    if not tasks_to_delete:
        print_error("没有找到有效的任务")
        raise typer.Exit(1)

    # 显示任务列表
    console.print("\n[red]将要删除的任务:[/red]")
    for task in tasks_to_delete:
        console.print(f"  #{task.id}: {task.description}")

    # 确认
    if not yes:
        if not confirm_action("确认删除这些任务? 此操作不可恢复!"):
            print_info("操作已取消")
            raise typer.Exit(0)

    # 执行删除
    deleted_tasks, not_found = store.delete([t.id for t in tasks_to_delete])

    for task in deleted_tasks:
        print_success(f"任务 #{task.id} 已删除: {task.description}")

    if not_found:
        for task_id in not_found:
            print_warning(f"任务 #{task_id} 不存在")


@app.command()
def edit(
    task_id: Annotated[int, typer.Argument(help="任务ID")],
    description: Annotated[Optional[str], typer.Option("--desc", help="新描述")] = None,
    priority: Annotated[
        Optional[str],
        typer.Option("--priority", "-p", help="新优先级 (p1/p2/p3)"),
    ] = None,
    due: Annotated[Optional[str], typer.Option("--due", "-d", help="新截止日期")] = None,
    tag: Annotated[Optional[List[str]], typer.Option("--tag", "-t", help="新标签 (替换现有)")] = None,
    add_tag: Annotated[Optional[List[str]], typer.Option("--add-tag", help="添加标签 (追加)")] = None,
    remove_due: Annotated[bool, typer.Option("--remove-due", help="移除截止日期")] = False,
) -> None:
    """编辑任务."""
    store = get_store()

    # 获取原任务
    task = store.get(task_id)
    if not task:
        print_error(f"任务 #{task_id} 不存在")
        raise typer.Exit(1)

    # 验证并转换优先级
    new_priority = None
    if priority:
        try:
            new_priority = validate_priority(priority)
        except ValueError as e:
            print_error(str(e))
            raise typer.Exit(1)

    # 解析日期
    new_due_date = None
    if due:
        new_due_date = parse_date(due)
        if not new_due_date:
            print_error(f"无效的日期格式: {due}")
            raise typer.Exit(1)

    # 处理标签
    new_tags = None
    add_tags = False
    if tag:
        new_tags = tag
    elif add_tag:
        new_tags = add_tag
        add_tags = True

    # 处理移除截止日期
    if remove_due:
        new_due_date = None

    # 检查是否有修改
    if not any([description, new_priority is not None, due is not None or remove_due, new_tags is not None]):
        print_warning("没有提供任何修改参数")
        print_info("可用的修改参数: --desc, --priority, --due, --tag, --add-tag, --remove-due")
        raise typer.Exit(0)

    # 执行编辑
    updated_task = store.edit(
        task_id=task_id,
        description=description,
        priority=new_priority,
        due_date=new_due_date,
        tags=new_tags,
        add_tags=add_tags,
    )

    if updated_task:
        print_success(f"任务 #{task_id} 已更新")
        console.print(f"\n[green]更新后的任务:[/green]")
        table = create_task_table([updated_task])
        console.print(table)


@app.command()
def export(
    output: Annotated[Path, typer.Argument(help="输出文件路径")],
    priority: Annotated[
        Optional[str],
        typer.Option("--priority", "-p", help="按优先级过滤"),
    ] = None,
    tag: Annotated[Optional[str], typer.Option("--tag", "-t", help="按标签过滤")] = None,
    done: Annotated[
        Optional[bool],
        typer.Option("--done/--undone", help="按完成状态过滤"),
    ] = None,
) -> None:
    """导出任务为CSV文件."""
    store = get_store()

    # 验证并转换优先级
    filter_priority = None
    if priority:
        try:
            filter_priority = validate_priority(priority)
        except ValueError as e:
            print_error(str(e))
            raise typer.Exit(1)

    # 构建过滤器
    filter_obj = TaskFilter(
        priority=filter_priority,
        tag=tag,
        done=done,
    )

    # 确保输出路径有.csv后缀
    if not output.suffix == ".csv":
        output = output.with_suffix(".csv")

    # 导出
    count = store.export_csv(output, filter_obj)

    print_success(f"已导出 {count} 个任务到: {output}")


@app.command()
def stats() -> None:
    """显示任务统计信息."""
    store = get_store()
    stats_data = store.get_stats()

    console.print("\n[bold cyan]📊 任务统计[/bold cyan]\n")

    # 创建统计表格
    from rich.table import Table

    table = Table(show_header=False, box=None)
    table.add_column("项目", style="cyan")
    table.add_column("数量", justify="right")

    table.add_row("总任务数", str(stats_data["total"]))
    table.add_row("待办任务", f"[yellow]{stats_data['pending']}[/yellow]")
    table.add_row("已完成", f"[green]{stats_data['done']}[/green]")
    table.add_row("已逾期", f"[red]{stats_data['overdue']}[/red]")

    console.print(table)
    console.print()


@app.command()
def clear(
    yes: Annotated[bool, typer.Option("--yes", "-y", help="跳过确认")] = False,
) -> None:
    """清除所有已完成的任务."""
    store = get_store()

    # 获取统计
    stats_data = store.get_stats()
    done_count = stats_data["done"]

    if done_count == 0:
        print_info("没有已完成的任务需要清除")
        raise typer.Exit(0)

    # 确认
    console.print(f"\n[yellow]将要清除 {done_count} 个已完成的任务[/yellow]")

    if not yes:
        if not confirm_action("确认清除?"):
            print_info("操作已取消")
            raise typer.Exit(0)

    # 执行清除
    cleared = store.clear_done()
    print_success(f"已清除 {cleared} 个已完成的任务")


@app.callback(invoke_without_command=True)
def main(
    ctx: typer.Context,
    version: Annotated[
        bool,
        typer.Option("--version", "-v", help="显示版本信息"),
    ] = False,
) -> None:
    """轻量级个人任务管理 CLI 工具.

    用于快速增删改查待办事项，支持优先级、截止日期和分类标签。
    """
    if version:
        from . import __version__

        console.print(f"[cyan]todo[/cyan] version [bold]{__version__}[/bold]")
        raise typer.Exit()

    if ctx.invoked_subcommand is None:
        console.print(ctx.get_help())


if __name__ == "__main__":
    app()
