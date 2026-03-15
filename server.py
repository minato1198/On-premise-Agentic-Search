"""
FastAPI OpenAI互換サーバー
Open WebUI から接続するための /v1/chat/completions エンドポイントを提供する。
"""

import json
import time
import uuid
from typing import AsyncGenerator

from fastapi import FastAPI, Request
from fastapi.responses import StreamingResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import uvicorn

from config import AGENT_SERVER_HOST, AGENT_SERVER_PORT, LLM_MODEL, DOCS_DIR
from agent import get_agent

app = FastAPI(title="Agentic Search Server", version="1.0.0")

# CORS 設定（Open WebUI からのアクセスを許可）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ファイルダウンロード用の静的ファイル配信
app.mount("/files", StaticFiles(directory=DOCS_DIR), name="static_docs")


@app.get("/v1/models")
async def list_models():
    """Open WebUI がモデル一覧を取得するためのエンドポイント。"""
    return {
        "object": "list",
        "data": [
            {
                "id": "agentic-search",
                "object": "model",
                "created": int(time.time()),
                "owned_by": "local",
            }
        ],
    }


@app.post("/v1/chat/completions")
async def chat_completions(request: Request):
    """OpenAI互換の Chat Completions エンドポイント。"""
    body = await request.json()
    messages = body.get("messages", [])
    stream = body.get("stream", False)

    if not messages:
        return JSONResponse(
            status_code=400,
            content={"error": {"message": "messages は必須です", "type": "invalid_request_error"}},
        )

    # Agent にメッセージを送信
    agent_input = {"messages": messages}
    current_agent = get_agent()

    if stream:
        return StreamingResponse(
            stream_response(agent_input, current_agent),
            media_type="text/event-stream",
        )
    else:
        return await non_stream_response(agent_input, current_agent)


async def stream_response(agent_input: dict, current_agent) -> AsyncGenerator[str, None]:
    """astream_events (v2) を使用して、Agent の出力をリアルタイムにストリーミングし、統計情報を付与する。"""
    response_id = f"chatcmpl-{uuid.uuid4().hex[:12]}"
    created = int(time.time())
    start_time = time.perf_counter()
    total_content = ""

    # 最初に出力を開始して、UI側のタイマーを起動させる
    initial_data = {
        "id": response_id,
        "object": "chat.completion.chunk",
        "created": created,
        "model": "agentic-search",
        "choices": [
            {
                "index": 0,
                "delta": {"role": "assistant", "content": ""},
                "finish_reason": None,
            }
        ],
    }
    yield f"data: {json.dumps(initial_data, ensure_ascii=False)}\n\n"

    try:
        # astream_events で実行。v2 を指定。
        async for event in current_agent.astream_events(agent_input, version="v2"):
            kind = event["event"]

            # チャットモデルのストリーミング出力をキャッチ
            if kind == "on_chat_model_stream":
                content = event["data"]["chunk"].content
                if content:
                    total_content += content
                    data = {
                        "id": response_id,
                        "object": "chat.completion.chunk",
                        "created": created,
                        "model": "agentic-search",
                        "choices": [
                            {
                                "index": 0,
                                "delta": {"content": content},
                                "finish_reason": None,
                            }
                        ],
                    }
                    yield f"data: {json.dumps(data, ensure_ascii=False)}\n\n"

        end_time = time.perf_counter()
        elapsed_time = end_time - start_time
        # 簡易的なトークン数計算（1トークン ≒ 2文字と仮定）
        completion_tokens = max(1, len(total_content) // 2)
        tps = completion_tokens / elapsed_time if elapsed_time > 0 else 0

        # --- 統計情報をテキストとして回答の最後に追記 ---
        stats_text = f"\n\n---\n📊 **生成統計**: {elapsed_time:.1f}秒 | {tps:.1f} tokens/s"
        stats_data = {
            "id": response_id,
            "object": "chat.completion.chunk",
            "created": created,
            "model": "agentic-search",
            "choices": [
                {
                    "index": 0,
                    "delta": {"content": stats_text},
                    "finish_reason": None,
                }
            ],
        }
        yield f"data: {json.dumps(stats_data, ensure_ascii=False)}\n\n"

        # 終了チャンク: finish_reason と usage を統合して送る
        # Open WebUI 側で詳細統計が出るよう、duration 情報をトップレベルにも配置する（Ollama互換形式）
        done_data = {
            "id": response_id,
            "object": "chat.completion.chunk",
            "created": created,
            "model": "agentic-search",
            "choices": [
                {
                    "index": 0,
                    "delta": {},
                    "finish_reason": "stop",
                }
            ],
            "usage": {
                "prompt_tokens": 10,
                "completion_tokens": completion_tokens,
                "total_tokens": completion_tokens + 10,
            },
            # 時間・カウント情報をトップレベルに出す
            "total_duration": int((end_time - start_time) * 1_000_000_000), # ns
            "load_duration": 0,
            "prompt_eval_count": 10,
            "prompt_eval_duration": 0,
            "eval_count": completion_tokens,
            "eval_duration": int((end_time - start_time) * 1_000_000_000), # ns
        }
        yield f"data: {json.dumps(done_data, ensure_ascii=False)}\n\n"
        yield "data: [DONE]\n\n"

    except Exception as e:
        error_data = {
            "id": response_id,
            "object": "chat.completion.chunk",
            "created": created,
            "model": "agentic-search",
            "choices": [
                {
                    "index": 0,
                    "delta": {"content": f"\n\nエラーが発生しました: {str(e)}"},
                    "finish_reason": "stop",
                }
            ],
        }
        yield f"data: {json.dumps(error_data, ensure_ascii=False)}\n\n"
        yield "data: [DONE]\n\n"


async def non_stream_response(agent_input: dict, current_agent) -> JSONResponse:
    """非ストリーミングレスポンスを返す。"""
    try:
        result = current_agent.invoke(agent_input)
        final_messages = result.get("messages", [])

        # 最後の AI メッセージを取得
        final_content = ""
        for msg in reversed(final_messages):
            if msg.type == "ai" and msg.content:
                final_content = msg.content
                break

        if not final_content:
            final_content = "回答を生成できませんでした。"

        return JSONResponse(
            content={
                "id": f"chatcmpl-{uuid.uuid4().hex[:12]}",
                "object": "chat.completion",
                "created": int(time.time()),
                "model": "agentic-search",
                "choices": [
                    {
                        "index": 0,
                        "message": {
                            "role": "assistant",
                            "content": final_content,
                        },
                        "finish_reason": "stop",
                    }
                ],
                "usage": {
                    "prompt_tokens": 0,
                    "completion_tokens": 0,
                    "total_tokens": 0,
                },
            }
        )

    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={"error": {"message": str(e), "type": "server_error"}},
        )


@app.get("/")
async def root():
    """ヘルスチェック用。"""
    return {"status": "ok", "service": "Agentic Search Server"}


if __name__ == "__main__":
    print(f"🚀 Agentic Search Server を起動します...")
    print(f"   URL: http://{AGENT_SERVER_HOST}:{AGENT_SERVER_PORT}")
    print(f"   Open WebUI の接続先: http://localhost:{AGENT_SERVER_PORT}/v1")
    uvicorn.run(
        "server:app",
        host=AGENT_SERVER_HOST,
        port=AGENT_SERVER_PORT,
        reload=True,
    )
