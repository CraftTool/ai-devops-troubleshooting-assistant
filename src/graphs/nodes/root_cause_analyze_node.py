import os
import json
from jinja2 import Template
from typing import Dict, Any
from langchain_core.runnables import RunnableConfig
from langchain_core.messages import SystemMessage, HumanMessage
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from coze_coding_dev_sdk import LLMClient
from graphs.state import RootCauseAnalyzeInput, RootCauseAnalyzeOutput


def root_cause_analyze_node(
    state: RootCauseAnalyzeInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> RootCauseAnalyzeOutput:
    """
    title: 根因分析
    desc: 综合4路诊断结果（日志、指标、依赖、变更），分析故障根因，构建证据链
    integrations: 大语言模型
    """
    ctx = runtime.context
    
    # 从config中读取LLM配置文件路径
    cfg_path = os.path.join(
        os.getenv("COZE_WORKSPACE_PATH", ""),
        config.get("metadata", {}).get("llm_cfg", "config/root_cause_llm_cfg.json")
    )
    
    # 读取配置文件
    with open(cfg_path, "r", encoding="utf-8") as f:
        llm_cfg = json.load(f)
    
    # 准备提示词
    sp = llm_cfg.get("sp", "")
    up_template = llm_cfg.get("up", "")
    
    # 渲染用户提示词
    up_tpl = Template(up_template)
    user_prompt = up_tpl.render(
        alert_context=state.alert_context,
        log_findings=state.log_findings,
        metric_findings=state.metric_findings,
        dep_findings=state.dep_findings,
        change_findings=state.change_findings
    )
    
    # 初始化LLM客户端
    llm_client = LLMClient(ctx=ctx)
    
    # 构建消息
    messages = [
        SystemMessage(content=sp),
        HumanMessage(content=user_prompt)
    ]
    
    # 调用LLM
    model_config = llm_cfg.get("config", {})
    response = llm_client.invoke(
        messages=messages,
        model=model_config.get("model", "doubao-seed-2-0-pro-260215"),
        temperature=model_config.get("temperature", 0.2),
        max_completion_tokens=model_config.get("max_completion_tokens", 8192)
    )
    
    # 解析响应
    response_content = response.content
    if isinstance(response_content, str):
        result_text = response_content
    elif isinstance(response_content, list):
        result_text = " ".join(
            item.get("text", "") if isinstance(item, dict) else str(item)
            for item in response_content
        )
    else:
        result_text = str(response_content)
    
    # 尝试解析JSON
    try:
        root_cause = json.loads(result_text)
    except json.JSONDecodeError:
        json_start = result_text.find("{")
        json_end = result_text.rfind("}") + 1
        if json_start >= 0 and json_end > json_start:
            try:
                root_cause = json.loads(result_text[json_start:json_end])
            except json.JSONDecodeError:
                root_cause = {"raw_analysis": result_text, "error": "Failed to parse as JSON"}
        else:
            root_cause = {"raw_analysis": result_text, "error": "No JSON found"}
    
    return RootCauseAnalyzeOutput(root_cause=root_cause)
