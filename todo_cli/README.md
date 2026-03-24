# Todo CLI

轻量级个人任务管理 CLI 工具，基于 Python + Typer 构建。用于快速增删改查待办事项，支持优先级、截止日期和分类标签。

## 功能特性

- ✅ **任务管理**：添加、列出、编辑、删除任务
- 🏷️ **优先级支持**：P1（高）、P2（中）、P3（低）三级优先级
- 📅 **截止日期**：支持设置任务截止日期，自动检测逾期任务
- 🏷️ **标签系统**：支持多标签分类管理
- 📊 **统计功能**：查看任务完成情况统计
- 📤 **CSV导出**：支持将任务导出为 CSV 格式
- 🎨 **彩色输出**：使用 Rich 库提供美观的终端输出

## 安装

### 方式一：pip 安装（推荐）

```bash
# 克隆仓库
git clone https://github.com/example/todo-cli.git
cd todo-cli

# 安装
pip install -e .

# 或安装开发依赖
pip install -e ".[dev]"
```

### 方式二：直接使用

```bash
# 安装依赖
pip install typer rich pydantic

# 运行
python -m todo_cli.cli
```

## 使用说明

### 添加任务

```bash
# 基础用法
todo add "完成项目文档"

# 带优先级
todo add "紧急修复Bug" -p p1

# 带截止日期
todo add "提交周报" --due 2024-12-31

# 带标签
todo add "学习Python" --tag study --tag python

# 完整示例
todo add "重要会议" -p p1 -d 2024-12-25 -t work -t meeting
```

### 列出任务

```bash
# 列出所有任务
todo list

# 按优先级过滤
todo list -p p1
todo list --priority p2

# 按标签过滤
todo list -t work

# 仅显示已完成任务
todo list --done

# 仅显示待办任务
todo list --undone

# 仅显示逾期任务
todo list --overdue

# 按截止日期排序
todo list --sort-by due

# 按优先级排序
todo list -s priority
```

### 标记完成

```bash
# 标记单个任务完成
todo done 1

# 标记多个任务完成
todo done 1 3 5

# 跳过确认
todo done 1 --yes
```

### 删除任务

```bash
# 删除单个任务
todo delete 1

# 批量删除
todo delete 1 2 3

# 跳过确认
todo delete 1 -y
```

### 编辑任务

```bash
# 修改描述
todo edit 1 --desc "新的任务描述"

# 修改优先级
todo edit 1 -p p1

# 修改截止日期
todo edit 1 --due 2024-12-31

# 替换标签
todo edit 1 --tag newtag1 --tag newtag2

# 追加标签
todo edit 1 --add-tag extratag

# 移除截止日期
todo edit 1 --remove-due
```

### 导出任务

```bash
# 导出所有任务
todo export tasks.csv

# 导出特定优先级的任务
todo export high_priority.csv -p p1

# 导出特定标签的任务
todo export work_tasks.csv -t work

# 导出已完成的任务
todo export completed.csv --done
```

### 统计信息

```bash
todo stats
```

输出示例：
```
📊 任务统计

总任务数    10
待办任务     5
已完成       4
已逾期       1
```

### 清除已完成任务

```bash
# 清除所有已完成的任务
todo clear

# 跳过确认
todo clear --yes
```

### 其他命令

```bash
# 显示版本
todo --version

# 显示帮助
todo --help
todo add --help
```

## 命令速查表

| 命令 | 说明 | 示例 |
|------|------|------|
| `add` | 添加任务 | `todo add "任务描述" -p p1 -d 2024-12-31 -t tag` |
| `list` | 列出任务 | `todo list -p p1 -t work --done` |
| `done` | 标记完成 | `todo done 1 2 3` |
| `delete` | 删除任务 | `todo delete 1` |
| `edit` | 编辑任务 | `todo edit 1 --desc "新描述"` |
| `export` | 导出CSV | `todo export tasks.csv` |
| `stats` | 统计信息 | `todo stats` |
| `clear` | 清除已完成 | `todo clear` |

## 项目结构

```
todo_cli/
├── todo_cli/
│   ├── __init__.py      # 包初始化
│   ├── cli.py           # Typer CLI 主入口
│   ├── models.py        # Pydantic 数据模型
│   ├── task_store.py    # 任务存储管理
│   └── utils.py         # 工具函数
├── tests/
│   ├── __init__.py
│   └── test_cli.py      # 单元测试
├── pyproject.toml       # 项目配置
└── README.md           # 使用说明
```

## 数据存储

任务数据默认存储在 `~/.todo/tasks.json`，可以通过环境变量自定义：

```bash
export TODO_DATA_FILE=/path/to/custom/tasks.json
todo list
```

或使用 `--data-file` 参数：

```bash
todo --data-file /path/to/tasks.json list
```

## 开发

### 运行测试

```bash
# 运行所有测试
pytest

# 运行特定测试
pytest tests/test_cli.py::TestCLI::test_add_command

# 带覆盖率报告
pytest --cov=todo_cli
```

### 代码格式化

```bash
# 使用 Black 格式化
black todo_cli tests

# 使用 Ruff 检查
ruff check todo_cli tests

# 类型检查
mypy todo_cli
```

## 技术栈

- **Python 3.9+**: 编程语言
- **Typer**: CLI 框架，基于 Click
- **Rich**: 终端美化输出
- **Pydantic**: 数据验证和序列化
- **pytest**: 单元测试框架

## 优先级颜色说明

| 优先级 | 颜色 | 说明 |
|--------|------|------|
| P1 | 🔴 红色 | 高优先级，紧急任务 |
| P2 | 🟡 黄色 | 中优先级，普通任务 |
| P3 | 🟢 绿色 | 低优先级，可延后任务 |

## 状态图标说明

| 状态 | 图标 | 说明 |
|------|------|------|
| 待办 | ⭕ | 未完成 |
| 已完成 | ✅ | 已完成 |
| 逾期 | ⚠️ | 已过期 |

## 许可证

MIT License

## 贡献

欢迎提交 Issue 和 Pull Request！
