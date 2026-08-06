"""
Flask 适配器 — 将 Doc Parser 挂载到 Flask 应用

使用方法:
    from adapters.flask_adapter import register_doc_parser

    register_doc_parser(app)                    # 默认注册 /api/doc/parse
    register_doc_parser(app, route="/parse")    # 自定义路由
"""

from pathlib import Path
from flask import request, jsonify, Blueprint
from doc_parser import parse_document, format_for_ai, SUPPORTED_EXTENSIONS, MIME_MAP

MAX_BYTES = 10 * 1024 * 1024  # 10MB


def _handle_upload(max_bytes: int = MAX_BYTES):
    """处理上传请求的内部函数"""
    if "file" not in request.files:
        return jsonify({"ok": False, "detail": "未找到上传文件"}), 400

    file = request.files["file"]
    if not file.filename:
        return jsonify({"ok": False, "detail": "文件名为空"}), 400

    ext = Path(file.filename).suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        ct = (file.content_type or "").split(";")[0].strip()
        mapped = MIME_MAP.get(ct, "")
        if mapped not in SUPPORTED_EXTENSIONS:
            return jsonify({
                "ok": False,
                "detail": f"不支持的文件类型: {ext}。"
                          f"支持: {', '.join(sorted(SUPPORTED_EXTENSIONS))}"
            }), 400

    raw = file.read()
    if len(raw) > max_bytes:
        return jsonify({
            "ok": False,
            "detail": f"文件过大（最大 {max_bytes // 1024 // 1024}MB）"
        }), 400

    doc = parse_document(
        filepath=Path(file.filename),
        original_filename=file.filename,
        raw_bytes=raw,
    )

    if doc.error:
        return jsonify({"ok": False, "detail": doc.error}), 400

    context = format_for_ai(doc)

    return jsonify({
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
    })


def register_doc_parser(app, route: str = "/api/doc/parse", max_bytes: int = MAX_BYTES):
    """在 Flask 应用上注册文档解析路由"""
    app.add_url_rule(
        route, "doc_parser",
        lambda: _handle_upload(max_bytes),
        methods=["POST"],
    )


def create_doc_parser_blueprint(
    prefix: str = "/api/doc",
    max_bytes: int = MAX_BYTES,
) -> Blueprint:
    """创建 Flask Blueprint，提供 /parse 端点"""
    bp = Blueprint("doc_parser", __name__, url_prefix=prefix)

    @bp.post("/parse")
    def parse():
        return _handle_upload(max_bytes)

    return bp
