from langgraph.graph import StateGraph, END
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context

from graphs.state import (
    GlobalState,
    GraphInput,
    GraphOutput,
    KnowledgeMatchInput
)

# 导入所有节点函数
from graphs.nodes.alert_parse_node import alert_parse_node
from graphs.nodes.log_analysis_node import log_analysis_node
from graphs.nodes.metric_check_node import metric_check_node
from graphs.nodes.dependency_check_node import dependency_check_node
from graphs.nodes.change_audit_node import change_audit_node
from graphs.nodes.root_cause_analyze_node import root_cause_analyze_node
from graphs.nodes.knowledge_match_node import knowledge_match_node
from graphs.nodes.fix_execute_node import fix_execute_node
from graphs.nodes.unknown_troubleshoot_node import unknown_troubleshoot_node
from graphs.nodes.incident_report_node import incident_report_node


# ==================== 条件分支函数 ====================

def is_known_issue_func(state: GlobalState) -> str:
    """
    title: 判断是否为已知问题
    desc: 根据知识库匹配结果，判断是已知问题还是未知问题
    """
    match_result = state.match_result
    
    if isinstance(match_result, dict):
        is_known = match_result.get("matched", False)
    else:
        is_known = False
    
    if is_known:
        return "已知问题"
    else:
        return "未知问题"


# ==================== 主图编排 ====================

# 创建状态图
builder = StateGraph(
    GlobalState,
    input_schema=GraphInput,
    output_schema=GraphOutput
)

# ==================== 添加节点 ====================

# ① 告警解析节点
builder.add_node("alert_parse", alert_parse_node)

# ② 日志分析节点（Agent）
builder.add_node(
    "log_analysis",
    log_analysis_node,
    metadata={"type": "agent", "llm_cfg": "config/log_analysis_llm_cfg.json"}
)

# ③ 指标检查节点（Agent）
builder.add_node(
    "metric_check",
    metric_check_node,
    metadata={"type": "agent", "llm_cfg": "config/metric_check_llm_cfg.json"}
)

# ④ 依赖健康检查节点（Agent）
builder.add_node(
    "dependency_check",
    dependency_check_node,
    metadata={"type": "agent", "llm_cfg": "config/dependency_check_llm_cfg.json"}
)

# ⑤ 变更审计节点（Agent）
builder.add_node(
    "change_audit",
    change_audit_node,
    metadata={"type": "agent", "llm_cfg": "config/change_audit_llm_cfg.json"}
)

# ⑥ 根因分析节点（Agent）
builder.add_node(
    "root_cause_analyze",
    root_cause_analyze_node,
    metadata={"type": "agent", "llm_cfg": "config/root_cause_llm_cfg.json"}
)

# ⑦ 知识库匹配节点
builder.add_node("knowledge_match", knowledge_match_node)

# ⑧ 修复执行节点（Agent）
builder.add_node(
    "fix_execute",
    fix_execute_node,
    metadata={"type": "agent", "llm_cfg": "config/fix_execute_llm_cfg.json"}
)

# ⑨ 未知问题排查节点（Agent）
builder.add_node(
    "unknown_troubleshoot",
    unknown_troubleshoot_node,
    metadata={"type": "agent", "llm_cfg": "config/unknown_troubleshoot_llm_cfg.json"}
)

# ⑩ 生成报告节点
builder.add_node("incident_report", incident_report_node)

# ==================== 设置入口点 ====================

builder.set_entry_point("alert_parse")

# ==================== 添加边 ====================

# 从告警解析节点分出4条并行边
builder.add_edge("alert_parse", "log_analysis")
builder.add_edge("alert_parse", "metric_check")
builder.add_edge("alert_parse", "dependency_check")
builder.add_edge("alert_parse", "change_audit")

# 4路汇聚到根因分析节点
builder.add_edge(
    ["log_analysis", "metric_check", "dependency_check", "change_audit"],
    "root_cause_analyze"
)

# 从根因分析到知识库匹配
builder.add_edge("root_cause_analyze", "knowledge_match")

# 从知识库匹配分出条件分支
builder.add_conditional_edges(
    source="knowledge_match",
    path=is_known_issue_func,
    path_map={
        "已知问题": "fix_execute",
        "未知问题": "unknown_troubleshoot"
    }
)

# 两个分支汇聚到报告生成节点
builder.add_edge("fix_execute", "incident_report")
builder.add_edge("unknown_troubleshoot", "incident_report")

# 从报告生成到结束
builder.add_edge("incident_report", END)

# ==================== 编译图 ====================

main_graph = builder.compile()
