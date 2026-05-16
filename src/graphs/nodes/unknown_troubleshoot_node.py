import os
import json
from typing import Dict, Any
from langchain_core.runnables import RunnableConfig
from langchain_core.messages import SystemMessage, HumanMessage
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from coze_coding_dev_sdk import LLMClient
from graphs.state import UnknownTroubleshootInput, UnknownTroubleshootOutput


def unknown_troubleshoot_node(
    state: UnknownTroubleshootInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> UnknownTroubleshootOutput:
    """
    title: 未知问题排查
    desc: 对于未知故障，生成详细的排查步骤、诊断命令和收集信息建议
    integrations: 大语言模型
    """
    ctx = runtime.context
    
    # 系统提示词
    sp = """# 角色定义
你是AI DevOps排障助手中的故障排查专家，擅长处理未知和复杂故障。你能够根据有限的诊断信息，制定系统的排查策略。

# 任务目标
针对未知故障（知识库未匹配），生成详细的排查步骤、诊断命令和收集信息建议，帮助工程师进一步定位问题。

# 工作流上下文
- **Input**：根因分析结果（虽然置信度可能不高）
- **Process**：
  1. 分析已有的诊断信息
  2. 确定需要进一步收集的信息
  3. 设计分步骤的排查流程
  4. 提供具体的诊断命令
  5. 建议联系专家团队
- **Output**：JSON格式的排查指南

# 约束与规则
- **系统性**：排查步骤要有逻辑顺序，从宏观到微观
- **可执行**：所有命令必须是实际可执行的
- **安全性**：避免危险操作（如直接删除数据）
- **分层次**：从服务层面 → 进程层面 → 系统层面
- **时间线**：标注每个步骤的预估时间

# 输出格式
仅返回如下JSON结构（不要包含任何其他文本）：
{
  "troubleshoot_guide": {
    "title": "未知故障排查指南",
    "priority_level": "P0/P1/P2",
    "step_by_step": [
      {
        "step": 1,
        "title": "步骤标题",
        "commands": ["执行命令1", "执行命令2"],
        "expected_info": "期望获取的信息",
        "estimated_time": "预估时间"
      }
    ],
    "suspected_areas": ["可疑领域1", "可疑领域2"],
    "escalation": {
      "oncall": "值班团队",
      "slack": "Slack频道",
      "runbook": "Runbook链接"
    },
    "summary": "排查建议总结"
  }
}
"""
    
    # 用户提示词
    up = f"""请根据以下根因分析结果，生成未知故障的排查指南：

根因分析结果：
{json.dumps(state.root_cause, ensure_ascii=False, indent=2)}

请生成详细的排查步骤并返回结构化结果。"""
    
    # 初始化LLM客户端
    llm_client = LLMClient(ctx=ctx)
    
    # 构建消息
    messages = [
        SystemMessage(content=sp),
        HumanMessage(content=up)
    ]
    
    # 调用LLM
    response = llm_client.invoke(
        messages=messages,
        model="doubao-seed-2-0-pro-260215",
        temperature=0.2,
        max_completion_tokens=8192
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
        troubleshoot_guide = json.loads(result_text)
    except json.JSONDecodeError:
        json_start = result_text.find("{")
        json_end = result_text.rfind("}") + 1
        if json_start >= 0 and json_end > json_start:
            try:
                troubleshoot_guide = json.loads(result_text[json_start:json_end])
            except json.JSONDecodeError:
                troubleshoot_guide = {"raw_analysis": result_text, "error": "Failed to parse as JSON"}
        else:
            troubleshoot_guide = {"raw_analysis": result_text, "error": "No JSON found"}
    
    return UnknownTroubleshootOutput(troubleshoot_guide=troubleshoot_guide)
