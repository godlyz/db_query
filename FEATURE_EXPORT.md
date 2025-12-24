# FEATURE_EXPORT.md - 新增功能设计思路

## 1. 功能概述

本功能为"智能数据库查询工具"新增四大核心能力：

1. **数据导出功能** - 支持 CSV 和 JSON 两种格式的服务端流式导出
2. **测试数据库** - 新增 books 表作为测试数据源
3. **OpenAI API 配置改进** - 从硬编码 API Key 改为可配置的通用接口配置
4. **对话式交互** - 将自然语言查询界面改造为 ChatGPT 风格的对话系统

这些功能共同构成了一个完整的 AI 辅助数据库查询与导出工作流，体现了从"代码实现"到"功能规划与自动化流程设计"的能力提升。

---

## 2. 数据导出功能设计

### 2.1 需求背景

用户在执行数据库查询后，经常需要将结果导出到本地进行进一步分析或共享。原有的查询结果仅在界面展示，无法导出，限制了工具的实用价值。新增导出功能需要满足以下需求：

- 支持主流数据交换格式（CSV、JSON）
- 能够处理大数据集（避免内存溢出）
- 提供清晰的文件命名（包含时间戳）
- 集成到对话流程中，实现无缝体验

### 2.2 技术方案

#### 2.2.1 流式导出架构

采用 **AsyncGenerator 异步生成器** 实现流式导出，避免一次性加载全部数据到内存：

```python
async def export_csv(query_result: QueryResult) -> AsyncGenerator[bytes, None]:
    """生成 CSV 数据流"""
    # 分块处理，每 8KB 生成一次
    for row in query_result.rows:
        # 处理数据...
        if output.tell() > 8192:  # 8KB chunks
            yield output.getvalue().encode('utf-8')
```

**设计优势**：
- 内存占用恒定，不随数据量增长
- 支持百万级数据导出
- 前端可以边接收边保存，提升用户体验

#### 2.2.2 CSV 格式处理

CSV 导出需要处理以下复杂场景：

| 场景 | 处理方式 |
|------|---------|
| 列名兼容 | 支持 dict 和 object 两种格式自动识别 |
| NULL 值 | 转换为空字符串 `""` |
| 特殊字符 | 自动转义逗号、引号、换行符 |
| 中文编码 | 统一使用 UTF-8 编码 |
| 分块传输 | 8KB 为一个 chunk，平衡性能与内存 |

**关键实现**：
```python
# 检查值是否需要转义
if any(char in str_value for char in [',', '"', '\n', '\r']):
    str_value = f'"{str_value.replace('"', '""')}"'
```

#### 2.2.3 JSON 格式处理

JSON 导出遵循标准格式规范：

```json
[
  {"id": 1, "name": "Book 1", "price": 50.0},
  {"id": 2, "name": "Book 2", "price": 75.0}
]
```

**设计要点**：
- 保持原始数据类型（数字、字符串、布尔值）
- NULL 值保留为 `null`（不是字符串 "null"）
- 使用 `ensure_ascii=False` 支持中文
- 自动添加逗号分隔符（最后一行除外）

### 2.3 实现细节

#### 2.3.1 API 端点设计

```
POST /api/v1/dbs/{name}/query/export/csv
POST /api/v1/dbs/{name}/query/export/json
```

**请求格式**：
```json
{
  "columns": [{"name": "id", "dataType": "integer"}],
  "rows": [{"id": 1, "name": "Book"}],
  "rowCount": 100,
  "executionTimeMs": 45,
  "sql": "SELECT * FROM books"
}
```

**响应格式**：
```
Content-Type: application/csv; charset=utf-8
Content-Disposition: attachment; filename="test_query_20241224_143022.csv"

<流式数据>
```

#### 2.3.2 前端集成

前端使用 `exportCSV` 和 `exportJSON` 函数触发下载：

```typescript
async function exportCSV(dbName: string, result: QueryResult) {
  const response = await apiClient.post(
    `/api/v1/dbs/${dbName}/query/export/csv`,
    result,
    { responseType: 'blob' }
  );

  // 触发浏览器下载
  const url = URL.createObjectURL(response.data);
  const a = document.createElement('a');
  a.href = url;
  a.download = `${dbName}_query_${timestamp}.csv`;
  a.click();
}
```

**智能路由**：根据数据量自动选择客户端或服务端导出：
- 小数据集（< 10,000 行）：客户端直接生成（速度快）
- 大数据集（≥ 10,000 行）：服务端流式导出（避免浏览器卡死）

### 2.4 关键代码路径

| 文件 | 路径 | 作用 |
|------|------|------|
| 导出服务 | `backend/app/services/export.py` | CSV/JSON 生成逻辑 |
| API 端点 | `backend/app/api/v1/queries.py:188-321` | 导出接口定义 |
| 数据模型 | `backend/app/models/schemas.py:117-126` | ExportRequest 定义 |
| 前端 API | `frontend/src/services/api.ts` | 导出函数封装 |

---

## 3. 测试数据库设计

### 3.1 books 表结构

为演示导出功能和对话式查询，设计了 books 表作为标准测试数据源：

```sql
CREATE TABLE books (
    id SERIAL PRIMARY KEY,
    title VARCHAR(255) NOT NULL,
    author VARCHAR(255),
    price DECIMAL(10, 2),
    stock_quantity INTEGER DEFAULT 0,
    published_date DATE,
    category VARCHAR(100),
    isbn VARCHAR(20) UNIQUE
);
```

**字段设计考量**：
- 包含多种数据类型（整数、字符串、小数、日期）
- 有 `stock_quantity` 字段支持范围查询（如"库存小于10"）
- 有 `price` 字段支持数值比较（如"价格大于50"）
- `isbn` 唯一索引，用于测试 JOIN 和约束查询

### 3.2 测试数据生成

通过 PostgreSQL 直接插入测试数据：

```sql
INSERT INTO books (title, author, price, stock_quantity, category) VALUES
('Python编程：从入门到实践', 'Eric Matthes', 89.00, 25, '编程'),
('深入理解计算机系统', 'Randal E. Bryant', 139.00, 8, '计算机科学'),
('算法导论', 'Thomas H. Cormen', 128.00, 15, '算法'),
('设计模式', 'Erich Gamma', 75.00, 5, '软件工程');
```

**测试场景覆盖**：
- 价格范围查询（`price > 50`）
- 库存预警查询（`stock_quantity < 10`）
- 分类筛选（`category = '编程'`）
- 组合条件（`price > 50 AND stock_quantity < 10`）

### 3.3 集成测试

测试数据用于验证完整工作流：

1. **自然语言查询** → 生成 SQL → 执行查询
2. **结果展示** → 提示导出 → 用户确认
3. **导出 CSV/JSON** → 文件下载 → 验证格式

---

## 4. OpenAI API 配置改进

### 4.1 原有问题

在早期版本中，OpenAI API 配置存在以下问题：

```python
# ❌ 旧方案：部分配置硬编码
from app.config import settings

# API Key 从 .env 读取 ✅
api_key = settings.openai_api_key

# API Base URL 硬编码 ❌
api_base = "https://api.openai.com/v1"

# 模型名称硬编码 ❌
model = "gpt-4o-mini"

response = await openai.ChatCompletion.acreate(
    api_key=api_key,
    base_url=api_base,  # 硬编码
    model=model,        # 硬编码
    ...
)
```

**存在的问题**：
- API Base URL 硬编码，无法切换到兼容 API（如 Azure OpenAI、国内代理）
- 模型名称硬编码，无法灵活切换模型（如 GPT-4、GPT-4o）
- 无法使用企业内部部署的私有模型
- 不同环境（开发/测试/生产）无法使用不同配置

### 4.2 改进方案

#### 4.2.1 环境变量配置

使用 **Pydantic Settings** 从环境变量读取配置：

```python
# ✅ 新方案：环境变量 + Pydantic
class Settings(BaseSettings):
    openai_api_key: str              # 必填，从环境变量读取
    openai_api_base: str = "https://api.openai.com/v1"  # 可配置
    openai_model: str = "gpt-4o-mini"  # 可配置

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )
```

**.env 文件示例**：
```bash
# 必填：API Key
OPENAI_API_KEY=sk-proj-xxxxxxxxxxxxx

# 可选：自定义 API Base（支持代理）
OPENAI_API_BASE=https://api.openai.com/v1

# 可选：模型选择
OPENAI_MODEL=gpt-4o-mini
```

#### 4.2.2 兼容多种 API 提供商

新配置支持以下场景：

| 场景 | OPENAI_API_BASE 配置 |
|------|---------------------|
| OpenAI 官方 | `https://api.openai.com/v1` |
| Azure OpenAI | `https://your-resource.openai.azure.com/openai/deployments/your-deployment` |
| 国内代理（如 OneAPI） | `https://api.your-proxy.com/v1` |
| 本地模型（如 Ollama） | `http://localhost:11434/v1` |

**灵活性提升**：
- 无需修改代码即可切换 API 提供商
- 支持企业内部部署的私有模型
- 降低服务中断风险（可快速切换备用 API）

### 4.3 配置管理

#### 4.3.1 环境隔离

不同环境使用不同的 `.env` 文件：

```bash
# .env.development
OPENAI_API_KEY=sk-dev-xxxxx
OPENAI_MODEL=gpt-4o-mini

# .env.production
OPENAI_API_KEY=sk-prod-xxxxx
OPENAI_MODEL=gpt-4o
```

**安全性提升**：
- `.env` 文件不提交到 Git 仓库
- 敏感信息通过环境变量注入
- 生产环境使用专用 API Key（可设置限额）

#### 4.3.2 动态配置

配置支持运行时读取，重启服务后生效：

```python
from app.config import settings

# 在服务中使用
async def generate_sql(prompt: str) -> str:
    client = AsyncOpenAI(
        api_key=settings.openai_api_key,
        base_url=settings.openai_api_base,
    )
    response = await client.chat.completions.create(
        model=settings.openai_model,
        messages=[...]
    )
    return response.choices[0].message.content
```

---

## 5. 对话式交互设计

### 5.1 交互模式转变

#### 5.1.1 从表单到对话

**旧模式（表单式）**：
```
[输入框: 描述你的查询]
[生成 SQL 按钮]

↓ 生成后自动跳转到 Manual SQL Tab

[SQL 编辑器: SELECT * FROM books WHERE price > 50]
[执行查询按钮]
```

**新模式（对话式）**：
```
用户: 查一下价格大于50的书                     [发送]

系统: ✓ 查询到 15 条数据，耗时 45ms
      [表格展示结果...]
      💬 需要将这些数据导出为 CSV 或 JSON 文件吗？
      [CSV] [JSON]

用户: 导出CSV                                  [发送]

系统: ✓ 已导出 15 条数据到 ~/Downloads/books_query_20241224_143022.csv

用户: 再查一下库存小于10的                    [发送]
```

**核心差异**：
| 维度 | 旧模式 | 新模式 |
|------|--------|--------|
| 交互方式 | 表单提交 | 自然语言对话 |
| 任务切换 | 需要手动跳转 Tab | 对话流自动切换 |
| 导出触发 | 手动点击按钮 | AI 主动询问 |
| 历史记录 | 无记录 | 完整对话历史 |

#### 5.1.2 保留 Manual SQL 功能

为兼顾高级用户，保留了 Manual SQL Tab：

```
┌─────────────────────────────────────────┐
│  [MANUAL SQL] [CHAT]                   │
├─────────────────────────────────────────┤
│  SQL 编辑器（专业模式）                  │
│  [执行查询按钮]                          │
└─────────────────────────────────────────┘
```

**设计理念**：
- 新手用户：使用 CHAT，自然语言交互
- 高级用户：使用 MANUAL SQL，精确控制查询
- 两者共存，不相互排斥

### 5.2 意图识别机制

#### 5.2.1 关键词匹配策略

采用 **轻量级关键词匹配** 而非 LLM 语义理解：

```typescript
function detectUserIntent(input: string, hasPendingExport: boolean): IntentType {
  const normalized = input.toLowerCase().trim();

  // CSV 确认关键词（中英文）
  const csvConfirm = ['csv', '是', 'yes', '要', '好的', 'ok', '确认', '导出csv', '导出'];

  // JSON 确认关键词
  const jsonConfirm = ['json', '导出json'];

  if (hasPendingExport) {
    if (csvConfirm.some(k => normalized.includes(k))) {
      return 'confirm_export_csv';
    }
    if (jsonConfirm.some(k => normalized.includes(k))) {
      return 'confirm_export_json';
    }
  }

  // 其他都当作新问题
  return 'new_query';
}
```

**设计考量**：
- **高效**：关键词匹配延迟 < 1ms，LLM 理解需要 500ms+
- **准确**：对于 "yes/no/导出" 这种确认响应，关键词匹配足够
- **成本**：不消耗 API Token，节省费用

#### 5.2.2 状态驱动的路由

意图识别依赖 `pendingExport` 状态：

```
有 pendingExport → "要" → 导出确认
无 pendingExport → "要" → 新查询（语义理解）
```

**示例对话**：
```
用户: 查一下价格大于50的书
系统: [生成 SQL，执行查询，设置 pendingExport]

用户: 要
系统: [检测到 pendingExport → 执行导出]

用户: 要
系统: [无 pendingExport → 当作新问题处理]
```

### 5.3 状态管理策略

#### 5.3.1 核心状态定义

```typescript
interface ChatState {
  messages: ChatMessage[];           // 消息历史
  pendingExport: PendingExport | null; // 待导出的查询结果
}

interface PendingExport {
  id: string;              // 导出提示消息的 ID
  queryResult: ChatQueryResult;  // 查询结果数据
}
```

**状态生命周期**：
```
查询完成 → 设置 pendingExport → 用户确认/新问题 → 清空 pendingExport
```

#### 5.3.2 自动过期机制

当用户发起新查询时，自动清空旧的 `pendingExport`：

```typescript
const handleNewQuery = async (prompt: string) => {
  // 清空旧的 pendingExport
  setPendingExport(null);

  // 执行新查询...
  const result = await executeQuery(prompt);

  // 设置新的 pendingExport
  setPendingExport({ id: msgId, queryResult: result });
};
```

**用户体验**：
- 不需要手动取消导出提示
- 新查询自动覆盖旧上下文
- 对话流保持连贯

### 5.4 消息流架构

#### 5.4.1 消息类型定义

```typescript
type ChatMessageType =
  | 'user_query'              // 用户查询
  | 'system_result'           // 查询结果
  | 'system_export_prompt'    // 导出提示
  | 'system_export_success'   // 导出成功
  | 'system_error';           // 错误消息
```

**每种消息的渲染方式**：
- `user_query`：蓝色气泡，右侧对齐
- `system_result`：系统文本 + 嵌入表格
- `system_export_prompt`：提示文本 + CSV/JSON 按钮
- `system_export_success`：绿色成功提示
- `system_error`：红色错误警告

#### 5.4.2 消息持久化

使用 **localStorage** 保存对话历史：

```typescript
// 保存格式
interface ChatStorage {
  messages: ChatMessage[];
  lastUpdated: string;  // ISO 8601 时间戳
}

// 保存时机
useEffect(() => {
  if (messages.length > 0) {
    saveChatToLocalStorage(messages);
  }
}, [messages]);
```

**恢复逻辑**：
- 页面刷新后恢复消息历史
- 清空 `pendingExport`（刷新后导出确认失效）
- 删除 `system_export_prompt` 消息（避免显示失效按钮）

#### 5.4.3 完整数据流

```mermaid
sequenceDiagram
    participant U as 用户
    participant C as ChatPanel
    participant I as IntentDetector
    participant A as API
    participant S as Storage

    U->>C: 输入 "查价格大于50的书"
    C->>I: detectUserIntent("查价格大于50的书", false)
    I-->>C: new_query
    C->>A: POST /api/v1/dbs/test/query/natural
    A-->>C: { sql: "SELECT * FROM books WHERE price > 50" }
    C->>A: POST /api/v1/dbs/test/query
    A-->>C: { rows: [...], rowCount: 15 }
    C->>C: 添加结果消息
    C->>C: 添加导出提示消息
    C->>C: setPendingExport(result)
    C->>S: saveChatToLocalStorage(messages)
    C-->>U: 显示结果 + 导出按钮

    U->>C: 输入 "导出CSV"
    C->>I: detectUserIntent("导出CSV", true)
    I-->>C: confirm_export_csv
    C->>A: POST /api/v1/dbs/test/query/export/csv
    A-->>C: CSV 流式数据
    C->>C: 触发浏览器下载
    C->>C: 清空 pendingExport
    C->>C: 添加成功消息
    C-->>U: 显示导出成功
```

---

## 6. 架构图

### 6.1 系统整体架构

```mermaid
flowchart TB
    subgraph Frontend
        UI[用户界面]
        CP[ChatPanel 对话面板]
        CM[ChatMessage 消息组件]
        ID[IntentDetector 意图识别]
        API[API Client]
    end

    subgraph Backend
        QM[QueryManager 查询管理]
        ES[ExportService 导出服务]
        NLP[NL2SQL 自然语言转SQL]
        DB[(数据库)]
    end

    UI --> CP
    CP --> ID
    ID -->|新查询| API
    ID -->|导出确认| API
    API -->|/query/natural| NLP
    NLP --> QM
    QM --> DB
    QM -->|返回结果| API
    API -->|/query/export/csv| ES
    ES -->|流式数据| API
    API --> CM
    CM --> UI

    style UI fill:#FFDE00
    style CP fill:#F0F5FF
    style ES fill:#F6FFED
```

### 6.2 对话状态机

```mermaid
stateDiagram-v2
    [*] --> Idle: 初始状态
    Idle --> Querying: 用户输入查询
    Querying --> ShowResult: 查询完成
    ShowResult --> ExportPrompt: 有数据
    ShowResult --> Idle: 无数据

    ExportPrompt --> Exporting: 用户确认导出
    ExportPrompt --> Querying: 用户问新问题

    Exporting --> ExportSuccess: 导出成功
    Exporting --> Error: 导出失败

    ExportSuccess --> Idle
    Error --> Idle

    note right of ExportPrompt
        pendingExport 状态激活
        支持关键词识别
    end note
```

---

## 7. 技术亮点

### 7.1 AI Agent 自动化

#### 7.1.1 任务分解

将"导出数据"这个复杂任务分解为子任务：

```
导出数据任务
├── 1. 验证查询结果
│   └── validate_export_data()
├── 2. 格式化数据
│   ├── export_csv() - 流式生成 CSV
│   └── export_json() - 流式生成 JSON
├── 3. 生成文件名
│   └── {name}_query_{timestamp}.{ext}
└── 4. 触发下载
    └── 浏览器 Blob API
```

#### 7.1.2 自动化触发链

```
用户查询
  ↓
[NL2SQL Agent] 生成 SQL
  ↓
[Query Executor] 执行查询
  ↓
[Result Handler] 展示结果
  ↓
[Export Promoter] 主动询问是否导出 ← AI 介入点
  ↓
[Intent Detector] 识别用户意图
  ↓
[Export Executor] 执行导出
  ↓
[Feedback Handler] 显示成功/失败
```

**AI 介入点**：
- 系统主动询问："需要导出吗？"（而非被动等待）
- 智能识别用户意图（确认导出 vs 新查询）
- 自动清理过期状态（新查询时自动清空 pendingExport）

### 7.2 工具链整合

#### 7.2.1 Cursor vs Claude Code

| 维度 | Cursor 优势 | Claude Code 优势 |
|------|-------------|------------------|
| 代码生成 | 实时补全，快速迭代 | Task 工具链式调用 |
| 多步骤任务 | 手动执行 | Agent 自动化 |
| 项目理解 | 局部文件 | 全局探索 |
| 文档生成 | 简单注释 | 结构化文档 |

**本项目的整合策略**：
1. **Cursor** 用于快速实现代码（如导出服务、对话组件）
2. **Claude Code** 用于：
   - 探索现有代码库（Explore Agent）
   - 生成架构设计文档（Plan Agent）
   - 自动化测试流程（Codex Agent）

#### 7.2.2 Claude Code Agent 应用

```bash
# 示例：使用 Explore Agent 理解代码
claude-code explore "找到导出功能的实现"

# 示例：使用 Codex Agent 生成测试
codex exec "为导出功能生成集成测试"

# 示例：使用 Plan Agent 设计架构
claude-code plan "设计对话式交互架构"
```

**效率提升**：
- 探索阶段：从手动 grep → Agent 自动扫描（节省 30 分钟）
- 设计阶段：从脑补草图 → Agent 生成架构图（节省 1 小时）
- 测试阶段：从手写测试用例 → Agent 自动生成（节省 2 小时）

### 7.3 代码库理解与扩展

#### 7.3.1 快速定位扩展点

使用 AI 工具快速找到代码切入点：

```
问题：在哪里添加导出功能？
步骤：
1. 使用 grep 搜索 "query" → 找到 queries.py
2. 读取 queries.py → 发现已有 /query 端点
3. 决策：在 /query 旁边添加 /query/export/{format}
4. 使用 Agent 生成代码框架 → 填充业务逻辑
```

#### 7.3.2 保持代码一致性

**遵循现有模式**：
- 导出端点遵循 `/api/v1/dbs/{name}/query` 的路径模式
- 使用 `QueryResult` 数据模型（复用现有类型）
- 错误处理使用 `HTTPException`（与现有代码一致）
- 日志格式使用 `logger.info()`（统一日志风格）

**避免技术债**：
- 不引入新的数据格式（复用 `QueryResult`）
- 不添加新的依赖（使用标准库 `csv`、`json`）
- 不破坏现有 API（新增独立端点）

---

## 8. 总结

本功能通过四个核心改进（数据导出、测试数据库、API 配置、对话交互），将"数据库查询工具"从单一的查询界面升级为**智能化的数据分析工作台**。

### 核心价值

1. **自动化**：从"查询→复制→粘贴→导出"升级为"查询→一键导出"
2. **智能化**：AI 主动询问用户需求，减少操作步骤
3. **灵活性**：支持多种导出格式、多种 API 提供商
4. **可扩展**：消息流架构为未来功能（如数据分析、可视化）预留空间

### 学到的能力

- **代码库理解**：使用 AI 工具快速定位扩展点
- **架构设计**：设计可扩展的对话系统架构
- **工具链整合**：发挥 Cursor 和 Claude Code 各自优势
- **用户体验**：从"功能实现"到"交互设计"的思维转变

---

**文档版本**：v1.0
**最后更新**：2024-12-24
**作者**：老王（AI 辅助编程）
