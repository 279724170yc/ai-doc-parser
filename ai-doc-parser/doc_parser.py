"""
AI Doc Parser — 轻量级文档解析模块

为任何 AI Agent / ChatBot 项目添加文档解析能力。支持 txt / md / py / js
等 30+ 种文本文件的内容提取和 AI 上下文注入。零外部依赖，即插即用。

许可证: MIT
"""

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

# ── 支持的文件类型 ────────────────────────────────
SUPPORTED_EXTENSIONS = {
    ".txt", ".md", ".py", ".js", ".json", ".yml", ".yaml", ".css",
    ".html", ".xml", ".csv", ".log", ".ini", ".cfg", ".toml", ".sh",
    ".bat", ".ts", ".tsx", ".jsx", ".java", ".c", ".cpp", ".h",
    ".go", ".rs", ".rb", ".php", ".sql", ".r", ".m", ".swift", ".kt",
}

# MIME → 扩展名映射（用于浏览器上传时识别文件类型）
MIME_MAP = {
    "text/plain": ".txt", "text/markdown": ".md",
    "text/x-python": ".py", "text/javascript": ".js",
    "application/javascript": ".js", "text/x-javascript": ".js",
    "application/json": ".json", "text/yaml": ".yml",
    "text/x-yaml": ".yml", "text/css": ".css",
    "text/html": ".html", "text/xml": ".xml",
    "application/xml": ".xml", "text/csv": ".csv",
    "text/x-sh": ".sh", "application/x-sh": ".sh",
    "text/x-typescript": ".ts", "application/typescript": ".ts",
}

_ENCODINGS = ["utf-8", "gbk", "gb2312", "gb18030", "latin-1"]

_LANG_MAP = {
    ".py": "python", ".js": "javascript", ".ts": "typescript",
    ".tsx": "typescript", ".jsx": "javascript", ".java": "java",
    ".c": "c", ".cpp": "cpp", ".h": "c", ".go": "go",
    ".rs": "rust", ".rb": "ruby", ".php": "php", ".sql": "sql",
    ".r": "r", ".m": "matlab", ".swift": "swift", ".kt": "kotlin",
    ".sh": "bash", ".bat": "batch", ".css": "css", ".html": "html",
    ".xml": "xml", ".json": "json", ".yml": "yaml", ".yaml": "yaml",
    ".toml": "toml", ".ini": "ini", ".cfg": "ini",
}


@dataclass
class ParsedDocument:
    """文档解析结果"""
    filename: str           # 原始文件名
    extension: str          # 文件扩展名（含点）
    content: str            # 解码后的文本内容
    char_count: int = 0     # 字符数
    line_count: int = 0     # 行数
    byte_size: int = 0      # 原始字节数
    encoding: str = "utf-8" # 检测到的编码
    language: str = ""      # 推断的编程语言
    is_code: bool = False   # 是否为代码文件
    error: str = ""         # 解析错误（如有）


def _detect_encoding(raw: bytes) -> str:
    """自动检测文本编码，优先 UTF-8，失败则回退 GBK 系列"""
    if raw.startswith(b"\xef\xbb\xbf"):
        return "utf-8-sig"
    if raw.startswith(b"\xff\xfe"):
        return "utf-16-le"
    if raw.startswith(b"\xfe\xff"):
        return "utf-16-be"
    try:
        raw.decode("utf-8")
        return "utf-8"
    except UnicodeDecodeError:
        pass
    for enc in _ENCODINGS[1:]:
        try:
            raw.decode(enc)
            return enc
        except (UnicodeDecodeError, LookupError):
            continue
    return "latin-1"


def parse_document(
    filepath: Path,
    original_filename: str = "",
    raw_bytes: Optional[bytes] = None,
    max_bytes: int = 10 * 1024 * 1024,
) -> ParsedDocument:
    """
    解析文档文件，返回 ParsedDocument。

    Args:
        filepath: 文件路径（或任意 Path 对象，用于标识）
        original_filename: 原始文件名（如浏览器上传时的文件名）
        raw_bytes: 已读取的原始字节（避免重复 I/O）
        max_bytes: 最大允许的字节数（默认 10MB）

    Returns:
        ParsedDocument，即使解析失败也会返回（error 字段非空）
    """
    filename = original_filename or filepath.name
    ext = os.path.splitext(filename)[1].lower()

    if raw_bytes is None:
        try:
            raw_bytes = filepath.read_bytes()
        except Exception as e:
            return ParsedDocument(filename=filename, extension=ext,
                                  content="", error=f"读取文件失败: {e}")

    byte_size = len(raw_bytes)
    if byte_size > max_bytes:
        return ParsedDocument(filename=filename, extension=ext,
                              content="", byte_size=byte_size,
                              error=f"文件过大（超过 {max_bytes // 1024 // 1024}MB）")

    encoding = _detect_encoding(raw_bytes)
    try:
        content = raw_bytes.decode(encoding)
    except (UnicodeDecodeError, LookupError):
        try:
            content = raw_bytes.decode("latin-1")
            encoding = "latin-1"
        except Exception as e:
            return ParsedDocument(filename=filename, extension=ext,
                                  content="", byte_size=byte_size,
                                  error=f"无法解码: {e}")

    if content and content[0] == "\ufeff":
        content = content[1:]

    lines = content.split("\n")
    language = _LANG_MAP.get(ext, "")
    is_code = ext in {
        ".py", ".js", ".ts", ".tsx", ".jsx", ".java", ".c", ".cpp",
        ".h", ".go", ".rs", ".rb", ".php", ".sql", ".r", ".m",
        ".swift", ".kt", ".sh", ".bat",
    }

    return ParsedDocument(
        filename=filename, extension=ext, content=content,
        char_count=len(content), line_count=len(lines),
        byte_size=byte_size, encoding=encoding,
        language=language, is_code=is_code,
    )


def format_for_ai(doc: ParsedDocument, max_chars: int = 30000) -> str:
    """
    将文档格式化为适合注入 AI 对话上下文的 Markdown 文本。

    代码文件自动包裹在代码块中，超长内容自动截断并标注。
    """
    if doc.error:
        return f"[文件解析失败] {doc.filename}: {doc.error}"

    content = doc.content
    truncated = False
    if len(content) > max_chars:
        content = content[:max_chars]
        truncated = True

    lang_info = f" ({doc.language})" if doc.is_code and doc.language else ""
    header = f"[文件: {doc.filename}]{lang_info}\n"
    header += f"编码: {doc.encoding} | 大小: {doc.byte_size}B | "
    header += f"{doc.line_count}行\n"

    if truncated:
        header += f"⚠️ 内容过长已截断，仅展示前 {max_chars} 字符\n"

    if doc.is_code and doc.language:
        body = f"\n```{doc.language}\n{content}\n```"
    elif doc.extension == ".md":
        body = f"\n{content}"
    else:
        body = f"\n```\n{content}\n```"

    return header + body
