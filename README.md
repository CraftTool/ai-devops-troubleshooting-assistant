# AI DevOps 排障助手

智能故障诊断与自动化排障系统，通过4路并行诊断快速定位故障根因，自动生成修复方案和排障报告。

## 🎯 核心功能

### 1. 四路并行诊断
- **日志分析**: 识别错误模式、异常堆栈、关键错误信息
- **指标检查**: 分析CPU、内存、QPS、延迟、错误率等系统指标
- **依赖检查**: 检查上游/下游服务、中间件、数据库健康状态
- **变更审计**: 分析部署、配置、K8s事件，识别可疑变更

### 2. 智能根因分析
- 综合多维度诊断结果，构建完整证据链
- 评估根因置信度（HIGH/MEDIUM/LOW）
- 分析影响范围和业务影响

### 3. 自动修复与排查
- **已知故障**: 自动匹配知识库，生成修复方案和执行命令
- **未知故障**: 提供详细排查步骤、诊断命令和建议

### 4. 排障报告生成
- 自动生成PDF格式报告
- 包含故障时间线、根因分析、修复过程
- 提供改进建议和预防措施

## 🏗️ 工作流架构

```
告警输入 → 告警解析 → 4路并行诊断 → 根因分析 → 知识库匹配
                                                      ├─→ 已知问题 → 自动修复
                                                      └─→ 未知问题 → 排查指南
                                                                    ↓
                                                            生成排障报告
```

## 🚀 快速开始

### 本地运行工作流

```bash
# 运行完整工作流
bash scripts/local_run.sh -m flow

# 运行单个节点
bash scripts/local_run.sh -m node -n alert_parse
```

### 启动HTTP服务

```bash
# 启动服务（默认端口5000）
bash scripts/http_run.sh -m http -p 5000

# 调用API
curl -X POST http://localhost:5000/invoke \
  -H "Content-Type: application/json" \
  -d '{
    "alert": {
      "title": "API 网关 5xx 错误率飙升",
      "message": "production API Gateway 5xx error rate 12.3%",
      "severity": "critical",
      "timestamp": "2025-05-07T14:30:00Z",
      "service": "api-gateway",
      "host": "10.0.1.45"
    },
    "env_context": {
      "cluster": "k8s-prod-01",
      "namespace": "gateway"
    }
  }'
```

## 📝 使用示例

### Python代码调用

```python
from graphs.graph import main_graph

# 构造告警信息
alert = {
    "title": "API 网关 5xx 错误率飙升",
    "message": "production API Gateway 5xx error rate 12.3% (threshold: 1%)",
    "severity": "critical",
    "timestamp": "2025-05-07T14:30:00Z",
    "service": "api-gateway",
    "host": "10.0.1.45",
    "labels": {
        "env": "production",
        "team": "platform"
    }
}

# 环境上下文
env_context = {
    "cluster": "k8s-prod-01",
    "namespace": "gateway",
    "pod_count": 6
}

# 执行排障工作流
result = main_graph.invoke({"alert": alert, "env_context": env_context})

# 获取结果
print(f"故障ID: {result['incident_id']}")
print(f"状态: {result['status']}")
print(f"根因: {result['root_cause']['summary']}")
print(f"报告: {result['report_url']}")
```

## ⚙️ 配置说明

### 模型配置

所有Agent节点使用 `doubao-seed-2-0-pro-260215` 模型，确保排障准确率。

配置文件位于 `config/` 目录：

| 配置文件 | 用途 | 温度 |
|---------|------|------|
| `log_analysis_llm_cfg.json` | 日志分析 | 0.1 |
| `metric_check_llm_cfg.json` | 指标检查 | 0.1 |
| `dependency_check_llm_cfg.json` | 依赖检查 | 0.2 |
| `change_audit_llm_cfg.json` | 变更审计 | 0.1 |
| `root_cause_llm_cfg.json` | 根因分析 | 0.2 |
| `fix_execute_llm_cfg.json` | 修复执行 | 0.1 |
| `unknown_troubleshoot_llm_cfg.json` | 未知问题排查 | 0.2 |

### 告警输入格式

```json
{
  "alert": {
    "title": "告警标题",
    "message": "告警详细信息",
    "severity": "critical/warning/info",
    "timestamp": "ISO8601时间格式",
    "service": "服务名称",
    "host": "主机IP",
    "labels": {
      "env": "环境",
      "team": "团队",
      "runbook": "Runbook URL"
    }
  },
  "env_context": {
    "cluster": "集群名称",
    "namespace": "命名空间",
    "pod_count": Pod数量
  }
}
```

## 📊 输出结果

工作流返回以下信息：

```json
{
  "incident_id": "故障ID",
  "status": "resolved/failed/unknown",
  "root_cause": {
    "summary": "根因摘要",
    "confidence": "HIGH/MEDIUM/LOW",
    "chain_of_events": "事件链",
    "evidence": "证据列表",
    "impact": "影响评估"
  },
  "report_url": "PDF报告下载URL",
  "fix_result": "修复执行结果（如有）",
  "troubleshoot_guide": "排查指南（未知问题时）"
}
```

## 🔧 技术栈

- **框架**: LangGraph 1.0
- **模型**: doubao-seed-2-0-pro-260215
- **技能**: 
  - 大语言模型 (LLM)
  - Web搜索
  - 文档生成 (PDF)
- **语言**: Python 3.11+

## 📂 项目结构

```
├── config/                      # LLM配置文件
│   ├── log_analysis_llm_cfg.json
│   ├── metric_check_llm_cfg.json
│   └── ...
├── src/
│   ├── graphs/
│   │   ├── state.py            # 状态定义
│   │   ├── graph.py            # 主图编排
│   │   └── nodes/              # 节点实现
│   │       ├── alert_parse_node.py
│   │       ├── log_analysis_node.py
│   │       └── ...
│   └── main.py                 # 入口文件
├── AGENTS.md                   # 项目文档
└── README.md                   # 本文件
```

## 🎓 最佳实践

### 1. 告警信息完整性
提供完整的告警信息，包括：
- 准确的服务名和主机IP
- 精确的告警时间戳
- 相关的环境上下文

### 2. 知识库维护
定期更新故障知识库，包括：
- 新发现的故障模式
- 成功的修复方案
- 历史故障记录

### 3. 修复执行安全
- 所有修复命令需人工确认
- 高风险操作需二次确认
- 保留回滚预案

### 4. 持续改进
- 分析排障报告中的改进建议
- 完善监控告警策略
- 定期进行故障演练

## 📖 详细文档

查看 [AGENTS.md](./AGENTS.md) 了解：
- 完整的节点清单
- 工作流详细架构
- 各节点功能说明

## 🤝 贡献

欢迎提交 Issue 和 Pull Request 来改进排障助手。

## 📄 许可证

MIT License
