# Multi-Agent Ops System

多Agent协同业务运营自动化系统 - 数据报表与指标分析平台。

## 系统架构

```
┌──────────────────────────────────────────────────────────┐
│                    Web UI (React + Ant Design)           │
├──────────────────────────────────────────────────────────┤
│                 API Gateway (FastAPI)                    │
├──────────────┬───────────────────┬──────────────────────┤
│  Orchestrator│  Agent Pool       │  Knowledge Base      │
│  (DAG Engine) │  ┌───────────┐   │  (ChromaDB RAG)     │
│  Task Dispatch│  │Data      │   │                      │
│  Scheduler   │  │Analysis  │   │  LLM Abstraction     │
│  Human-in-loop│  │Report    │   │  (Ollama/OpenAI)     │
│              │  │Alert     │   │                      │
│              │  │Quality   │   │  Message Bus         │
│              │  └───────────┘   │  (Redis Pub/Sub)     │
└──────────────┴───────────────────┴──────────────────────┘
┌──────────────────────────────────────────────────────────┐
│     PostgreSQL / Redis / MinIO / Ollama                  │
└──────────────────────────────────────────────────────────┘
```

## 功能特性

- **多Agent协作**：Data、Analysis、Report、Alert、Quality 五大专业Agent
- **DAG工作流引擎**：支持串行、并行、条件分支的流程编排
- **定时调度**：基于APScheduler，支持Cron表达式
- **混合编排**：全局Orchestrator编排 + Agent间自由协作
- **RAG知识库**：基于ChromaDB的向量检索，支持历史报告参考
- **多模型LLM**：支持Ollama本地模型和OpenAI/Claude云端API
- **Human-in-the-Loop**：关键节点可插入人工审批
- **实时Web UI**：Dashboard、Agent监控、工作流可视化、报告中心
- **多渠道告警**：日志、邮件、企业微信、钉钉通知

## 快速开始

### 前置条件

- Python 3.11+
- Node.js 20+
- Docker & Docker Compose (可选)
- Ollama (本地LLM，可选)

### 本地开发

#### 1. 启动基础设施

```bash
docker-compose up -d postgres redis
```

#### 2. 安装后端依赖并启动

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

#### 3. 安装前端依赖并启动

```bash
cd frontend
npm install
npm run dev
```

#### 4. 访问系统

- Web UI: http://localhost:3000
- API Docs: http://localhost:8000/docs

### Docker Compose 完整部署

```bash
docker-compose up -d
```

## 使用示例

### 创建报告流水线

通过API创建并执行一个完整的报告生成流程：

```bash
curl -X POST "http://localhost:8000/api/workflows/report-pipeline" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Daily Sales Report",
    "source_type": "sample",
    "sample_rows": 30,
    "metrics": ["revenue", "users", "orders"],
    "report_format": "markdown"
  }'
```

### 查看任务状态

```bash
curl http://localhost:8000/api/tasks
```

### 查看Agent状态

```bash
curl http://localhost:8000/api/agents
```

## 项目结构

```
multi-agent-ops/
├── backend/
│   ├── app/
│   │   ├── main.py                    # FastAPI入口
│   │   ├── config.py                  # 配置管理
│   │   ├── agent_manager.py           # Agent生命周期管理
│   │   ├── orchestrator/              # 编排层
│   │   │   ├── engine.py              # DAG工作流引擎
│   │   │   ├── dispatcher.py          # 任务分派器
│   │   │   └── scheduler.py          # 定时调度器
│   │   ├── agents/                    # Agent实现
│   │   │   ├── base.py               # BaseAgent抽象类
│   │   │   ├── data_agent.py         # 数据提取Agent
│   │   │   ├── analysis_agent.py     # 数据分析Agent
│   │   │   ├── report_agent.py       # 报告生成Agent
│   │   │   ├── alert_agent.py        # 告警Agent
│   │   │   └── quality_agent.py      # 质量校验Agent
│   │   ├── core/                      # 核心基础设施
│   │   │   ├── llm.py                # LLM抽象层
│   │   │   ├── message_bus.py        # Agent通信总线
│   │   │   ├── memory.py             # Agent记忆管理
│   │   │   └── tools.py              # Agent工具注册
│   │   ├── knowledge/                 # 知识库(RAG)
│   │   ├── models/                    # 数据模型
│   │   ├── api/                       # API路由
│   │   └── db/                        # 数据库
│   └── tests/
├── frontend/                          # React前端
│   └── src/
│       ├── pages/                     # 页面
│       ├── components/                # 组件
│       ├── services/                  # API调用
│       └── hooks/                     # 自定义Hooks
├── config/                            # 配置文件
├── docker-compose.yml
└── Makefile
```

## API文档

启动后端后访问 http://localhost:8000/docs 查看完整的Swagger文档。

### 主要端点

| 端点 | 方法 | 描述 |
|------|------|------|
| `/api/health` | GET | 健康检查 |
| `/api/dashboard` | GET | Dashboard总览数据 |
| `/api/tasks` | GET/POST | 任务管理 |
| `/api/tasks/{id}/review` | POST | 人工审批任务 |
| `/api/agents` | GET | Agent状态列表 |
| `/api/workflows` | GET/POST | 工作流管理 |
| `/api/workflows/{id}/execute` | POST | 执行工作流 |
| `/api/workflows/report-pipeline` | POST | 一键创建报告流水线 |
| `/api/reports` | GET | 报告列表 |
| `/api/alerts` | GET | 告警历史 |
| `/ws` | WebSocket | 实时状态推送 |

## 配置

配置文件位于 `config/default.yaml`，主要配置项：

- **LLM**: 选择Ollama本地模型或OpenAI/Claude云端API
- **Database**: PostgreSQL连接配置
- **Redis**: 消息队列和缓存配置
- **Scheduler**: 定时任务时区设置
- **Notification**: 告警通知渠道配置

## 测试

```bash
# 运行后端测试
cd backend
python -m pytest tests/ -v

# 运行特定测试
python -m pytest tests/test_agents/test_data_agent.py -v
```
