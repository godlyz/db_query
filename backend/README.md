# 数据库查询工具 - 后端

FastAPI 后端服务，提供数据库连接管理、元数据查询、SQL 执行和自然语言转 SQL 功能。

## 功能特性

- 🔌 **数据库连接管理**: 支持添加、删除、测试 PostgreSQL 数据库连接
- 📊 **元数据查询**: 自动获取数据库表结构、字段信息、主键外键关系
- 🔍 **SQL 查询执行**: 安全的 SQL 查询执行（仅支持 SELECT 语句）
- 🤖 **自然语言转 SQL**: 使用 OpenAI API 将自然语言转换为 SQL
- 📝 **查询历史**: 保存和管理查询历史记录
- 🛡️ **安全验证**: SQL 注入防护，查询限制（自动添加 LIMIT 1000）

## 技术栈

- **Python**: 3.12+
- **Web 框架**: FastAPI 0.104+
- **数据库**: SQLite (本地存储) + PostgreSQL (远程查询)
- **ORM**: SQLModel (SQLAlchemy + Pydantic)
- **SQL 解析**: sqlglot
- **异步驱动**: asyncpg (PostgreSQL)
- **AI 集成**: OpenAI SDK

## 安装和运行

### 环境要求

- Python 3.12 或更高版本
- PostgreSQL 数据库（用于连接和查询）
- OpenAI API Key（用于自然语言转 SQL 功能）

### 安装依赖

```bash
# 使用 uv (推荐)
uv sync

# 或使用 pip
pip install -e .
```

### 环境配置

1. 复制环境变量模板：
```bash
cp .env.example .env
```

2. 编辑 `.env` 文件，设置必要的环境变量：
```env
# OpenAI API Key (用于自然语言转 SQL)
OPENAI_API_KEY=your_openai_api_key_here

# 数据库文件路径 (可选，默认为 ~/.db_query/db_query.db)
DATABASE_URL=sqlite:///path/to/your/database.db
```

### 初始化数据库

```bash
# 运行数据库迁移
alembic upgrade head
```

### 启动开发服务器

```bash
# 启动 FastAPI 开发服务器
uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

服务将在 `http://localhost:8000` 启动。

## API 文档

启动服务后，可以通过以下地址访问 API 文档：

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## 核心 API 端点

### 数据库连接管理

```bash
# 添加或更新数据库连接
PUT /api/v1/dbs/{db_name}
Content-Type: application/json

{
  "connectionString": "postgresql://user:password@host:port/database"
}
```

```bash
# 获取所有数据库连接
GET /api/v1/dbs
```

```bash
# 获取特定数据库的元数据
GET /api/v1/dbs/{db_name}
```

```bash
# 删除数据库连接
DELETE /api/v1/dbs/{db_name}
```

```bash
# 刷新数据库元数据缓存
POST /api/v1/dbs/{db_name}/refresh
```

### SQL 查询执行

```bash
# 执行 SQL 查询
POST /api/v1/dbs/{db_name}/query
Content-Type: application/json

{
  "query": "SELECT * FROM users LIMIT 10",
  "source": "manual"
}
```

```bash
# 自然语言转 SQL 并执行
POST /api/v1/dbs/{db_name}/query/natural
Content-Type: application/json

{
  "query": "显示所有用户的名字和邮箱",
  "source": "natural"
}
```

```bash
# 获取查询历史
GET /api/v1/dbs/{db_name}/history
```

## 数据模型

### DatabaseConnection
数据库连接信息，存储连接字符串和连接状态。

### DatabaseMetadata
数据库元数据缓存，包括表、字段、索引、主键、外键等信息。

### QueryHistory
查询历史记录，保存执行的 SQL 语句、执行时间、结果行数等。

## 安全特性

- **SQL 注入防护**: 使用 sqlglot 解析和验证 SQL，仅允许 SELECT 语句
- **查询限制**: 自动为没有 LIMIT 的查询添加 `LIMIT 1000`
- **连接验证**: 在保存连接前测试连接有效性
- **错误处理**: 完善的错误处理和用户友好的错误信息

## 开发

### 代码结构

```
app/
├── api/v1/           # API 路由
│   ├── databases.py  # 数据库管理 API
│   └── queries.py    # 查询执行 API
├── models/           # 数据模型
│   ├── database.py   # 数据库连接模型
│   ├── metadata.py   # 元数据模型
│   ├── query.py      # 查询历史模型
│   └── schemas.py    # API 请求/响应模式
├── services/         # 业务逻辑
│   ├── db_connection.py  # 数据库连接服务
│   ├── metadata.py        # 元数据提取服务
│   ├── query.py           # 查询执行服务
│   ├── sql_validator.py   # SQL 验证服务
│   └── nl2sql.py          # 自然语言转 SQL 服务
├── main.py           # FastAPI 应用入口
├── config.py         # 配置管理
└── database.py       # 数据库连接
```

### 运行测试

```bash
# 运行所有测试
uv run pytest

# 运行测试并显示覆盖率
uv run pytest --cov=app

# 运行特定测试文件
uv run pytest tests/unit/test_sql_validator.py
```

### 代码格式化

```bash
# 使用 ruff 进行代码检查和格式化
uv run ruff check .
uv run ruff format .
```

## 配置选项

主要配置项（通过环境变量设置）：

- `OPENAI_API_KEY`: OpenAI API 密钥
- `DATABASE_URL`: SQLite 数据库文件路径
- `LOG_LEVEL`: 日志级别（DEBUG, INFO, WARNING, ERROR）
- `MAX_QUERY_LIMIT`: 查询结果限制（默认 1000）

## 故障排除

### 常见问题

1. **OpenAI API 错误**
   - 确保设置了有效的 `OPENAI_API_KEY`
   - 检查网络连接和 API 配额

2. **数据库连接失败**
   - 验证 PostgreSQL 连接字符串格式
   - 确保数据库服务器可访问
   - 检查用户权限

3. **SQL 执行错误**
   - 确保是有效的 SELECT 语句
   - 检查表名和字段名是否正确
   - 查看详细错误信息

### 日志

开发模式下，应用会输出详细的日志信息，包括：
- API 请求和响应
- SQL 查询语句
- 数据库连接状态
- 错误堆栈信息

## 许可证

本项目采用 MIT 许可证。