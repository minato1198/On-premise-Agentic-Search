"""
LangGraph ReAct Agent
ベクトル検索ツールを持つ ReAct パターンのエージェントを構築する。
"""

from langchain_openai import ChatOpenAI
from langchain_core.tools import create_retriever_tool
from langgraph.prebuilt import create_react_agent

from config import LLM_BASE_URL, LLM_API_KEY, LLM_MODEL
from vectorstore import get_retriever


# ── システムプロンプト ──
SYSTEM_PROMPT = """あなたは社内ドキュメント検索アシスタントです。
ユーザーの質問に対して、以下のルールに従って回答してください：

1. まず必ず search_documents ツールを使って関連ドキュメントを検索してください
2. 検索結果に基づいて、正確かつ簡潔に回答してください
3. 検索結果に該当する情報がない場合は、「該当するドキュメントが見つかりませんでした」と正直に回答してください
4. 回答には、参照したドキュメントのファイル名を明記してください
5. 回答は日本語で行ってください
"""


def get_llm() -> ChatOpenAI:
    """LM Studio に接続する LLM インスタンスを返す。"""
    return ChatOpenAI(
        base_url=LLM_BASE_URL,
        api_key=LLM_API_KEY,
        model=LLM_MODEL,
        temperature=0.1,
    )


def create_agent():
    """ReAct Agent を構築して返す。"""
    llm = get_llm()
    retriever = get_retriever()

    # Retriever をツール化
    search_tool = create_retriever_tool(
        retriever=retriever,
        name="search_documents",
        description=(
            "社内ドキュメントをベクトル検索します。"
            "ユーザーの質問に関連するドキュメントのチャンクを返します。"
            "質問のキーワードや要点を入力してください。"
        ),
    )

    agent = create_react_agent(
        model=llm,
        tools=[search_tool],
        prompt=SYSTEM_PROMPT,
    )

    return agent


# ── 遅延初期化（LM Studio 未起動でもサーバーは起動できる） ──
_agent = None


def get_agent():
    """Agent を遅延初期化して返す。"""
    global _agent
    if _agent is None:
        _agent = create_agent()
    return _agent


# ── 動作確認用 ──
if __name__ == "__main__":
    test_query = "テスト検索"
    print(f"テストクエリ: {test_query}")
    a = get_agent()
    result = a.invoke(
        {"messages": [{"role": "user", "content": test_query}]}
    )
    for msg in result["messages"]:
        print(f"[{msg.type}] {msg.content}")
