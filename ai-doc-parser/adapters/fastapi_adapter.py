"""
FastAPI 适配器 — 将 Doc Parser 挂载到 FastAPI 应用

使用方法:
    from adapters.fastapi_adapter import create_doc_parser_router

    router = create_doc_parser_router()
    app.include_router(router)

默认提供 POST /api/doc/parse 端点。
"""

from pathlib import Path
from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse
from doc_parser import parse_document, format_for_ai, SUPPORTED_EXTENSIONS, MIME_MAP

__all__ = ["create_doc_parser_router", "create_doc_parser_endpoint"]

MAX_BYTES = 10 * 1024 * 1024  # 10MB


def create_doc_parser_endpoint(max_bytes: int = MAX_BYTES):
    """创建一个 FastAPI 端点函数（可手动挂载到已有 router）"""

    async def upload_document(file: UploadFile = File(...)):
        if not file.filename:
            raise HTTPException(400, "文件名为空")

        ext = Path(file.filename).suffix.lower()
        if ext not in SUPPORTED_EXTENSIONS:
            ct = (file.content_type or "").split(";")[0].strip()
            mapped = MIME_MAP.get(ct, "")
            if mapped not in SUPPORTED_EXTENSIONS:
                raise HTTPException(
                    400,
                    f"不支持的文件类型: {ext}。"
                    f"支持: {', '.join(sorted(SUPPORTED_EXTENSIONS))}"
                )

        raw = await file.read()
        if len(raw) > max_bytes:
            raise HTTPException(
                400, f"文件过大（最大 {max_bytes // 1024 // 1024}MB）"
            )

        doc = parse_document(
            filepath=Path(file.filename),
            original_filename=file.filename,
            raw_bytes=raw,
        )

        if doc.error:
            raise HTTPException(400, doc.error)

        context = format_for_ai(doc)

        return {
            "ok": True,
            "filename": doc.filename,
            "extension": doc.extension,
            "content": doc.content,
            "context_text": context,
            "char_count": doc.char_count,
            "line_count": doc.line_count,
            "byte_size": doc.byte_size,
            "encoding": doc.encoding,
            "language": doc.language,
            "is_code": doc.is_code,
        }

    return upload_document


def create_doc_parser_router(
    prefix: str = "/api/doc",
    max_bytes: int = MAX_BYTES,
) -> APIRouter:
    """创建一个 FastAPI Router，挂载 POST /parse 端点"""
    router = APIRouter(prefix=prefix, tags=["doc-parser"])
    endpoint = create_doc_parser_endpoint(max_bytes=max_bytes)
    router.post("/parse")(endpoint)
    return router
