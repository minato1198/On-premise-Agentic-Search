"""
LangGraph ReAct Agent
ベクトル検索ツールを持つ ReAct パターンのエージェントを構築する。
"""

from langchain_openai import ChatOpenAI
from langchain_core.tools import tool
from langgraph.prebuilt import create_react_agent

from config import LLM_BASE_URL, LLM_API_KEY, LLM_MODEL, FILE_DOWNLOAD_BASE_URL
from vectorstore import get_retriever


# ── システムプロンプト ──
SYSTEM_PROMPT = f"""あなたは社内ドキュメント検索アシスタントです。
ユーザーの質問に対して、以下のステップで思考し、回答してください：

STEP 1: search_documents ツールを使用して関連情報を検索する。
STEP 2: 検索結果 (Document) の内容を確認し、質問の回答に直接役立つ情報が含まれているか精査する。
STEP 3: 回答を作成する。その際、回答の根拠となった情報の引用元（拡張子を含む正確なファイル名）を本文中に記載する。
STEP 4: 回答の最後に、**回答を作成するために実際に参照・引用したファイルのみ**をダウンロードリンクとしてリストアップする。

【禁止事項・厳守ルール】
- 検索結果に現れただけで、回答に寄与していないファイルは絶対にリンクに含めないでください。
- ファイル名は、ツールが出力した [Source: ...] の文字列から**一文字も変えずに正確にコピー**してください。
- ファイル名を勝手に綺麗に書き換えたり（例: sampl.md -> sample.md）、拡張子を省略したりしないでください。
- ダウンロードリンクの形式: [正確なファイル名]({FILE_DOWNLOAD_BASE_URL}/正確なファイル名)

日本語で回答し、情報がない場合は「提供された資料の中には該当する情報が見つかりませんでした」と回答してください。
"""

def get_llm() -> ChatOpenAI:
    """LM Studio に接続する LLM インスタンスを返す。"""
    return ChatOpenAI(
        base_url=LLM_BASE_URL,
        api_key=LLM_API_KEY,
        model=LLM_MODEL,
        temperature=0.1,
        streaming=True,
    )


def create_agent():
    """ReAct Agent を構築して返す。"""
    llm = get_llm()
    
    # カスタムツールの取得
    retriever = get_retriever()
    
    @tool
    def search_documents(query: str) -> str:
        """社内ドキュメントをベクトル検索し、関連するドキュメントのチャンクを返します。
        出力には各チャンクの引用元ファイル名が含まれます。
        """
        docs = retriever.invoke(query)
        results = []
        for i, doc in enumerate(docs):
            filename = doc.metadata.get("source_file", "不明なファイル")
            results.append(f"--- Document {i+1} [Source: {filename}] ---\n{doc.page_content}")
        
        return "\n\n".join(results)

    agent = create_react_agent(
        model=llm,
        tools=[search_documents],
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
