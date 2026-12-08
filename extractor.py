"""
extractor.py
Safely unpack an uploaded ZIP and read the code files inside it.
"""

import atexit
import io
import os
import re
import shutil
import tempfile
import zipfile

LANGUAGES = {
    ".py": "python", ".js": "javascript", ".jsx": "jsx", ".mjs": "javascript",
    ".cjs": "javascript", ".ts": "typescript", ".tsx": "tsx", ".java": "java",
    ".c": "c", ".h": "c", ".cpp": "cpp", ".hpp": "cpp", ".cc": "cpp",
    ".cs": "csharp", ".go": "go", ".rb": "ruby", ".php": "php", ".rs": "rust",
    ".kt": "kotlin", ".swift": "swift", ".dart": "dart", ".r": "r",
    ".sql": "sql", ".sh": "bash", ".html": "html", ".css": "css",
    ".scss": "scss", ".vue": "html",
}

# libraries and build output: not the user's own code
SKIP_FOLDERS = {
    "node_modules", ".git", "venv", ".venv", "env", "__pycache__", "dist",
    "build", ".next", "__macosx", "site-packages", "target", "coverage",
    "vendor", ".idea", ".vscode",
}

MAX_FILES = 500
MAX_FILE_BYTES = 1_000_000
MAX_TOTAL_BYTES = 50_000_000


def detect_language(path: str) -> str:
    return LANGUAGES.get(os.path.splitext(path)[1].lower(), "text")


def _safe_parts(name: str) -> list[str] | None:
    """Split a path from the ZIP. None means: skip this entry."""
    parts = [p for p in name.replace("\\", "/").split("/") if p not in ("", ".")]
    if not parts or ".." in parts or ":" in parts[0]:
        return None
    if any(p.lower() in SKIP_FOLDERS for p in parts[:-1]):
        return None
    filename = parts[-1].lower()
    if filename.startswith("._") or ".min." in filename:
        return None
    if detect_language(filename) == "text":
        return None
    # replace characters that Windows does not allow in file names
    return [re.sub(r'[<>:"|?*\x00-\x1f]', "_", p).rstrip(" .") or "_" for p in parts]


def extract_zip_safely(uploaded) -> list[str]:
    """Extract only code files into a temporary folder and return their paths."""
    try:
        archive = zipfile.ZipFile(io.BytesIO(uploaded.read()))
    except zipfile.BadZipFile as e:
        raise ValueError("This is not a valid ZIP file.") from e

    folder = tempfile.mkdtemp(prefix="analyzer_")
    atexit.register(shutil.rmtree, folder, ignore_errors=True)
    paths: list[str] = []
    seen: set[str] = set()
    total = 0

    with archive:
        for member in archive.infolist():
            if member.is_dir():
                continue
            parts = _safe_parts(member.filename)
            if parts is None:
                continue
            key = "/".join(parts).lower()
            if key in seen:
                continue
            if len(paths) >= MAX_FILES:
                break
            try:
                with archive.open(member) as source:
                    # never trust the size written in the ZIP: stop at the limit
                    data = source.read(MAX_FILE_BYTES + 1)
            except RuntimeError as e:
                raise ValueError("Password protected ZIP files are not supported.") from e
            except (zipfile.BadZipFile, NotImplementedError, OSError):
                continue

            total += len(data)
            if total > MAX_TOTAL_BYTES:
                raise ValueError("The code in this ZIP is larger than 50 MB.")

            target = os.path.join(folder, *parts)
            try:
                os.makedirs(os.path.dirname(target), exist_ok=True)
                with open(target, "wb") as f:
                    f.write(data)
            except OSError:  # for example a path too long for Windows
                continue
            seen.add(key)
            paths.append(target)

    return paths


def read_code_file(path: str) -> str:
    """Return the file as text. Raises ValueError if it should not be analyzed."""
    with open(path, "rb") as f:
        data = f.read(MAX_FILE_BYTES + 1)
    if len(data) > MAX_FILE_BYTES:
        raise ValueError("file is larger than 1 MB")
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return data.decode("utf-16", errors="replace")
    if b"\x00" in data:
        raise ValueError("binary file, not source code")
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp1252", errors="replace")
