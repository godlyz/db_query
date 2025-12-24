# 数据库查询工具 - 前端

基于 React + TypeScript + Refine 的现代化 Web 应用，提供直观的数据库查询界面。

## 功能特性

- 🗄️ **数据库管理**: 添加、编辑、删除数据库连接
- 🌲 **元数据浏览**: 树形结构展示数据库表结构和关系
- 💻 **SQL 编辑器**: 基于 Monaco Editor 的专业 SQL 编辑器，支持语法高亮和自动补全
- 🤖 **自然语言查询**: 支持中英文自然语言转换为 SQL
- 📊 **结果展示**: 表格形式展示查询结果，支持排序和分页
- 📤 **数据导出**: 支持 CSV 和 JSON 格式导出查询结果
- 📝 **查询历史**: 查看和管理历史查询记录

## 技术栈

- **框架**: React 19
- **语言**: TypeScript 5.0+
- **UI 库**: Refine 5 + Ant Design 5
- **代码编辑器**: Monaco Editor
- **样式**: Tailwind CSS 4
- **构建工具**: Vite
- **HTTP 客户端**: Axios
- **状态管理**: React Context + useReducer

## 安装和运行

### 环境要求

- Node.js 18.0 或更高版本
- npm、yarn 或 pnpm

### 安装依赖

```bash
# 使用 npm
npm install

# 使用 yarn
yarn install

# 使用 pnpm (推荐)
pnpm install
```

### 环境配置

1. 复制环境变量模板：
```bash
cp .env.local.example .env.local
```

2. 编辑 `.env.local` 文件，设置后端 API 地址：
```env
# 后端 API 基础 URL
VITE_API_BASE_URL=http://localhost:8000
```

### 启动开发服务器

```bash
# 使用 npm
npm run dev

# 使用 yarn
yarn dev

# 使用 pnpm
pnpm dev
```

应用将在 `http://localhost:5173` 启动。

### 构建生产版本

```bash
# 使用 npm
npm run build

# 使用 yarn
yarn build

# 使用 pnpm
pnpm build
```

构建产物将输出到 `dist/` 目录。

### 预览生产版本

```bash
# 使用 npm
npm run preview

# 使用 yarn
yarn preview

# 使用 pnpm
pnpm preview
```

## 项目结构

```
src/
├── components/          # 通用组件
│   ├── MetadataTree.tsx    # 数据库元数据树形组件
│   ├── SqlEditor.tsx       # SQL 编辑器组件
│   ├── ResultTable.tsx     # 查询结果表格组件
│   └── NaturalLanguageInput.tsx  # 自然语言输入组件
├── pages/              # 页面组件
│   ├── databases/          # 数据库管理相关页面
│   │   ├── list.tsx       # 数据库列表
│   │   ├── create.tsx     # 创建/编辑数据库
│   │   └── show.tsx       # 数据库详情
│   └── queries/
│       └── execute.tsx    # 查询执行页面
├── types/              # TypeScript 类型定义
│   ├── database.ts      # 数据库相关类型
│   ├── metadata.ts      # 元数据相关类型
│   └── query.ts         # 查询相关类型
├── services/           # API 服务
│   ├── api.ts          # Axios API 客户端
│   └── dataProvider.ts # Refine 数据提供者
├── hooks/              # 自定义 React Hooks
├── utils/              # 工具函数
├── App.tsx            # 应用主组件
└── main.tsx           # 应用入口
```

## 核心组件

### MetadataTree
数据库元数据的树形展示组件，支持：
- 展开/折叠表结构
- 显示字段类型和注释
- 高亮主键和外键
- 搜索过滤功能

### SqlEditor
基于 Monaco Editor 的 SQL 编辑器，提供：
- SQL 语法高亮
- 关键字自动补全
- 表名和字段名智能提示（基于当前数据库）
- 快捷键支持（Ctrl+Enter 执行查询）
- 错误提示和行号显示

### ResultTable
查询结果展示组件，支持：
- 自动列宽调整
- 排序功能
- 分页显示
- 大数据集警告
- 全屏模式

### NaturalLanguageInput
自然语言输入组件，支持：
- 中英文输入
- 历史记录快速选择
- 实时翻译预览
- 错误处理和重试

## API 集成

前端通过 Axios 与后端 FastAPI 服务通信，主要 API 调用：

```typescript
// 数据库管理
const api = {
  // 获取所有数据库
  getDatabases: () => axios.get('/api/v1/dbs'),

  // 添加数据库
  createDatabase: (name: string, connectionString: string) =>
    axios.put(`/api/v1/dbs/${name}`, { connectionString }),

  // 获取数据库元数据
  getDatabaseMetadata: (name: string) =>
    axios.get(`/api/v1/dbs/${name}`),

  // 执行 SQL 查询
  executeQuery: (dbName: string, query: string) =>
    axios.post(`/api/v1/dbs/${dbName}/query`, { query, source: 'manual' }),

  // 自然语言转 SQL
  naturalLanguageToSQL: (dbName: string, query: string) =>
    axios.post(`/api/v1/dbs/${dbName}/query/natural`, { query, source: 'natural' }),

  // 获取查询历史
  getQueryHistory: (dbName: string) =>
    axios.get(`/api/v1/dbs/${dbName}/history`),
};
```

## Refine 集成

项目使用 Refine 框架加速开发：

- **数据提供者**: 自定义 dataProvider 连接到后端 API
- **资源路由**: 使用 Refine 的路由系统管理页面
- **UI 组件**: 基于 Ant Design 的丰富组件库
- **Hooks**: useTable、useForm、useShow 等 Refine Hooks

## 状态管理

使用 React Context + useReducer 进行状态管理：

```typescript
// 全局状态
interface AppState {
  databases: Database[];
  currentDatabase: Database | null;
  queryHistory: QueryHistoryEntry[];
  loading: boolean;
  error: string | null;
}
```

## 样式和主题

- **CSS 框架**: Tailwind CSS 4
- **UI 主题**: Ant Design 默认主题
- **响应式设计**: 支持桌面和移动端
- **暗色模式**: 可配置的暗色主题支持

## 开发

### 代码规范

```bash
# ESLint 检查
npm run lint

# 自动修复
npm run lint:fix

# TypeScript 类型检查
npm run type-check
```

### 组件开发

推荐使用 TypeScript + 函数组件：

```typescript
interface ComponentProps {
  // 定义 props 类型
}

const Component: React.FC<ComponentProps> = ({ prop1, prop2 }) => {
  // 组件逻辑

  return (
    <div>
      {/* JSX */}
    </div>
  );
};

export default Component;
```

### API 调用模式

使用 async/await 处理 API 调用：

```typescript
const handleQuery = async () => {
  try {
    setLoading(true);
    const response = await executeQuery(dbName, sqlQuery);
    setQueryResult(response.data);
  } catch (error) {
    setError(error.message);
  } finally {
    setLoading(false);
  }
};
```

## 性能优化

- **代码分割**: 使用 React.lazy 进行路由级别的代码分割
- **虚拟滚动**: 大数据集使用虚拟滚动
- **防抖处理**: SQL 编辑器输入防抖
- **缓存策略**: 元数据和查询结果本地缓存

## 浏览器支持

- Chrome 90+
- Firefox 88+
- Safari 14+
- Edge 90+

## 故障排除

### 常见问题

1. **API 连接失败**
   - 检查 `.env.local` 中的 `VITE_API_BASE_URL`
   - 确保后端服务正在运行
   - 检查网络连接和 CORS 配置

2. **Monaco Editor 加载失败**
   - 清除浏览器缓存
   - 检查网络连接（需要加载 Web Workers）
   - 确保构建过程中没有错误

3. **TypeScript 编译错误**
   - 运行 `npm run type-check` 查看具体错误
   - 检查类型定义是否正确
   - 确保所有依赖都已安装

### 调试技巧

- 使用 React Developer Tools 查看组件状态
- 使用 Network 标签页监控 API 请求
- 使用 Console 查看错误信息
- 启用 Redux DevTools（如果使用）

## 构建和部署

### 环境变量

生产环境需要设置的环境变量：

```bash
VITE_API_BASE_URL=https://your-api-domain.com
```

### Docker 部署

```dockerfile
FROM node:18-alpine as builder

WORKDIR /app
COPY package*.json ./
RUN npm ci --only=production

COPY . .
RUN npm run build

FROM nginx:alpine
COPY --from=builder /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/nginx.conf

EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
```

## 许可证

本项目采用 MIT 许可证。