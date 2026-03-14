"""
ベクトルDB管理モジュール
Qdrant ローカルモードの初期化・検索インターフェースを提供する。
"""

from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams
from langchain_qdrant import QdrantVectorStore

from config import (
    QDRANT_STORAGE_PATH,
    QDRANT_COLLECTION_NAME,
    VECTOR_SIZE,
    SEARCH_TOP_K,
)
from embeddings import get_embeddings


def get_qdrant_client() -> QdrantClient:
    """Qdrant ローカルモードクライアントを返す。"""
    return QdrantClient(path=QDRANT_STORAGE_PATH)


def ensure_collection(client: QdrantClient) -> None:
    """コレクションが存在しない場合は作成する。"""
    collections = [c.name for c in client.get_collections().collections]
    if QDRANT_COLLECTION_NAME not in collections:
        client.create_collection(
            collection_name=QDRANT_COLLECTION_NAME,
            vectors_config=VectorParams(
                size=VECTOR_SIZE,
                distance=Distance.COSINE,
            ),
        )
        print(f"コレクション '{QDRANT_COLLECTION_NAME}' を作成しました。")
    else:
        print(f"コレクション '{QDRANT_COLLECTION_NAME}' は既に存在します。")


def get_vectorstore() -> QdrantVectorStore:
    """LangChain 互換の VectorStore インスタンスを返す。"""
    embeddings = get_embeddings()
    return QdrantVectorStore.from_existing_collection(
        embedding=embeddings,
        collection_name=QDRANT_COLLECTION_NAME,
        path=QDRANT_STORAGE_PATH,
    )


def get_retriever(search_kwargs: dict | None = None):
    """VectorStore から Retriever を取得する。"""
    if search_kwargs is None:
        search_kwargs = {"k": SEARCH_TOP_K}
    store = get_vectorstore()
    return store.as_retriever(search_kwargs=search_kwargs)


# ── 動作確認用 ──
if __name__ == "__main__":
    client = get_qdrant_client()
    ensure_collection(client)
    info = client.get_collection(QDRANT_COLLECTION_NAME)
    print(f"コレクション情報: points_count={info.points_count}, "
          f"vectors_count={info.vectors_count}")
