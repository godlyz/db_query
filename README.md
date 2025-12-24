# 数据库查询工具 (Database Query Tool)

一个现代化的 Web 应用，用于管理 PostgreSQL & MySQL 数据库连接、查看数据库元数据、执行 SQL 查询，并支持自然语言转 SQL 功能。

## 🌟 功能特性

### 🔌 数据库连接管理
- 支持添加、编辑、删除 PostgreSQL & MySQL 数据库连接
- 连接状态实时检测和验证
- 数据库连接信息本地安全存储
- 多数据库类型支持 (PostgreSQL, MySQL)

### 📊 元数据浏览
- 自动获取数据库完整结构信息
- 树形展示表、字段、索引、主键外键关系
- 元数据智能缓存，提升浏览体验

### 💻 SQL 查询执行
- 基于 Monaco Editor 的专业 SQL 编辑器
- SQL 语法高亮和自动补全
- 表名和字段名智能提示
- 安全的 SQL 执行（仅支持 SELECT 语句）
- 自动添加查询限制，防止大结果集

### 🤖 自然语言查询
- 支持中英文自然语言输入
- 使用 OpenAI API 智能转换为 SQL
- 基于当前数据库元数据的上下文理解

### 📈 结果展示与导出
- 表格形式展示查询结果
- 支持排序、分页、全屏查看
- 一键导出 CSV 和 JSON 格式
- 大数据集警告和处理

### 📝 查询历史
- 自动保存查询历史记录
- 快速重用历史查询
- 支持历史记录搜索和筛选

## 🏗️ 技术架构

### 后端 (FastAPI)
- **语言**: Python 3.12+
- **框架**: FastAPI 0.121+
- **数据库**: SQLite (本地存储) + PostgreSQL & MySQL (远程查询)
- **ORM**: SQLModel (SQLAlchemy + Pydantic)
- **SQL 解析**: sqlglot[rs] 27.29.0+
- **AI 集成**: OpenAI SDK 2.8.0+
- **异步驱动**: asyncpg (PostgreSQL), aiomysql (MySQL)

### 前端 (React)
- **框架**: React 18.3.1
- **语言**: TypeScript (types/react 19.2.5+)
- **UI 库**: Refine 5.0.6+ + Ant Design 5.28.1+
- **代码编辑器**: Monaco Editor 0.54.0+
- **样式**: Tailwind CSS 4.1.17+
- **构建工具**: Vite
- **状态管理**: React Context + useReducer

### 安全特性
- SQL 注入防护（sqlglot 解析验证）
- 查询限制（自动 LIMIT 1000）
- 连接验证和错误处理
- 完善的日志记录

## 🚀 快速开始

### 环境要求

- Python 3.12+
- Node.js 18.0+
- PostgreSQL 数据库（用于连接查询）
- MySQL 数据库（可选，用于连接查询）
- OpenAI API Key（自然语言功能）

### 一键启动

```bash
# 克隆项目
git clone <repository_url>
cd db_query

# 安装所有依赖
make install

# 初始化环境和数据库
make setup

# 配置 OpenAI API Key
# 编辑 backend/.env 文件，添加 OPENAI_API_KEY=your_key_here

# 启动开发服务器（前后端同时启动）
make dev
```

访问 `http://localhost:5173` 开始使用。

### 手动安装

#### 后端设置

```bash
cd backend

# 安装依赖
uv sync

# 配置环境
cp .env.example .env
# 编辑 .env 添加必要配置

# 初始化数据库
alembic upgrade head

# 启动后端服务
uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

#### 前端设置

```bash
cd frontend

# 安装依赖
pnpm install

# 配置环境
cp .env.local.example .env.local
# 编辑 .env.local 设置 VITE_API_BASE_URL=http://localhost:8000

# 启动前端服务
pnpm dev
```

## 📁 项目结构

```
db_query/
├── backend/                 # FastAPI 后端服务
│   ├── app/
│   │   ├── api/v1/         # API 路由
│   │   ├── adapters/       # 数据库适配器 (PostgreSQL, MySQL)
│   │   ├── models/         # 数据模型
│   │   ├── services/       # 业务逻辑
│   │   ├── utils/          # 工具函数
│   │   ├── main.py         # 应用入口
│   │   └── ...
│   ├── alembic/            # 数据库迁移
│   ├── tests/              # 测试文件
│   └── README.md           # 后端详细文档
├── frontend/               # React 前端应用
│   ├── src/
│   │   ├── components/     # 通用组件
│   │   ├── pages/          # 页面组件
│   │   │   ├── databases/  # 数据库管理页面
│   │   │   └── queries/    # 查询页面
│   │   ├── types/          # TypeScript 类型
│   │   ├── services/       # API 服务
│   │   ├── styles/         # 样式文件
│   │   └── ...
│   ├── public/             # 静态资源
│   └── README.md           # 前端详细文档
├── fixtures/               # API 测试文件
├── docs/                   # 项目文档
├── spec/                   # 规格文档
├── Makefile               # 开发命令
└── README.md              # 项目概述
```

## 🛠️ 开发指南

### 常用命令

```bash
# 查看所有可用命令
make help

# 开发环境
make dev          # 启动前后端开发服务器
make dev-backend  # 仅启动后端
make dev-frontend # 仅启动前端

# 测试和代码质量
make test         # 运行所有测试
make lint         # 代码检查
make format       # 代码格式化

# 数据库
make db-reset     # 重置数据库
make db-migrate   # 运行数据库迁移

# 工具
make docs         # 打开 API 文档
make health       # 检查服务状态
```

### API 测试

项目包含 REST Client 测试文件，使用 VSCode REST Client 扩展：

1. 安装 [REST Client 扩展](https://marketplace.visualstudio.com/items?itemName=humao.rest-client)
2. 打开 `fixtures/test.rest`
3. 点击请求上方的 "Send Request"
4. 在 VSCode 面板查看响应

详细测试指南见 `fixtures/README.md`。

### 代码规范

- **后端**: 使用 ruff 进行代码检查和格式化
- **前端**: 使用 ESLint 和 Prettier
- **提交**: 遵循 Conventional Commits 规范

## 📚 API 文档

后端服务启动后，可以通过以下地址访问 API 文档：

- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`

### 核心 API 端点

```bash
# 数据库管理
GET    /api/v1/dbs              # 获取所有数据库
PUT    /api/v1/dbs/{name}       # 添加/更新数据库连接
GET    /api/v1/dbs/{name}       # 获取数据库元数据
DELETE /api/v1/dbs/{name}       # 删除数据库连接

# 查询执行
POST   /api/v1/dbs/{name}/query              # 执行 SQL 查询
POST   /api/v1/dbs/{name}/query/natural      # 自然语言转 SQL
GET    /api/v1/dbs/{name}/history            # 获取查询历史
POST   /api/v1/dbs/{name}/query/export/csv   # 导出查询结果为 CSV
POST   /api/v1/dbs/{name}/query/export/json  # 导出查询结果为 JSON

# 数据库管理
POST   /api/v1/dbs/{name}/refresh            # 刷新数据库元数据
```

## 🧪 测试

```bash
# 运行所有测试
make test

# 运行后端测试
cd backend && uv run pytest

# 运行前端测试
cd frontend && npm test

# 生成测试覆盖率报告
make test-coverage
```

## 📦 部署

### Docker 部署

```bash
# 构建镜像
docker-compose build

# 启动服务
docker-compose up -d
```

### 生产环境配置

1. **后端环境变量**:
   - `OPENAI_API_KEY`: OpenAI API 密钥
   - `DATABASE_URL`: 生产数据库 URL
   - `LOG_LEVEL`: 日志级别

2. **前端环境变量**:
   - `VITE_API_BASE_URL`: 生产环境 API 地址

## 🤝 贡献指南

1. Fork 项目
2. 创建功能分支 (`git checkout -b feature/amazing-feature`)
3. 提交更改 (`git commit -m 'feat: add amazing feature'`)
4. 推送到分支 (`git push origin feature/amazing-feature`)
5. 创建 Pull Request

## 📄 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情。

## 🆘 故障排除

### 常见问题

1. **OpenAI API 错误**
   - 确保设置了有效的 `OPENAI_API_KEY`
   - 检查 API 配额和网络连接

2. **数据库连接失败**
   - 验证 PostgreSQL 连接字符串格式
   - 确保数据库服务器可访问
   - 检查用户权限

3. **前端无法连接后端**
   - 检查 `VITE_API_BASE_URL` 配置
   - 确保后端服务正在运行
   - 检查 CORS 配置

4. **SQL 执行错误**
   - 确保是有效的 SELECT 语句
   - 检查表名和字段名是否正确
   - 查看详细错误信息

### 获取帮助

- 查看 [后端文档](./backend/README.md)
- 查看 [前端文档](./frontend/README.md)
- 提交 [Issue](../../issues)
- 查看 [API 文档](http://localhost:8000/docs)

## 🎯 路线图

- [ ] 支持更多数据库类型（MySQL, SQLite）
- [ ] 查询结果可视化图表
- [ ] 查询性能分析
- [ ] 团队协作功能
- [ ] 查询模板和片段
- [ ] 数据库备份和恢复

---

**开发团队**: 使用现代化技术栈构建的下一代数据库查询工具 🚀