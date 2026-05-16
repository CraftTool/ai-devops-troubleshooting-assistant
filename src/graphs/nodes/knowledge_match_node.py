import re
from typing import Dict, Any
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from graphs.state import KnowledgeMatchInput, KnowledgeMatchOutput


def knowledge_match_node(
    state: KnowledgeMatchInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> KnowledgeMatchOutput:
    """
    title: 知识库匹配
    desc: 将根因分析结果与历史故障知识库匹配，判断是否为已知问题
    """
    ctx = runtime.context
    
    # 获取根因摘要
    root_cause = state.root_cause
    summary = ""
    
    if isinstance(root_cause, dict):
        root_cause_data = root_cause.get("root_cause", {})
        if isinstance(root_cause_data, dict):
            summary = root_cause_data.get("summary", "")
        else:
            summary = str(root_cause_data)
    
    summary_lower = summary.lower()
    
    # 已知故障库（示例）
    known_issues = [
        {
            "id": "KI-001",
            "pattern": r"connection.*pool|pool.*exhausted|max_connections",
            "category": "数据库连接池问题",
            "fix_script": "fix_db_connection_pool.sh",
            "description": "数据库连接池配置不当导致连接耗尽"
        },
        {
            "id": "KI-002",
            "pattern": r"oom|out.*of.*memory|memory.*limit",
            "category": "内存溢出",
            "fix_script": "fix_oom.sh",
            "description": "内存配置不足或内存泄漏"
        },
        {
            "id": "KI-003",
            "pattern": r"timeout|connection.*timeout|upstream.*timeout",
            "category": "超时问题",
            "fix_script": "fix_timeout.sh",
            "description": "网络或服务调用超时"
        },
        {
            "id": "KI-004",
            "pattern": r"cpu.*high|cpu.*spike|cpu.*100%",
            "category": "CPU异常",
            "fix_script": "fix_cpu_high.sh",
            "description": "CPU使用率过高"
        },
        {
            "id": "KI-005",
            "pattern": r"config.*change|configuration.*error",
            "category": "配置错误",
            "fix_script": "rollback_config.sh",
            "description": "配置变更导致的问题"
        }
    ]
    
    # 匹配逻辑
    matched_issue = None
    for issue in known_issues:
        pattern = issue.get("pattern", "")
        if re.search(pattern, summary_lower):
            matched_issue = issue
            break
    
    # 构建匹配结果
    if matched_issue:
        match_result = {
            "matched": True,
            "issue_id": matched_issue.get("id"),
            "category": matched_issue.get("category"),
            "description": matched_issue.get("description"),
            "fix_script": matched_issue.get("fix_script"),
            "confidence": "HIGH",
            "match_reason": f"根因摘要匹配模式：{matched_issue.get('pattern')}"
        }
        is_known_issue = True
    else:
        match_result = {
            "matched": False,
            "issue_id": None,
            "category": "未知故障",
            "description": "未在知识库中找到匹配的已知故障",
            "fix_script": None,
            "confidence": "LOW",
            "match_reason": "根因未匹配任何已知故障模式",
            "suggested_actions": [
                "收集更多诊断信息",
                "联系专家团队进行人工分析",
                "查看详细日志和堆栈信息"
            ]
        }
        is_known_issue = False
    
    return KnowledgeMatchOutput(
        match_result=match_result,
        is_known_issue=is_known_issue
    )
