# Todo CLI

A lightweight personal task management CLI tool built with Python + Typer.

## Features

- Add, list, edit, delete tasks
- Priority levels (p1/p2/p3) with color coding
- Due dates with overdue detection
- Tags for categorization
- CSV export
- Colored terminal output
- Data persistence in `~/.todo/tasks.json`

## Installation

### From Source

```bash
# Clone the repository
git clone https://github.com/yourusername/todo-cli.git
cd todo-cli

# Install in development mode
pip install -e .

# Or install with dev dependencies
pip install -e ".[dev]"
```

### Using pip

```bash
pip install todo-cli
```

## Usage

### Add a Task

```bash
# Basic task
todo add "Buy groceries"

# With priority (p1=high, p2=medium, p3=low)
todo add "Finish project report" -p p1

# With due date
todo add "Submit assignment" --due 2024-12-31

# With tags
todo add "Review PR" -t work -t urgent

# Combined
todo add "Complete feature" -p p1 --due 2024-12-31 -t work -t development
```

### List Tasks

```bash
# List all pending tasks
todo list

# List all tasks including completed
todo list --all

# Filter by priority
todo list -p p1

# Filter by tag
todo list --tag work

# Filter by completion status
todo list --done
todo list --not-done

# Sort by due date or priority
todo list --sort-by due
todo list --sort-by priority

# Combined filters
todo list -p p1 --sort-by due
```

### Mark Tasks as Done

```bash
# Mark single task
todo done 1

# Mark multiple tasks
todo done 1 3 5

# Skip confirmation
todo done 1 3 5 -y
```

### Delete Tasks

```bash
# Delete single task
todo delete 1

# Delete multiple tasks
todo delete 1 3 5

# Skip confirmation
todo delete 1 3 5 -y
```

### Edit Tasks

```bash
# Edit description
todo edit 1 -d "New description"

# Change priority
todo edit 1 -p p1

# Change due date
todo edit 1 --due 2024-12-31

# Remove due date
todo edit 1 --due none

# Change tags
todo edit 1 -t work -t meeting

# Combined edits
todo edit 1 -d "Updated task" -p p1 --due 2024-12-31
```

### Export Tasks

```bash
# Export to default file (tasks.csv)
todo export

# Export to specific file
todo export -o my_tasks.csv
```

### Version

```bash
todo version
```

## Example Output

### List Tasks

```
┏━━━━┳━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━┳━━━━━━━━━━━━━━┳━━━━━━━━━━━┓
┃ ID ┃ Status ┃ Description                        ┃ Priority ┃ Due          ┃ Tags      ┃
┡━━━━╇━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━╇━━━━━━━━━━━━━━╇━━━━━━━━━━━┩
│ 1  │ ○      │ Finish project report [OVERDUE]    │ p1       │ 2024-01-01   │ #work     │
│ 2  │ ○      │ Buy groceries                      │ p2       │ 2024-12-31   │ #personal │
│ 3  │ ✓      │ Submit assignment                  │ p1       │ 2024-01-15   │ #school   │
└────┴────────┴────────────────────────────────────┴──────────┴──────────────┴───────────┘

Total: 3 task(s)
```

### Add Task

```
✓ Task added: [1] Buy groceries
```

### Mark Done

```
Tasks to mark as done:
  [1] Buy groceries
  [2] Clean house
Are you sure? [Y/n]: y
✓ Marked 2 task(s) as done.
```

## Data Storage

Tasks are stored in `~/.todo/tasks.json`:

```json
[
  {
    "id": 1,
    "description": "Buy groceries",
    "priority": "p2",
    "due": "2024-12-31",
    "tags": ["personal"],
    "done": false,
    "created_at": "2024-01-01T10:00:00",
    "completed_at": null
  }
]
```

## Development

### Run Tests

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Run tests with coverage
pytest --cov=todo_cli
```

### Code Formatting

```bash
# Format code with Black
black src tests
```

## Project Structure

```
todo-cli/
├── src/
│   └── todo_cli/
│       ├── __init__.py
│       ├── __main__.py
│       ├── cli.py           # Typer CLI commands
│       └── task_store.py    # Task model and persistence
├── tests/
│   ├── __init__.py
│   ├── test_cli.py
│   └── test_task_store.py
├── pyproject.toml
└── README.md
```

## License

MIT License
