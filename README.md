# Todo CLI - 轻量个人任务管理工具

一个基于 Python + Typer 构建的轻量级个人任务管理命令行工具，支持快速增删改查待办事项。

## 功能特性

- ✅ **子命令设计**: add、list、done、delete、edit、export
- 🎯 **优先级管理**: p1（最高）、p2、p3（默认）
- 📅 **截止日期**: 支持 YYYY-MM-DD 格式的截止日期，自动标记逾期
- 🏷️ **分类标签**: 支持多标签分类和过滤
- 🎨 **彩色输出**: 使用 Rich 库实现美观的彩色终端输出
- 💾 **本地持久化**: 数据存储在 `~/.todo/tasks.json`
- 📊 **CSV 导出**: 支持将任务导出为 CSV 格式

## 安装方式

### 方式一：开发模式安装

```bash
# 克隆或下载项目后，在项目目录执行
pip install -e .
```

### 方式二：打包安装

```bash
pip install build
python -m build
pip install dist/todo_cli-0.1.0-py3-none-any.whl
```

## 使用示例

### 添加任务

```bash
# 添加一个高优先级任务，带有截止日期和标签
todo add "完成项目报告" -p p1 --due 2026-04-15 -t work -t urgent

# 添加普通任务
todo add "购买生活用品" -t personal
```

### 查看任务列表

```bash
# 查看所有未完成任务
todo list

# 查看所有任务（包括已完成）
todo list --all

# 按优先级过滤
todo list --priority p1

# 按标签过滤
todo list --tag work

# 按截止日期排序
todo list --sort-by due

# 按优先级排序（p1 优先）
todo list --sort-by priority
```

### 标记完成

```bash
# 标记单个任务完成（带确认）
todo done 1

# 批量标记完成（跳过确认）
todo done 2 3 5 --force
```

### 删除任务

```bash
# 删除单个任务
todo delete 1

# 批量删除
todo delete 2 3 -f
```

### 编辑任务

```bash
# 修改任务描述和优先级
todo edit 1 -d "新的任务描述" -p p2

# 修改截止日期
todo edit 2 --due 2026-04-20

# 清除所有标签
todo edit 3 --clear-tags
```

### 导出任务

```bash
# 导出到默认文件 tasks.csv
todo export

# 导出到指定文件
todo export my_tasks.csv
```

### 查看帮助

```bash
# 查看全局帮助
todo --help

# 查看子命令帮助
todo add --help
todo list --help
```

## 项目结构

```
todo/
├── todo_cli/
│   ├── __init__.py      # 包初始化文件
│   ├── cli.py           # CLI 命令定义和用户交互层
│   └── task_store.py    # 任务存储核心逻辑
├── tests/
│   ├── __init__.py
│   └── test_tasks.py    # 单元测试
├── pyproject.toml       # 项目配置和依赖
└── README.md            # 使用说明
```

## 核心模块说明

### task_store.py

包含核心数据结构和业务逻辑：

- `Priority` 枚举: 定义优先级级别
- `Task` 数据类: 表示单个任务，支持逾期检查
- `TaskStore` 类: 任务管理和持久化层，提供：
  - `add_task()`: 添加新任务
  - `get_task()`: 获取单个任务
  - `list_tasks()`: 列出任务（支持过滤和排序）
  - `mark_done()`: 标记任务完成
  - `delete_task()`: 删除任务
  - `edit_task()`: 编辑任务
  - `export_csv()`: 导出为 CSV

### cli.py

Typer CLI 接口层：

- 使用 Typer 实现类型安全的参数解析
- 使用 Rich 实现彩色终端输出和表格显示
- 包含所有子命令的实现和交互逻辑

## 运行测试

使用 pytest 运行单元测试：

```bash
python -m pytest tests/ -v
```

## 代码格式化

使用 Black 进行代码格式化：

```bash
python -m black todo_cli/ tests/
```

## 数据存储位置

任务数据默认存储在：

- Windows: `C:\Users\<用户名>\.todo\tasks.json`
- macOS/Linux: `~/.todo/tasks.json`

## 开发依赖

- `typer[all]`: CLI 框架
- `rich`: 终端格式化库
- `pytest`: 测试框架
- `black`: 代码格式化工具

## License

MIT
