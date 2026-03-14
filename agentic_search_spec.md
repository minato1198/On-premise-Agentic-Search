# Agentic Search システム仕様書 (最新版)

社内ドキュメントを対象とした、オンプレミス環境で完結する自律型検索エージェントシステム。

## 1. システム全体構成

本システムは、全ての推論とデータ保持をローカル環境（Windows）で完結させる構成をとる。

### 構成要素
| コンポーネント | 採用技術 | 役割 |
| :--- | :--- | :--- |
| **推論サーバー** | **LM Studio** | LLM (チャット) および Embedding (ベクトル化) の提供 |
| **ベクトルDB** | **Qdrant** | ローカルストレージモードでのベクトル・ドキュメント管理 |
| **エージェント** | **LangGraph** | ReAct パターンによる思考・検索・回答ループの制御 |
| **APIサーバー** | **FastAPI** | Open WebUI 等の外部フロントエンドと通信する OpenAI 互換 API |
| **フロントエンド** | **Open WebUI** | チャット・ドキュメント管理用の高機能 UI |

## 2. 推論モデル仕様

LM Studio にて以下のモデルをロードして使用する。

- **LLM (Chat)**: `qwen/qwen3.5-9b` (または同等クラス)
- **Embedding**: `text-embedding-bge-m3`

## 3. インフラ・開発環境

- **OS**: Windows 10/11
- **Python**: 3.11 (一貫性のため 3.11 に統一)
- **仮想環境**:
  - `.venv`: Agent サーバー用
  - `.venv-webui`: Open WebUI 用 (依存関係衝突回避のため分離)

## 4. ソフトウェアアーキテクチャ

### モジュール構成
- `config.py`: 環境変数・定数管理。LM Studio / Qdrant の接続情報を集約。
- `embeddings.py`: LM Studio 互換の独自 Embedding クラス実装。
- `vectorstore.py`: Qdrant ローカルストレージの初期化・検索・保存。
- `ingest.py`: `docs/` 内のドキュメントを読み込み、チャンク分割してベクトルDBへ登録。
- `agent.py`: LangGraph によるエージェントグラフ定義。`search_documents` ツールを含む。
- `server.py`: FastAPI による `/v1/chat/completions` エンドポイント提供 (Streaming 対応)。

## 5. 検索 (RAG) 仕様

- **ドキュメントローダー**: PDF, Markdown, テキスト形式に対応。
- **チャンク分割**: 
  - 1000文字 / オーバーラップ 200文字。
- **検索方式**: 
  - ベクトル類似度検索 (Embedding: bge-m3)。

## 6. セットアップ・運用フロー

1. **LM Studio 起動**: LLM および Embedding モデルをマルチモデルセッションでロード。
2. **インゲスト**: `python ingest.py` でドキュメントをDB化。
3. **サーバー起動**: `start_agent.bat` および `start_webui.bat` を実行。
4. **利用**: Open WebUI から `agentic-search` モデルを選択して対話。

## 7. 更新履歴
- 2026-03-14: システム構成の変更に伴う大幅刷新 (LM Studio 採用、Qdrant Local 移行、Python 3.11 統一)。
- 2026-03-13: 初版作成
