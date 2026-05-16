import os
import json
from jinja2 import Template
from typing import Dict, Any
from langchain_core.runnables import RunnableConfig
from langchain_core.messages import SystemMessage, HumanMessage
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from coze_coding_dev_sdk import LLMClient, SearchClient
from graphs.state import DependencyCheckInput, DependencyCheckOutput


def dependency_check_node(
    state: DependencyCheckInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> DependencyCheckOutput:
    """
    title: 依赖健康检查
    desc: 分析服务依赖关系，检查上游/下游服务、中间件、数据库的健康状态
    integrations: 大语言模型, Web搜索
    """
    ctx = runtime.context
    
    # 从config中读取LLM配置文件路径
    cfg_path = os.path.join(
        os.getenv("COZE_WORKSPACE_PATH", ""),
        config.get("metadata", {}).get("llm_cfg", "config/dependency_check_llm_cfg.json")
    )
    
    # 读取配置文件
    with open(cfg_path, "r", encoding="utf-8") as f:
        llm_cfg = json.load(f)
    
    # 准备提示词
    sp = llm_cfg.get("sp", "")
    up_template = llm_cfg.get("up", "")
    
    # 渲染用户提示词
    up_tpl = Template(up_template)
    user_prompt = up_tpl.render(alert_context=state.alert_context)
    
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
        max_completion_tokens=model_config.get("max_completion_tokens", 4096)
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
        dep_findings = json.loads(result_text)
    except json.JSONDecodeError:
        json_start = result_text.find("{")
        json_end = result_text.rfind("}") + 1
        if json_start >= 0 and json_end > json_start:
            try:
                dep_findings = json.loads(result_text[json_start:json_end])
            except json.JSONDecodeError:
                dep_findings = {"raw_analysis": result_text, "error": "Failed to parse as JSON"}
        else:
            dep_findings = {"raw_analysis": result_text, "error": "No JSON found"}
    
    return DependencyCheckOutput(dep_findings=dep_findings)
