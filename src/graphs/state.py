from typing import Optional, Dict, Any
from pydantic import BaseModel, Field


# ==================== 全局状态定义 ====================

class GlobalState(BaseModel):
    """AI DevOps 排障助手全局状态"""
    alert_context: Dict[str, Any] = Field(default_factory=dict, description="告警上下文（解析后的结构化数据）")
    log_findings: Dict[str, Any] = Field(default_factory=dict, description="日志分析发现")
    metric_findings: Dict[str, Any] = Field(default_factory=dict, description="指标检查发现")
    dep_findings: Dict[str, Any] = Field(default_factory=dict, description="依赖健康检查发现")
    change_findings: Dict[str, Any] = Field(default_factory=dict, description="变更审计发现")
    root_cause: Dict[str, Any] = Field(default_factory=dict, description="根因分析结果")
    match_result: Dict[str, Any] = Field(default_factory=dict, description="知识库匹配结果")
    fix_result: Dict[str, Any] = Field(default_factory=dict, description="修复执行结果")
    troubleshoot_guide: Dict[str, Any] = Field(default_factory=dict, description="未知问题排查指南")
    report_url: str = Field(default="", description="排障报告下载URL")


# ==================== 图的输入输出 ====================

class GraphInput(BaseModel):
    """工作流输入"""
    alert: Dict[str, Any] = Field(..., description="告警信息（来自Prometheus/Sentry/监控平台）")
    env_context: Dict[str, Any] = Field(default_factory=dict, description="环境上下文（集群、命名空间、Pod信息等）")


class GraphOutput(BaseModel):
    """工作流输出"""
    incident_id: str = Field(..., description="故障ID")
    status: str = Field(..., description="故障状态：resolved/failed/unknown")
    root_cause: Dict[str, Any] = Field(default_factory=dict, description="根因分析结论")
    report_url: str = Field(default="", description="排障报告下载URL")
    fix_result: Dict[str, Any] = Field(default_factory=dict, description="修复执行结果（如有）")
    troubleshoot_guide: Dict[str, Any] = Field(default_factory=dict, description="排查指南（未知问题时）")


# ==================== 节点①：告警解析 ====================

class AlertParseInput(BaseModel):
    """告警解析节点输入"""
    alert: Dict[str, Any] = Field(..., description="原始告警信息")
    env_context: Dict[str, Any] = Field(default_factory=dict, description="环境上下文")


class AlertParseOutput(BaseModel):
    """告警解析节点输出"""
    alert_context: Dict[str, Any] = Field(..., description="解析后的告警上下文")


# ==================== 节点②：日志分析 ====================

class LogAnalysisInput(BaseModel):
    """日志分析节点输入"""
    alert_context: Dict[str, Any] = Field(..., description="告警上下文")


class LogAnalysisOutput(BaseModel):
    """日志分析节点输出"""
    log_findings: Dict[str, Any] = Field(..., description="日志分析发现")


# ==================== 节点③：指标检查 ====================

class MetricCheckInput(BaseModel):
    """指标检查节点输入"""
    alert_context: Dict[str, Any] = Field(..., description="告警上下文")


class MetricCheckOutput(BaseModel):
    """指标检查节点输出"""
    metric_findings: Dict[str, Any] = Field(..., description="指标检查发现")


# ==================== 节点④：依赖健康检查 ====================

class DependencyCheckInput(BaseModel):
    """依赖健康检查节点输入"""
    alert_context: Dict[str, Any] = Field(..., description="告警上下文")


class DependencyCheckOutput(BaseModel):
    """依赖健康检查节点输出"""
    dep_findings: Dict[str, Any] = Field(..., description="依赖健康检查发现")


# ==================== 节点⑤：变更审计 ====================

class ChangeAuditInput(BaseModel):
    """变更审计节点输入"""
    alert_context: Dict[str, Any] = Field(..., description="告警上下文")


class ChangeAuditOutput(BaseModel):
    """变更审计节点输出"""
    change_findings: Dict[str, Any] = Field(..., description="变更审计发现")


# ==================== 节点⑥：根因分析 ====================

class RootCauseAnalyzeInput(BaseModel):
    """根因分析节点输入"""
    alert_context: Dict[str, Any] = Field(..., description="告警上下文")
    log_findings: Dict[str, Any] = Field(default_factory=dict, description="日志分析发现")
    metric_findings: Dict[str, Any] = Field(default_factory=dict, description="指标检查发现")
    dep_findings: Dict[str, Any] = Field(default_factory=dict, description="依赖检查发现")
    change_findings: Dict[str, Any] = Field(default_factory=dict, description="变更审计发现")


class RootCauseAnalyzeOutput(BaseModel):
    """根因分析节点输出"""
    root_cause: Dict[str, Any] = Field(..., description="根因分析结果")


# ==================== 节点⑦：知识库匹配 ====================

class KnowledgeMatchInput(BaseModel):
    """知识库匹配节点输入"""
    root_cause: Dict[str, Any] = Field(..., description="根因分析结果")


class KnowledgeMatchOutput(BaseModel):
    """知识库匹配节点输出"""
    match_result: Dict[str, Any] = Field(..., description="匹配结果")
    is_known_issue: bool = Field(..., description="是否为已知问题")


# ==================== 节点⑧：修复执行 ====================

class FixExecuteInput(BaseModel):
    """修复执行节点输入"""
    root_cause: Dict[str, Any] = Field(..., description="根因分析结果")
    match_result: Dict[str, Any] = Field(..., description="知识库匹配结果")


class FixExecuteOutput(BaseModel):
    """修复执行节点输出"""
    fix_result: Dict[str, Any] = Field(..., description="修复执行结果")


# ==================== 节点⑨：未知问题排查 ====================

class UnknownTroubleshootInput(BaseModel):
    """未知问题排查节点输入"""
    root_cause: Dict[str, Any] = Field(..., description="根因分析结果")


class UnknownTroubleshootOutput(BaseModel):
    """未知问题排查节点输出"""
    troubleshoot_guide: Dict[str, Any] = Field(..., description="排查指南")


# ==================== 节点⑩：生成报告 ====================

class IncidentReportInput(BaseModel):
    """生成报告节点输入"""
    alert_context: Dict[str, Any] = Field(..., description="告警上下文")
    log_findings: Dict[str, Any] = Field(default_factory=dict, description="日志分析发现")
    metric_findings: Dict[str, Any] = Field(default_factory=dict, description="指标检查发现")
    dep_findings: Dict[str, Any] = Field(default_factory=dict, description="依赖检查发现")
    change_findings: Dict[str, Any] = Field(default_factory=dict, description="变更审计发现")
    root_cause: Dict[str, Any] = Field(default_factory=dict, description="根因分析结果")
    fix_result: Dict[str, Any] = Field(default_factory=dict, description="修复执行结果")
    troubleshoot_guide: Dict[str, Any] = Field(default_factory=dict, description="排查指南")


class IncidentReportOutput(BaseModel):
    """生成报告节点输出"""
    report_url: str = Field(..., description="报告下载URL")
    incident_id: str = Field(..., description="故障ID")
    status: str = Field(..., description="故障状态：resolved/failed/unknown")
