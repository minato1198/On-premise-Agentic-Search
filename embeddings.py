import requests
from typing import List
from langchain_core.embeddings import Embeddings
from config import EMBEDDING_BASE_URL, EMBEDDING_MODEL


class LmStudioEmbeddings(Embeddings):
    """LM Studio の Embedding API を使用するための カスタム Embeddings クラス。"""

    def __init__(self, base_url: str, model: str):
        self.url = f"{base_url}/embeddings".replace("//embeddings", "/embeddings")
        self.model = model

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        """複数のテキストに対してベクトルを生成する。"""
        response = requests.post(
            self.url,
            json={
                "model": self.model,
                "input": texts,
            }
        )
        response.raise_for_status()
        data = response.json()
        return [item["embedding"] for item in data["data"]]

    def embed_query(self, text: str) -> List[float]:
        """単一のクエリに対してベクトルを生成する。"""
        return self.embed_documents([text])[0]


def get_embeddings() -> Embeddings:
    """LM Studio に接続する Embeddings インスタンスを返す。"""
    return LmStudioEmbeddings(
        base_url=EMBEDDING_BASE_URL,
        model=EMBEDDING_MODEL,
    )


# ── 動作確認用 ──
if __name__ == "__main__":
    emb = get_embeddings()
    test_text = "これはテスト文章です。"
    vector = emb.embed_query(test_text)
    print(f"入力: {test_text}")
    print(f"次元数: {len(vector)}")
    print(f"先頭5要素: {vector[:5]}")
