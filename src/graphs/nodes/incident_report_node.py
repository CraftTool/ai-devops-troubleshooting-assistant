import os
import json
import datetime
from typing import Dict, Any
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from coze_coding_dev_sdk import DocumentGenerationClient
from graphs.state import IncidentReportInput, IncidentReportOutput


def incident_report_node(
    state: IncidentReportInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> IncidentReportOutput:
    """
    title: 生成排障报告
    desc: 汇总所有诊断结果，生成结构化的排障报告（PDF格式），包含故障时间线、根因分析、修复过程
    integrations: 文档生成
    """
    ctx = runtime.context
    
    # 生成故障ID
    timestamp = datetime.datetime.now()
    incident_id = f"INC-{timestamp.strftime('%Y%m%d')}-{timestamp.strftime('%H%M%S')}"
    
    # 提取告警信息
    alert_context = state.alert_context
    service = alert_context.get("service", "unknown")
    severity = alert_context.get("severity", "unknown")
    title = alert_context.get("title", "未知故障")
    trigger_time = alert_context.get("trigger_time", timestamp.isoformat())
    
    # 提取根因信息
    root_cause_data = state.root_cause.get("root_cause", {})
    root_summary = root_cause_data.get("summary", "根因未确定")
    confidence = root_cause_data.get("confidence", "LOW")
    evidence_list = root_cause_data.get("evidence", [])
    chain_of_events = root_cause_data.get("chain_of_events", [])
    impact = root_cause_data.get("impact", {})
    
    # 判断是否有修复结果
    has_fix = bool(state.fix_result)
    fix_status = "已修复" if has_fix else "待修复"
    
    # 确定最终状态
    if has_fix:
        status = "resolved"
    elif state.troubleshoot_guide:
        status = "unknown"
    else:
        status = "failed"
    
    # 构建Markdown报告
    report_content = f"""# 🚨 故障排障报告

## 基本信息

- **报告ID**: {incident_id}
- **服务名称**: {service}
- **告警标题**: {title}
- **告警级别**: {severity}
- **触发时间**: {trigger_time}
- **生成时间**: {timestamp.isoformat()}
- **状态**: {fix_status}

---

## 🔍 根因分析

### 根因摘要

{root_summary}

### 置信度

{confidence}

### 证据链

"""
    
    # 添加证据
    if evidence_list:
        report_content += "**关键证据：**\n\n"
        for i, evidence in enumerate(evidence_list, 1):
            report_content += f"{i}. {evidence}\n"
        report_content += "\n"
    
    # 添加事件链
    if chain_of_events:
        report_content += "**事件时间线：**\n\n"
        report_content += "| 时间 | 事件 |\n"
        report_content += "|------|------|\n"
        for event in chain_of_events:
            event_time = event.get("time", "")
            event_desc = event.get("event", "")
            report_content += f"| {event_time} | {event_desc} |\n"
        report_content += "\n"
    
    # 添加影响评估
    if impact:
        report_content += """### 影响评估

"""
        report_content += f"- **持续时间**: {impact.get('duration', '未知')}\n"
        report_content += f"- **受影响用户数**: {impact.get('affected_users', 0)}\n"
        report_content += f"- **失败请求数**: {impact.get('failed_requests', 0)}\n"
        report_content += f"- **业务影响**: {impact.get('business_impact', '未知')}\n"
        report_content += "\n"
    
    # 添加日志分析结果
    if state.log_findings:
        report_content += """---

## 📊 日志分析

"""
        log_summary = state.log_findings.get("summary", "")
        if log_summary:
            report_content += f"{log_summary}\n\n"
        
        top_errors = state.log_findings.get("top_errors", [])
        if top_errors:
            report_content += "**Top错误：**\n\n"
            report_content += "| 错误类型 | 数量 | 占比 |\n"
            report_content += "|----------|------|------|\n"
            for error in top_errors[:3]:
                error_type = error.get("error", "")
                count = error.get("count", 0)
                ratio = error.get("ratio", "")
                report_content += f"| {error_type} | {count} | {ratio} |\n"
            report_content += "\n"
    
    # 添加指标检查结果
    if state.metric_findings:
        report_content += """---

## 📈 指标检查

"""
        metric_summary = state.metric_findings.get("summary", "")
        if metric_summary:
            report_content += f"{metric_summary}\n\n"
        
        findings = state.metric_findings.get("findings", [])
        if findings:
            report_content += "**异常指标：**\n\n"
            report_content += "| 指标 | 服务 | 状态 | 基线值 | 当前值 | 变化 |\n"
            report_content += "|------|------|------|--------|--------|------|\n"
            for finding in findings[:5]:
                metric = finding.get("metric", "")
                svc = finding.get("service", "")
                status = finding.get("status", "")
                baseline = finding.get("baseline", "")
                current = finding.get("current", "")
                change = finding.get("change", "")
                report_content += f"| {metric} | {svc} | {status} | {baseline} | {current} | {change} |\n"
            report_content += "\n"
    
    # 添加修复过程
    if has_fix:
        report_content += """---

## 🛠️ 修复过程

"""
        fix_plan = state.fix_result.get("fix_plan", {})
        steps = fix_plan.get("steps", [])
        
        if steps:
            report_content += "**修复步骤：**\n\n"
            for step in steps:
                step_num = step.get("step", 0)
                action = step.get("action", "")
                command = step.get("command", "")
                report_content += f"{step_num}. **{action}**\n"
                report_content += f"   - 命令: `{command}`\n\n"
        
        execution_result = state.fix_result.get("execution_result", {})
        if execution_result:
            exec_status = execution_result.get("status", "")
            exec_duration = execution_result.get("duration", "")
            report_content += f"**执行结果**: {exec_status}\n\n"
            report_content += f"**执行时长**: {exec_duration}\n\n"
    
    # 添加排查指南（未知问题）
    if state.troubleshoot_guide:
        report_content += """---

## 🔧 排查指南

"""
        guide = state.troubleshoot_guide.get("troubleshoot_guide", {})
        steps = guide.get("step_by_step", [])
        
        if steps:
            report_content += "**排查步骤：**\n\n"
            for step in steps:
                step_num = step.get("step", 0)
                step_title = step.get("title", "")
                commands = step.get("commands", [])
                report_content += f"{step_num}. **{step_title}**\n"
                for cmd in commands:
                    report_content += f"   - `{cmd}`\n"
                report_content += "\n"
    
    # 添加改进建议
    report_content += """---

## 💡 改进建议

1. 完善监控告警策略，提前发现潜在问题
2. 优化配置变更流程，增加变更前测试验证
3. 加强服务依赖关系梳理，建立故障影响评估模型
4. 定期进行故障演练，提升团队应急响应能力

---

## 📝 附录

本报告由 AI DevOps 排障助手自动生成，包含故障诊断、根因分析和修复建议。
如有疑问，请联系 SRE 团队。
"""
    
    # 使用文档生成技能生成PDF
    doc_client = DocumentGenerationClient()
    report_url = doc_client.create_pdf_from_markdown(
        report_content,
        f"incident_report_{incident_id}"
    )
    
    return IncidentReportOutput(
        report_url=report_url,
        incident_id=incident_id,
        status=status
    )
