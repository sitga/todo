"""Todo CLI - Command Line Interface."""

import typer
from typing import Optional, List
from pathlib import Path

from .task_store import TaskStore, Task
from . import __version__

app = typer.Typer(
    name="todo",
    help="A lightweight personal task management CLI tool.",
    add_completion=False,
)

store = TaskStore()


def get_priority_color(priority: str) -> str:
    colors = {"p1": "red", "p2": "yellow", "p3": "green"}
    return colors.get(priority, "white")


def format_task(task: Task, show_id: bool = True) -> str:
    from rich.console import Console
    from rich.text import Text
    
    console = Console()
    text = Text()
    
    if show_id:
        text.append(f"[{task.id}] ", style="cyan")
    
    status = "✓" if task.done else "○"
    if task.done:
        text.append(f"{status} ", style="green")
        text.append(task.description, style="dim strike")
    else:
        text.append(f"{status} ")
        if task.is_overdue():
            text.append(task.description, style="red")
            text.append(" [OVERDUE]", style="red bold")
        else:
            text.append(task.description)
    
    priority_color = get_priority_color(task.priority)
    text.append(f" [{task.priority}]", style=priority_color)
    
    if task.due:
        due_str = task.due
        if task.is_overdue() and not task.done:
            text.append(f" 📅 {due_str}", style="red")
        else:
            text.append(f" 📅 {due_str}", style="blue")
    
    if task.tags:
        tags_str = " ".join(f"#{tag}" for tag in task.tags)
        text.append(f" {tags_str}", style="magenta")
    
    return text


@app.command()
def add(
    description: str = typer.Argument(..., help="Task description"),
    priority: str = typer.Option("p2", "-p", "--priority", help="Priority level: p1/p2/p3"),
    due: Optional[str] = typer.Option(None, "--due", help="Due date (YYYY-MM-DD)"),
    tag: List[str] = typer.Option([], "--tag", "-t", help="Tags for the task"),
):
    """Add a new task."""
    try:
        task = store.add_task(
            description=description,
            priority=priority,
            due=due,
            tags=tag,
        )
        typer.secho(f"✓ Task added: ", fg="green", nl=False)
        typer.echo(f"[{task.id}] {task.description}")
    except ValueError as e:
        typer.secho(f"Error: {e}", fg="red", err=True)
        raise typer.Exit(1)


@app.command("list")
def list_tasks(
    priority: Optional[str] = typer.Option(None, "-p", "--priority", help="Filter by priority"),
    tag: Optional[str] = typer.Option(None, "--tag", help="Filter by tag"),
    done: Optional[bool] = typer.Option(None, "--done/--not-done", help="Filter by completion status"),
    sort_by: Optional[str] = typer.Option(None, "--sort-by", help="Sort by: due/priority"),
    all_tasks: bool = typer.Option(False, "--all", "-a", help="Show all tasks including completed"),
):
    """List all tasks."""
    from rich.console import Console
    from rich.table import Table
    
    if all_tasks:
        done = None
    
    try:
        tasks = store.list_tasks(
            priority=priority,
            tag=tag,
            done=done,
            sort_by=sort_by,
        )
    except Exception as e:
        typer.secho(f"Error: {e}", fg="red", err=True)
        raise typer.Exit(1)

    if not tasks:
        typer.secho("No tasks found.", fg="yellow")
        return

    console = Console()
    table = Table(show_header=True, header_style="bold")
    table.add_column("ID", style="cyan", width=4)
    table.add_column("Status", width=6)
    table.add_column("Description")
    table.add_column("Priority", width=8)
    table.add_column("Due", width=12)
    table.add_column("Tags")

    for task in tasks:
        status = "✓" if task.done else "○"
        status_style = "green" if task.done else "white"
        
        desc = task.description
        if task.is_overdue() and not task.done:
            desc = f"{desc} [OVERDUE]"
        
        priority_color = get_priority_color(task.priority)
        
        due_str = task.due or "-"
        if task.is_overdue() and not task.done:
            due_str = f"[red]{task.due}[/red]"
        
        tags_str = " ".join(f"#{t}" for t in task.tags) if task.tags else "-"
        
        table.add_row(
            str(task.id),
            f"[{status_style}]{status}[/{status_style}]",
            desc,
            f"[{priority_color}]{task.priority}[/{priority_color}]",
            due_str,
            tags_str,
        )

    console.print(table)
    typer.secho(f"\nTotal: {len(tasks)} task(s)", fg="blue")


@app.command()
def done(
    task_ids: List[int] = typer.Argument(..., help="Task IDs to mark as done"),
    yes: bool = typer.Option(False, "-y", "--yes", help="Skip confirmation"),
):
    """Mark task(s) as completed."""
    if not yes:
        tasks_to_complete = []
        for tid in task_ids:
            task = store.get_task(tid)
            if task:
                tasks_to_complete.append(task)
            else:
                typer.secho(f"Warning: Task {tid} not found.", fg="yellow")
        
        if not tasks_to_complete:
            typer.secho("No valid tasks to mark as done.", fg="yellow")
            return
        
        typer.echo("Tasks to mark as done:")
        for task in tasks_to_complete:
            typer.echo(f"  [{task.id}] {task.description}")
        
        confirm = typer.confirm("Are you sure?", default=True)
        if not confirm:
            typer.secho("Cancelled.", fg="yellow")
            raise typer.Exit(0)

    completed = store.mark_done(task_ids)
    if completed:
        typer.secho(f"✓ Marked {len(completed)} task(s) as done.", fg="green")
    else:
        typer.secho("No tasks were marked as done.", fg="yellow")


@app.command()
def delete(
    task_ids: List[int] = typer.Argument(..., help="Task IDs to delete"),
    yes: bool = typer.Option(False, "-y", "--yes", help="Skip confirmation"),
):
    """Delete task(s)."""
    if not yes:
        tasks_to_delete = []
        for tid in task_ids:
            task = store.get_task(tid)
            if task:
                tasks_to_delete.append(task)
            else:
                typer.secho(f"Warning: Task {tid} not found.", fg="yellow")
        
        if not tasks_to_delete:
            typer.secho("No valid tasks to delete.", fg="yellow")
            return
        
        typer.echo("Tasks to delete:")
        for task in tasks_to_delete:
            typer.echo(f"  [{task.id}] {task.description}")
        
        confirm = typer.confirm("Are you sure?", default=True)
        if not confirm:
            typer.secho("Cancelled.", fg="yellow")
            raise typer.Exit(0)

    deleted = store.delete_tasks(task_ids)
    if deleted:
        typer.secho(f"✓ Deleted {len(deleted)} task(s).", fg="green")
    else:
        typer.secho("No tasks were deleted.", fg="yellow")


@app.command()
def edit(
    task_id: int = typer.Argument(..., help="Task ID to edit"),
    description: Optional[str] = typer.Option(None, "-d", "--description", help="New description"),
    priority: Optional[str] = typer.Option(None, "-p", "--priority", help="New priority: p1/p2/p3"),
    due: Optional[str] = typer.Option(None, "--due", help="New due date (YYYY-MM-DD), use 'none' to remove"),
    tag: Optional[List[str]] = typer.Option(None, "--tag", "-t", help="New tags (replaces existing)"),
):
    """Edit an existing task."""
    if due and due.lower() == "none":
        due = ""
    
    try:
        task = store.edit_task(
            task_id=task_id,
            description=description,
            priority=priority,
            due=due,
            tags=tag,
        )
        if task:
            typer.secho(f"✓ Task updated: ", fg="green", nl=False)
            typer.echo(f"[{task.id}] {task.description}")
        else:
            typer.secho(f"Error: Task {task_id} not found.", fg="red", err=True)
            raise typer.Exit(1)
    except ValueError as e:
        typer.secho(f"Error: {e}", fg="red", err=True)
        raise typer.Exit(1)


@app.command()
def export(
    output: str = typer.Option("tasks.csv", "-o", "--output", help="Output file path"),
):
    """Export tasks to CSV format."""
    try:
        store.export_csv(output)
        typer.secho(f"✓ Tasks exported to {output}", fg="green")
    except Exception as e:
        typer.secho(f"Error: {e}", fg="red", err=True)
        raise typer.Exit(1)


@app.command()
def version():
    """Show version information."""
    typer.echo(f"todo-cli version {__version__}")


def main():
    app()


if __name__ == "__main__":
    main()
