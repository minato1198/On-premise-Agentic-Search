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
import uvicorn

from config import AGENT_SERVER_HOST, AGENT_SERVER_PORT, LLM_MODEL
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
    """ストリーミングレスポンスを生成する。"""
    response_id = f"chatcmpl-{uuid.uuid4().hex[:12]}"
    created = int(time.time())

    try:
        # Agent を実行して最終応答を取得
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

        # チャンクに分割してストリーミング
        chunk_size = 10  # 文字単位
        for i in range(0, len(final_content), chunk_size):
            chunk = final_content[i : i + chunk_size]
            data = {
                "id": response_id,
                "object": "chat.completion.chunk",
                "created": created,
                "model": "agentic-search",
                "choices": [
                    {
                        "index": 0,
                        "delta": {"content": chunk},
                        "finish_reason": None,
                    }
                ],
            }
            yield f"data: {json.dumps(data, ensure_ascii=False)}\n\n"

        # 終了チャンク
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
