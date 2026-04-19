"""
fs_tools.py - Core File System Tools for LLM Integration
=========================================================
Provides read_file, list_files, write_file, search_in_file tools
that can be registered with any LLM's function-calling / tool-use API.
"""

import os
import json
import datetime
from pathlib import Path
from typing import Optional


# ──────────────────────────────────────────────
# Optional heavy dependencies (install as needed)
# ──────────────────────────────────────────────
try:
    import pdfplumber          # pip install pdfplumber
    PDF_SUPPORT = True
except ImportError:
    PDF_SUPPORT = False

try:
    from docx import Document  # pip install python-docx
    DOCX_SUPPORT = True
except ImportError:
    DOCX_SUPPORT = False


# ──────────────────────────────────────────────
# 1. read_file
# ──────────────────────────────────────────────
def read_file(filepath: str) -> dict:
    """
    Read a file (PDF / DOCX / TXT / any plain-text) and return its content.

    Returns:
        {
            "success": bool,
            "filepath": str,
            "filename": str,
            "extension": str,
            "size_bytes": int,
            "content": str,          # extracted text
            "error": str | None
        }
    """
    path = Path(filepath)
    result = {
        "success": False,
        "filepath": str(path.resolve()),
        "filename": path.name,
        "extension": path.suffix.lower(),
        "size_bytes": 0,
        "content": "",
        "error": None,
    }

    if not path.exists():
        result["error"] = f"File not found: {filepath}"
        return result

    result["size_bytes"] = path.stat().st_size
    ext = path.suffix.lower()

    try:
        if ext == ".pdf":
            if not PDF_SUPPORT:
                result["error"] = "pdfplumber not installed. Run: pip install pdfplumber"
                return result
            with pdfplumber.open(filepath) as pdf:
                pages = [page.extract_text() or "" for page in pdf.pages]
            result["content"] = "\n".join(pages)

        elif ext == ".docx":
            if not DOCX_SUPPORT:
                result["error"] = "python-docx not installed. Run: pip install python-docx"
                return result
            doc = Document(filepath)
            result["content"] = "\n".join(p.text for p in doc.paragraphs)

        else:
            # Treat as plain text (also covers .txt, .md, .csv, etc.)
            result["content"] = path.read_text(encoding="utf-8", errors="replace")

        result["success"] = True

    except Exception as exc:
        result["error"] = str(exc)

    return result


# ──────────────────────────────────────────────
# 2. list_files
# ──────────────────────────────────────────────
def list_files(directory: str, extension: Optional[str] = None) -> list:
    """
    List files in *directory*, optionally filtered by *extension* (e.g. '.pdf').

    Returns a list of dicts:
        [
            {
                "name": str,
                "filepath": str,
                "size_bytes": int,
                "modified": str   # ISO-8601 datetime
            },
            ...
        ]
    """
    dir_path = Path(directory)
    if not dir_path.exists():
        return [{"error": f"Directory not found: {directory}"}]
    if not dir_path.is_dir():
        return [{"error": f"Not a directory: {directory}"}]

    files = []
    for entry in dir_path.iterdir():
        if not entry.is_file():
            continue
        if extension and entry.suffix.lower() != extension.lower():
            continue
        stat = entry.stat()
        files.append({
            "name": entry.name,
            "filepath": str(entry.resolve()),
            "size_bytes": stat.st_size,
            "modified": datetime.datetime.fromtimestamp(stat.st_mtime).isoformat(),
        })

    return sorted(files, key=lambda f: f["name"])


# ──────────────────────────────────────────────
# 3. write_file
# ──────────────────────────────────────────────
def write_file(filepath: str, content: str) -> dict:
    """
    Write *content* to *filepath*, creating parent directories if needed.

    Returns:
        {
            "success": bool,
            "filepath": str,
            "bytes_written": int,
            "error": str | None
        }
    """
    path = Path(filepath)
    result = {
        "success": False,
        "filepath": str(path.resolve()),
        "bytes_written": 0,
        "error": None,
    }

    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        result["bytes_written"] = path.stat().st_size
        result["success"] = True
    except Exception as exc:
        result["error"] = str(exc)

    return result


# ──────────────────────────────────────────────
# 4. search_in_file
# ──────────────────────────────────────────────
def search_in_file(filepath: str, keyword: str, context_chars: int = 120) -> dict:
    """
    Case-insensitive keyword search inside a file.

    Returns:
        {
            "success": bool,
            "filepath": str,
            "keyword": str,
            "match_count": int,
            "matches": [
                {
                    "position": int,
                    "context": str   # text surrounding the match
                },
                ...
            ],
            "error": str | None
        }
    """
    result = {
        "success": False,
        "filepath": filepath,
        "keyword": keyword,
        "match_count": 0,
        "matches": [],
        "error": None,
    }

    # Reuse read_file to get text content
    file_data = read_file(filepath)
    if not file_data["success"]:
        result["error"] = file_data["error"]
        return result

    text = file_data["content"]
    lower_text = text.lower()
    lower_keyword = keyword.lower()

    start = 0
    while True:
        pos = lower_text.find(lower_keyword, start)
        if pos == -1:
            break
        ctx_start = max(0, pos - context_chars)
        ctx_end = min(len(text), pos + len(keyword) + context_chars)
        result["matches"].append({
            "position": pos,
            "context": text[ctx_start:ctx_end].strip(),
        })
        start = pos + 1

    result["match_count"] = len(result["matches"])
    result["success"] = True
    return result


# ──────────────────────────────────────────────
# Tool schemas for Anthropic / OpenAI APIs
# ──────────────────────────────────────────────
TOOL_SCHEMAS = [
    {
        "name": "read_file",
        "description": "Read a resume or any document file (PDF, DOCX, TXT). Returns the full text content and metadata.",
        "input_schema": {
            "type": "object",
            "properties": {
                "filepath": {"type": "string", "description": "Absolute or relative path to the file."}
            },
            "required": ["filepath"],
        },
    },
    {
        "name": "list_files",
        "description": "List files in a directory. Optionally filter by extension (e.g. .pdf, .txt).",
        "input_schema": {
            "type": "object",
            "properties": {
                "directory":  {"type": "string", "description": "Path to the directory to list."},
                "extension":  {"type": "string", "description": "Optional file extension filter, e.g. '.pdf'."},
            },
            "required": ["directory"],
        },
    },
    {
        "name": "write_file",
        "description": "Write text content to a file. Creates parent directories automatically.",
        "input_schema": {
            "type": "object",
            "properties": {
                "filepath": {"type": "string", "description": "Destination file path."},
                "content":  {"type": "string", "description": "Text content to write."},
            },
            "required": ["filepath", "content"],
        },
    },
    {
        "name": "search_in_file",
        "description": "Search for a keyword inside a file and return matching snippets with surrounding context.",
        "input_schema": {
            "type": "object",
            "properties": {
                "filepath":      {"type": "string", "description": "Path to the file to search."},
                "keyword":       {"type": "string", "description": "Keyword or phrase to search for (case-insensitive)."},
                "context_chars": {"type": "integer", "description": "Number of characters of context on each side of the match (default 120)."},
            },
            "required": ["filepath", "keyword"],
        },
    },
]

# Dispatcher used by the assistant loop
TOOL_FUNCTIONS = {
    "read_file":       read_file,
    "list_files":      list_files,
    "write_file":      write_file,
    "search_in_file":  search_in_file,
}


def dispatch_tool(tool_name: str, tool_input: dict):
    """Call the appropriate tool function and return its JSON-serialisable result."""
    fn = TOOL_FUNCTIONS.get(tool_name)
    if fn is None:
        return {"error": f"Unknown tool: {tool_name}"}
    return fn(**tool_input)
