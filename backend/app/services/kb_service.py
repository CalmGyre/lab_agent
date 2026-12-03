from datetime import datetime
import logging
import os
from pathlib import Path

import chromadb
from chromadb.api.models.Collection import Collection
from chromadb.utils import embedding_functions

from app.common.exceptions import BusinessException
from app.config import BASE_DIR

logger = logging.getLogger(__name__)

KB_DIR = BASE_DIR / "data" / "kb"
CHROMA_DIR = BASE_DIR / "data" / "chroma"
EMBEDDING_MODEL_NAME = "BAAI/bge-small-zh-v1.5"
ALLOWED_KB_EXTENSIONS = {".md", ".txt"}
MAX_KB_FILE_SIZE = 5 * 1024 * 1024  # 5MB

_collection: Collection | None = None
_embedding_fn = None


def _doc_id_for(path: Path) -> str:
    """保持历史 .md 文件以 stem 作为 ID，其他后缀以完整文件名作为 ID"""
    return path.stem if path.suffix.lower() == ".md" else path.name


def _validate_kb_filename(filename: str | None) -> str:
    if not filename or not filename.strip():
        raise BusinessException(message="文件名不能为空")
    safe_name = os.path.basename(filename.strip())
    if (
        not safe_name
        or safe_name in {".", ".."}
        or "/" in safe_name
        or "\\" in safe_name
        or ".." in safe_name
    ):
        raise BusinessException(message="非法的文件名")
    ext = Path(safe_name).suffix.lower()
    if ext not in ALLOWED_KB_EXTENSIONS:
        raise BusinessException(
            message=f"不支持的知识库文件格式：{ext or '无后缀'}，仅支持 .md、.txt 文件"
        )
    return safe_name


def _decode_text(raw: bytes) -> str:
    for encoding in ("utf-8-sig", "gb18030"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise BusinessException(message="文件编码不支持，请上传 UTF-8 编码的文本文件")


def _file_info(path: Path) -> dict:
    stat = path.stat()
    return {
        "name": path.name,
        "size": stat.st_size,
        "updated_at": datetime.fromtimestamp(stat.st_mtime).strftime(
            "%Y-%m-%d %H:%M:%S"
        ),
    }


def get_embedding_fn():
    """懒加载 embedding 模型：只加载一次，之后复用同一个实例"""
    global _embedding_fn
    if _embedding_fn is not None:
        return _embedding_fn
    _embedding_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
        model_name=EMBEDDING_MODEL_NAME
    )
    return _embedding_fn


def warmup() -> None:
    """启动时预热：把模型加载 + 首次检索的开销付在启动阶段"""
    col = get_collection()
    if col.count() > 0:
        col.query(query_texts=["预热"], n_results=1)


def get_collection() -> Collection:
    """向量库的初始化（单例缓存）"""
    global _collection
    if _collection is not None:
        return _collection
    KB_DIR.mkdir(parents=True, exist_ok=True)
    CHROMA_DIR.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    col = client.get_or_create_collection(
        name="lab_kb", embedding_function=get_embedding_fn()
    )
    if col.count() == 0:
        ids = []
        docs = []
        metas = []
        for path in sorted(KB_DIR.iterdir()):
            if not path.is_file() or path.suffix.lower() not in ALLOWED_KB_EXTENSIONS:
                continue
            text = _decode_text(path.read_bytes()).strip()
            if not text:
                continue
            docs.append(text)
            ids.append(_doc_id_for(path))
            metas.append({"source": path.name})
        if docs:
            col.add(ids=ids, documents=docs, metadatas=metas)
    _collection = col
    return col


# 保留旧名兼容
get_collcetion = get_collection


def list_files() -> list[dict]:
    """列出当前知识库目录中的所有文件"""
    KB_DIR.mkdir(parents=True, exist_ok=True)
    files = [
        path
        for path in KB_DIR.iterdir()
        if path.is_file() and path.suffix.lower() in ALLOWED_KB_EXTENSIONS
    ]
    files.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return [_file_info(path) for path in files]


def save_file(filename: str | None, raw: bytes) -> dict:
    """保存上传的知识库文件并同步写入向量库（失败时回滚磁盘文件）"""
    safe_name = _validate_kb_filename(filename)
    if len(raw) > MAX_KB_FILE_SIZE:
        raise BusinessException(
            message=f"知识库文件不能超过 {MAX_KB_FILE_SIZE // 1024 // 1024}MB"
        )
    text = _decode_text(raw).strip()
    if not text:
        raise BusinessException(message="知识库文件内容不能为空")

    KB_DIR.mkdir(parents=True, exist_ok=True)
    target_path = KB_DIR / safe_name
    old_bytes = target_path.read_bytes() if target_path.exists() else None
    target_path.write_text(text, encoding="utf-8")

    try:
        col = get_collection()
        existing = col.get(where={"source": safe_name})
        existing_ids = existing.get("ids") or []
        if existing_ids:
            col.delete(ids=existing_ids)
        col.upsert(
            ids=[_doc_id_for(target_path)],
            documents=[text],
            metadatas=[{"source": safe_name}],
        )
    except Exception:
        # 向量库写入失败时恢复磁盘文件状态，避免文件与向量库不一致
        if old_bytes is not None:
            target_path.write_bytes(old_bytes)
        else:
            target_path.unlink(missing_ok=True)
        raise

    return _file_info(target_path)


def delete_file(filename: str) -> None:
    """删除知识库文件并同步移除向量库记录"""
    safe_name = _validate_kb_filename(filename)
    target_path = KB_DIR / safe_name
    if not target_path.exists() or not target_path.is_file():
        raise BusinessException(message="知识库文件不存在", code=404)

    col = get_collection()
    existing = col.get(where={"source": safe_name})
    existing_ids = existing.get("ids") or []
    if existing_ids:
        col.delete(ids=existing_ids)
    target_path.unlink(missing_ok=True)


def search(query: str) -> str:
    """根据关键字检索向量知识库"""
    col = get_collection()
    if col.count() == 0:
        return ""
    limit = min(5, col.count())
    res = col.query(query_texts=[query], n_results=limit)
    docs = (res.get("documents") or [[]])[0]
    metas = (res.get("metadatas") or [[]])[0]
    distances = (res.get("distances") or [[]])[0]

    score_parts = []
    for doc, meta, dist in zip(docs, metas, distances):
        score = 1 / (1 + dist)
        if score < 0.5:
            continue
        name = (meta or {}).get("source") or ""
        score_parts.append({"score": score, "content": f"[{name}]\n{doc}"})
    logger.debug("KB search score_parts count=%d", len(score_parts))
    score_parts.sort(key=lambda x: x["score"], reverse=True)
    final_parts = [item["content"] for item in score_parts[:2]]
    return "\n\n".join(final_parts)
