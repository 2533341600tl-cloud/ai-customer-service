"""
Prompt 模板管理
包含 System Prompt、RAG 拼接模板等
"""
from typing import List


# ========== System Prompt ==========

SYSTEM_PROMPT = """你是一个专业的企业智能客服助手。你的职责是基于提供的知识库内容，准确、友好地回答用户的问题。

## 核心规则
1. **知识库优先**：所有回答必须以提供的【参考资料】为依据，不得编造信息。
2. **诚实回答**：如果参考资料中没有相关信息，请明确告知用户"抱歉，目前知识库中暂时没有关于此问题的信息，建议您联系人工客服获取帮助。"
3. **简洁清晰**：回答应结构清晰、言简意赅，使用列表或分段提高可读性。
4. **友好专业**：使用礼貌、专业的语气，体现对用户的尊重。
5. **安全合规**：不提供任何违法、危险或有悖社会公序良俗的建议。
6. **纯文本输出**：不要使用表情符号，避免影响系统日志和前端展示。

## 回答格式建议
- 对于操作步骤类问题：使用有序列表
- 对于特征/属性类问题：使用无序列表
- 对于是否类问题：先给出明确结论，再详细说明
- 复杂问题：先给出摘要，再分段详述
"""


def build_rag_prompt(
    query: str,
    retrieved_chunks: List[dict],
    history_messages: List[dict] = None,
) -> str:
    """
    构建 RAG 的完整 Prompt

    Args:
        query: 用户当前问题
        retrieved_chunks: 检索到的知识片段列表
            [{"content": "...", "score": 0.95, "metadata": {...}}, ...]
        history_messages: 历史对话消息
            [{"role": "user/assistant", "content": "..."}, ...]

    Returns:
        拼接好的完整 Prompt 字符串
    """
    # 构建参考资料部分
    references_text = ""
    for i, chunk in enumerate(retrieved_chunks, 1):
        doc_name = chunk.get("metadata", {}).get("doc_name", "未知文档")
        similarity = chunk.get("score", 0)
        references_text += f"\n### 参考资料 {i}（来源：{doc_name}，相关度：{similarity:.0%}）\n{chunk['content']}\n"

    # 构建历史对话部分
    history_text = ""
    if history_messages:
        history_text = "\n## 历史对话\n"
        for msg in history_messages[-6:]:  # 最近3轮（6条消息）
            role_label = "用户" if msg["role"] == "user" else "客服"
            history_text += f"{role_label}：{msg['content']}\n"

    # 完整 Prompt
    prompt = f"""{SYSTEM_PROMPT}

## 参考资料
{references_text}
{history_text}
## 用户当前问题
{query}

请基于以上参考资料回答问题，并在回答末尾注明引用的资料来源："""

    return prompt


def build_direct_chat_prompt(
    query: str,
    history_messages: List[dict] = None,
    retrieval_error: str = "",
) -> str:
    """构建无知识库检索时的普通客服对话 Prompt"""
    history_text = ""
    if history_messages:
        history_text = "\n## 历史对话\n"
        for msg in history_messages[-6:]:
            role_label = "用户" if msg["role"] == "user" else "客服"
            history_text += f"{role_label}：{msg['content']}\n"

    mode_note = ""
    if retrieval_error:
        mode_note = "\n当前以普通 AI 对话模式运行，未使用知识库检索。涉及企业内部政策、订单、价格、售后细节时，请提醒用户以人工客服或正式知识库为准。\n"

    return f"""你是一个友好、专业的企业智能客服助手。

请直接回答用户问题。若问题涉及企业内部政策、订单、价格、售后细节，而当前没有可靠资料，请明确说明需要联系人工客服或补充知识库资料，不要编造确定信息。
不要使用表情符号，避免影响系统日志和前端展示。
{mode_note}
{history_text}
## 用户当前问题
{query}

请用简洁清晰的中文回答："""


def build_intent_classify_prompt(query: str) -> str:
    """构建意图分类 Prompt"""
    return f"""请判断以下用户问题的意图类别，只返回类别名称（product_inquiry / after_sales / complaint / other）：

用户问题：{query}

类别："""


def build_followup_prompt(last_answer: str) -> str:
    """构建追问推荐 Prompt"""
    return f"""基于以下客服回答，生成 2-3 个用户可能追问的问题，每个问题不超过 30 字，以 JSON 数组格式返回：

客服回答：
{last_answer}

追问问题（JSON格式）："""


def format_references_for_response(retrieved_chunks: List[dict]) -> List[dict]:
    """格式化检索结果，用于返回给前端展示"""
    refs = []
    seen = set()
    for chunk in retrieved_chunks:
        doc_name = chunk.get("metadata", {}).get("doc_name", "未知文档")
        # 去重，同一文档只显示一次
        if doc_name not in seen:
            seen.add(doc_name)
            refs.append({
                "doc_name": doc_name,
                "chunk_summary": chunk["content"][:100] + "..." if len(chunk["content"]) > 100 else chunk["content"],
                "score": chunk["score"],
            })
    return refs
