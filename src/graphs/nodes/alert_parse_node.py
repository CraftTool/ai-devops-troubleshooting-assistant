import os
import json
import datetime
from typing import Dict, Any
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from graphs.state import AlertParseInput, AlertParseOutput


def alert_parse_node(
    state: AlertParseInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> AlertParseOutput:
    """
    title: 告警解析
    desc: 解析原始告警信息，提取关键字段（服务名、主机IP、时间窗口、告警级别），为后续诊断提供结构化上下文
    """
    ctx = runtime.context
    
    # 解析告警信息
    alert_data: Dict[str, Any] = state.alert
    env_context: Dict[str, Any] = state.env_context
    
    # 生成告警ID
    timestamp = datetime.datetime.now()
    alert_id = f"ALERT-{timestamp.strftime('%Y%m%d')}-{timestamp.strftime('%H%M%S')}"
    
    # 提取基本字段
    alert_context: Dict[str, Any] = {
        "alert_id": alert_id,
        "service": alert_data.get("service", "unknown"),
        "host": alert_data.get("host", "unknown"),
        "severity": alert_data.get("severity", "warning"),
        "alert_type": _classify_alert_type(alert_data.get("title", "")),
        "trigger_time": alert_data.get("timestamp", timestamp.isoformat()),
        "title": alert_data.get("title", ""),
        "message": alert_data.get("message", ""),
    }
    
    # 计算时间窗口（告警前15分钟到告警后5分钟）
    try:
        trigger_time = datetime.datetime.fromisoformat(
            alert_data.get("timestamp", timestamp.isoformat()).replace("Z", "+00:00")
        )
        time_window_start = trigger_time - datetime.timedelta(minutes=15)
        time_window_end = trigger_time + datetime.timedelta(minutes=5)
        
        alert_context["time_window"] = {
            "start": time_window_start.isoformat(),
            "end": time_window_end.isoformat()
        }
    except (ValueError, TypeError):
        alert_context["time_window"] = {
            "start": timestamp.isoformat(),
            "end": timestamp.isoformat()
        }
    
    # 提取阈值和当前值
    if "threshold" in alert_data:
        alert_context["threshold"] = alert_data["threshold"]
    if "current_value" in alert_data:
        alert_context["current_value"] = alert_data["current_value"]
    
    # 合并环境上下文
    alert_context["env_context"] = env_context
    
    # 从标签中提取相关信息
    labels = alert_data.get("labels", {})
    if labels:
        alert_context["env"] = labels.get("env", "unknown")
        alert_context["team"] = labels.get("team", "unknown")
        alert_context["runbook_url"] = labels.get("runbook", "")
    
    # 推断可能的故障类别
    alert_context["possible_categories"] = _infer_fault_categories(
        alert_context["alert_type"],
        alert_context["title"],
        alert_context["message"]
    )
    
    return AlertParseOutput(alert_context=alert_context)


def _classify_alert_type(title: str) -> str:
    """根据告警标题分类告警类型"""
    title_lower = title.lower()
    
    if "error rate" in title_lower or "5xx" in title_lower or "error" in title_lower:
        return "error_rate_spike"
    elif "latency" in title_lower or "timeout" in title_lower:
        return "latency_spike"
    elif "cpu" in title_lower:
        return "cpu_high"
    elif "memory" in title_lower or "oom" in title_lower:
        return "memory_issue"
    elif "disk" in title_lower:
        return "disk_issue"
    elif "connection" in title_lower:
        return "connection_issue"
    else:
        return "unknown"


def _infer_fault_categories(alert_type: str, title: str, message: str) -> list:
    """推断可能的故障类别"""
    categories = []
    
    text = f"{title} {message}".lower()
    
    if "timeout" in text or "connection" in text:
        categories.append("upstream_failure")
    if "error" in text or "exception" in text:
        categories.append("code_bug")
    if "qps" in text or "traffic" in text:
        categories.append("traffic_spike")
    if "config" in text or "deployment" in text:
        categories.append("config_change")
    if "oom" in text or "memory" in text:
        categories.append("resource_exhaustion")
    
    if not categories:
        categories.append("unknown")
    
    return categories
