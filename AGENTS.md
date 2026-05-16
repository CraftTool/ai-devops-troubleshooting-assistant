## 项目概述
- **名称**: AI DevOps 排障助手
- **功能**: 智能故障诊断与自动化排障，4路并行诊断 + 根因分析 + 自动修复

### 节点清单
| 节点名 | 文件位置 | 类型 | 功能描述 | 分支逻辑 | 配置文件 |
|-------|---------|------|---------|---------|---------|
| alert_parse | `nodes/alert_parse_node.py` | task | 解析原始告警信息，提取关键字段（服务名、主机IP、时间窗口、告警级别） | - | - |
| log_analysis | `nodes/log_analysis_node.py` | agent | 分析系统日志，识别错误模式、异常堆栈、关键错误信息 | - | `config/log_analysis_llm_cfg.json` |
| metric_check | `nodes/metric_check_node.py` | agent | 分析系统指标（CPU、内存、QPS、延迟、错误率），识别异常指标 | - | `config/metric_check_llm_cfg.json` |
| dependency_check | `nodes/dependency_check_node.py` | agent | 分析服务依赖关系，检查上游/下游服务、中间件的健康状态 | - | `config/dependency_check_llm_cfg.json` |
| change_audit | `nodes/change_audit_node.py` | agent | 分析变更记录（部署、配置、K8s事件），识别可疑变更 | - | `config/change_audit_llm_cfg.json` |
| root_cause_analyze | `nodes/root_cause_analyze_node.py` | agent | 综合4路诊断结果，分析故障根因，构建证据链 | - | `config/root_cause_llm_cfg.json` |
| knowledge_match | `nodes/knowledge_match_node.py` | task | 将根因分析结果与历史故障知识库匹配，判断是否为已知问题 | "已知问题"→fix_execute, "未知问题"→unknown_troubleshoot | - |
| fix_execute | `nodes/fix_execute_node.py` | agent | 根据根因分析和知识库匹配结果，生成修复方案、执行命令和验证步骤 | - | `config/fix_execute_llm_cfg.json` |
| unknown_troubleshoot | `nodes/unknown_troubleshoot_node.py` | agent | 对于未知故障，生成详细的排查步骤、诊断命令和收集信息建议 | - | `config/unknown_troubleshoot_llm_cfg.json` |
| incident_report | `nodes/incident_report_node.py` | task | 汇总所有诊断结果，生成结构化的排障报告（PDF格式） | - | - |

**类型说明**: task(task节点) / agent(大模型) / condition(条件分支) / looparray(列表循环) / loopcond(条件循环)

## 子图清单
无子图

## 技能使用
- 节点 `log_analysis` 使用大语言模型(LLM)和Web搜索
- 节点 `metric_check` 使用大语言模型(LLM)
- 节点 `dependency_check` 使用大语言模型(LLM)和Web搜索
- 节点 `change_audit` 使用大语言模型(LLM)
- 节点 `root_cause_analyze` 使用大语言模型(LLM)
- 节点 `fix_execute` 使用大语言模型(LLM)
- 节点 `unknown_troubleshoot` 使用大语言模型(LLM)
- 节点 `incident_report` 使用文档生成(Document Generation)

## 工作流架构
```
输入: 告警信息(告警标题/内容/时间/服务名/主机IP) + 环境上下文
              │
              ▼
     ┌──────────────────────────────┐
     │ ① alert_parse [Task]         │
     │ 解析告警 → 结构化             │
     └─────────────┬────────────────┘
                   │
         ┌─────────┼─────────┬──────────┐
         │         │         │          │
         ▼         ▼         ▼          ▼
   ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐
   │②日志    │ │③指标    │ │④依赖    │ │⑤变更    │  ← 4路并行
   │分析     │ │检查     │ │健康检查  │ │审计    │
   │[Agent]  │ │[Agent]  │ │[Agent]  │ │[Agent] │
   └───┬────┘ └───┬────┘ └───┬────┘ └───┬────┘
       │         │         │          │
       └─────────┼─────────┼──────────┘
                 │ (4路汇聚)
                 ▼
     ┌──────────────────────────────┐
     │ ⑥ root_cause_analyze [Agent]  │
     │ 综合4路诊断结果 → 根因分析     │
     └─────────────┬────────────────┘
                   │
                   ▼
     ┌──────────────────────────────┐
     │ ⑦ knowledge_match [Task]     │
     │ 匹配已知故障库                 │
     │                              │
     │ 条件分支:                     │
     ├── 匹配已知故障 → "已知问题"    │
     └── 未匹配到     → "未知问题"    │
              │
    ┌─────────┴──────────┐
    │ (已知问题)         │ (未知问题)
    ▼                    ▼
┌──────────────┐  ┌──────────────┐
│ ⑧ fix_execute │  │ ⑨ unknown_   │
│   [Agent]    │  │    troubleshoot│
│ 生成修复方案  │  │   [Agent]     │
│              │  │ 生成排查指南  │
└──────┬───────┘  └──────┬───────┘
       │                │
       └────────┬───────┘
                │
                ▼
     ┌──────────────────────────────┐
     │ ⑩ incident_report [Task]     │
     │ 生成排障报告                   │
     └─────────────┬────────────────┘
                   │
                   ▼
         输出: { report_url, fixed, root_cause, ... }
```

## 核心特性
1. **4路并行诊断**: 日志/指标/依赖/变更同时排查，大幅缩短诊断时间
2. **条件分支**: 已知问题 → 自动修复，未知 → 生成排查指南
3. **汇聚等待**: add_edge([4节点], "root_cause_analyze") 自动同步
4. **端到端自动化**: 告警 → 根因定位 → 修复 → 报告
5. **知识沉淀**: 每次排障记录自动更新到故障知识库
6. **安全可控**: 修复命令半自动执行，人工确认后才执行

## 使用示例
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
