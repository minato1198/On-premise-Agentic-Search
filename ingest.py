"""
ドキュメント取り込みスクリプト
docs/ フォルダからドキュメントを読み込み、チャンク分割して Qdrant に格納する。
"""

import sys
from pathlib import Path

from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import TextLoader, PyPDFLoader
from langchain_core.documents import Document
from qdrant_client import QdrantClient

from config import (
    DOCS_DIR,
    SUPPORTED_EXTENSIONS,
    CHUNK_SIZE,
    CHUNK_OVERLAP,
    QDRANT_STORAGE_PATH,
    QDRANT_COLLECTION_NAME,
    VECTOR_SIZE,
)
from embeddings import get_embeddings
from vectorstore import ensure_collection, get_qdrant_client
from langchain_qdrant import QdrantVectorStore
from qdrant_client.models import Distance, VectorParams


def load_documents(docs_dir: str) -> list[Document]:
    """docs/ フォルダ内のドキュメントを読み込む。"""
    docs_path = Path(docs_dir)
    if not docs_path.exists():
        print(f"ドキュメントフォルダが見つかりません: {docs_dir}")
        print(f"フォルダを作成します...")
        docs_path.mkdir(parents=True, exist_ok=True)
        return []

    documents = []
    files = list(docs_path.rglob("*"))
    supported_files = [f for f in files if f.suffix.lower() in SUPPORTED_EXTENSIONS]

    if not supported_files:
        print(f"対応ドキュメントが見つかりません。")
        print(f"対応形式: {', '.join(SUPPORTED_EXTENSIONS)}")
        return []

    for file_path in supported_files:
        try:
            ext = file_path.suffix.lower()
            if ext in [".txt", ".md"]:
                loader = TextLoader(str(file_path), encoding="utf-8")
            elif ext == ".pdf":
                loader = PyPDFLoader(str(file_path))
            else:
                continue

            loaded = loader.load()
            # メタデータにファイル情報を追加
            for doc in loaded:
                doc.metadata["source_file"] = file_path.name
                doc.metadata["source_path"] = str(file_path)
            documents.extend(loaded)
            print(f"  ✓ {file_path.name} ({len(loaded)} ページ)")

        except Exception as e:
            print(f"  ✗ {file_path.name} - エラー: {e}")

    return documents


def split_documents(documents: list[Document]) -> list[Document]:
    """ドキュメントをチャンクに分割する。"""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=["\n\n", "\n", "。", "、", " ", ""],
    )
    chunks = splitter.split_documents(documents)
    return chunks


def ingest(replace: bool = True) -> None:
    """ドキュメントの取り込みを実行する。"""
    print("=" * 50)
    print("ドキュメント取り込み開始")
    print("=" * 50)

    # 1. ドキュメント読み込み
    print(f"\n📂 ドキュメントフォルダ: {DOCS_DIR}")
    documents = load_documents(DOCS_DIR)
    if not documents:
        print("\n取り込むドキュメントがありません。docs/ フォルダにファイルを配置してください。")
        return

    print(f"\n読み込み完了: {len(documents)} ドキュメント")

    # 2. チャンク分割
    chunks = split_documents(documents)
    print(f"チャンク分割完了: {len(chunks)} チャンク "
          f"(サイズ={CHUNK_SIZE}, オーバーラップ={CHUNK_OVERLAP})")

    # 3. Qdrant にベクトル格納
    print(f"\n📦 Qdrant にベクトルを格納中...")

    client = get_qdrant_client()

    if replace:
        # 既存コレクションを削除して再作成
        collections = [c.name for c in client.get_collections().collections]
        if QDRANT_COLLECTION_NAME in collections:
            client.delete_collection(QDRANT_COLLECTION_NAME)
            print(f"  既存コレクション '{QDRANT_COLLECTION_NAME}' を削除しました。")

    # QdrantClient は一度閉じる（from_documents で新しい接続が作られるため）
    client.close()

    embeddings = get_embeddings()
    QdrantVectorStore.from_documents(
        documents=chunks,
        embedding=embeddings,
        path=QDRANT_STORAGE_PATH,
        collection_name=QDRANT_COLLECTION_NAME,
    )

    print(f"\n✅ 取り込み完了！ {len(chunks)} チャンクを Qdrant に格納しました。")


if __name__ == "__main__":
    replace_flag = "--append" not in sys.argv
    if not replace_flag:
        print("追記モードで実行します（既存データを保持）")
    ingest(replace=replace_flag)
