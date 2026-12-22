import os
from pathlib import Path
from typing import Optional, Dict, Any, List
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

router = APIRouter(prefix="/api/ide", tags=["IDE Live Code Management"])

# Base repository roots
# Roots are derived from this file's location so the IDE works on any machine.
# app -> backend -> 01_KAVACH_Platform -> kavach_platform -> "PRJ-IV &AgenticAi Final Work"
PRJ4_ROOT = Path(__file__).resolve().parents[4]
_env_root = os.environ.get("KAVACH_WORKSPACE_ROOT")
if _env_root:
    WORKSPACE_ROOT = Path(_env_root).resolve()
elif (PRJ4_ROOT.parent / "viva_prep.md").exists() or (PRJ4_ROOT.parent / "agentic ai mid sem").exists():
    WORKSPACE_ROOT = PRJ4_ROOT.parent.resolve()
else:
    WORKSPACE_ROOT = PRJ4_ROOT
MIDSEM_ROOT = (WORKSPACE_ROOT / "agentic ai mid sem").resolve()

ALLOWED_ROOTS = [WORKSPACE_ROOT, PRJ4_ROOT, MIDSEM_ROOT]
IGNORED_DIRS = {".git", "__pycache__", ".pytest_cache", "node_modules", ".venv", "venv", ".idea", ".vscode", "temp"}
ALLOWED_EXTS = {".py", ".js", ".html", ".css", ".json", ".md", ".bat", ".ps1", ".yml", ".yaml", ".txt", ".sh", ".sql"}

# Priority mappings for common single-filename lookups
COMMON_PRIORITIES = {
    "index.html": [
        PRJ4_ROOT / "kavach_platform" / "01_KAVACH_Platform" / "frontend" / "index.html",
        MIDSEM_ROOT / "kavach_platform" / "01_KAVACH_Platform" / "frontend" / "index.html",
    ],
    "app.js": [
        PRJ4_ROOT / "kavach_platform" / "01_KAVACH_Platform" / "frontend" / "app.js",
        MIDSEM_ROOT / "kavach_platform" / "01_KAVACH_Platform" / "frontend" / "app.js",
    ],
    "console.html": [
        PRJ4_ROOT / "kavach_platform" / "01_KAVACH_Platform" / "frontend" / "console.html",
        MIDSEM_ROOT / "kavach_platform" / "01_KAVACH_Platform" / "frontend" / "console.html",
    ],
    "style.css": [
        PRJ4_ROOT / "kavach_platform" / "01_KAVACH_Platform" / "frontend" / "style.css",
        MIDSEM_ROOT / "kavach_platform" / "01_KAVACH_Platform" / "frontend" / "style.css",
    ],
    "midsem.html": [
        PRJ4_ROOT / "kavach_platform" / "01_KAVACH_Platform" / "frontend" / "midsem.html",
        MIDSEM_ROOT / "kavach_platform" / "01_KAVACH_Platform" / "frontend" / "midsem.html",
    ],
    "viva_prep.md": [
        WORKSPACE_ROOT / "viva_prep.md",
        PRJ4_ROOT / "README.md",
        MIDSEM_ROOT / "README.md",
    ],
    "readme.md": [
        WORKSPACE_ROOT / "README.md",
        PRJ4_ROOT / "README.md",
    ]
}

def resolve_target_path(req_path: str) -> Optional[Path]:
    """Safely resolves requested file path inside workspace boundaries with strict priority."""
    if not req_path:
        return None
    
    clean_path = req_path.strip().replace("/", os.sep).replace("\\", os.sep)
    target = Path(clean_path)
    
    # 1. Direct check if absolute
    if target.is_absolute():
        try:
            resolved = target.resolve()
            if WORKSPACE_ROOT in resolved.parents or resolved == WORKSPACE_ROOT:
                if resolved.is_file():
                    return resolved
        except Exception:
            pass

    # 2. Check prioritized common filenames if path is bare filename
    basename = target.name.lower()
    if "/" not in req_path and "\\" not in req_path and basename in COMMON_PRIORITIES:
        for p in COMMON_PRIORITIES[basename]:
            if p.exists() and p.is_file():
                return p.resolve()

    # 3. Check candidate relative paths
    candidates = [
        (WORKSPACE_ROOT / clean_path).resolve(),
        (PRJ4_ROOT / clean_path).resolve(),
        (MIDSEM_ROOT / clean_path).resolve(),
        (PRJ4_ROOT / "imp_files" / clean_path).resolve(),
        (MIDSEM_ROOT / "imp_files" / clean_path).resolve(),
        (PRJ4_ROOT / "kavach_platform" / clean_path).resolve(),
        (MIDSEM_ROOT / "kavach_platform" / clean_path).resolve(),
    ]

    for cand in candidates:
        try:
            if cand.is_file() and (WORKSPACE_ROOT in cand.parents or cand == WORKSPACE_ROOT):
                return cand
        except Exception:
            continue

    # 4. Fallback: Search by basename, preferring 01_KAVACH_Platform / imp_files over motion_graphics
    filename = target.name
    matches = []
    for root in [PRJ4_ROOT, MIDSEM_ROOT, WORKSPACE_ROOT]:
        if root.exists():
            for match in root.rglob(filename):
                try:
                    if match.is_file() and not any(part in match.parts for part in IGNORED_DIRS):
                        resolved_m = match.resolve()
                        matches.append(resolved_m)
                except Exception:
                    continue

    if matches:
        for m in matches:
            m_str = str(m).replace("\\", "/")
            if "01_KAVACH_Platform" in m_str or "imp_files" in m_str or "bharat_core_banking" in m_str:
                return m
        return matches[0]

    return None

class SaveFileRequest(BaseModel):
    path: str
    content: str

@router.get("/file")
def get_live_file(path: str = Query(..., description="Relative or absolute path of file")):
    """Read actual live code from disk."""
    resolved = resolve_target_path(path)
    if not resolved or not resolved.is_file():
        raise HTTPException(status_code=404, detail=f"File not found on disk: {path}")

    try:
        try:
            with open(resolved, "r", encoding="utf-8") as f:
                content = f.read()
        except UnicodeDecodeError:
            with open(resolved, "r", encoding="latin-1") as f:
                content = f.read()

        total_lines = len(content.splitlines())
        size_bytes = len(content.encode("utf-8"))
        
        try:
            rel_display = str(resolved.relative_to(WORKSPACE_ROOT)).replace("\\", "/")
        except ValueError:
            rel_display = resolved.name

        ext = resolved.suffix.lower()
        lang_map = {
            ".py": "python",
            ".js": "javascript",
            ".html": "html",
            ".css": "css",
            ".json": "json",
            ".md": "markdown",
            ".bat": "bat",
            ".ps1": "powershell",
            ".yml": "yaml",
            ".yaml": "yaml"
        }

        return {
            "success": True,
            "path": str(resolved),
            "rel_path": rel_display,
            "filename": resolved.name,
            "language": lang_map.get(ext, "plaintext"),
            "total_lines": total_lines,
            "size_bytes": size_bytes,
            "content": content
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to read file: {str(e)}")

@router.post("/save")
def save_live_file(req: SaveFileRequest):
    """Save edited code directly back to the physical disk file."""
    resolved = resolve_target_path(req.path)
    if not resolved:
        clean_path = req.path.strip().replace("/", os.sep).replace("\\", os.sep)
        candidate = (WORKSPACE_ROOT / clean_path).resolve()
        try:
            if WORKSPACE_ROOT in candidate.parents:
                resolved = candidate
                resolved.parent.mkdir(parents=True, exist_ok=True)
            else:
                raise HTTPException(status_code=400, detail="Cannot create files outside workspace root.")
        except Exception:
            raise HTTPException(status_code=400, detail="Invalid target path.")

    try:
        if WORKSPACE_ROOT not in resolved.parents and resolved != WORKSPACE_ROOT:
            raise HTTPException(status_code=403, detail="Security violation: Target is outside workspace boundaries.")
    except Exception:
        raise HTTPException(status_code=403, detail="Security violation.")

    try:
        with open(resolved, "w", encoding="utf-8") as f:
            f.write(req.content)

        total_lines = len(req.content.splitlines())
        size_bytes = len(req.content.encode("utf-8"))

        return {
            "success": True,
            "message": f"Saved {resolved.name} to disk successfully!",
            "path": str(resolved),
            "filename": resolved.name,
            "total_lines": total_lines,
            "size_bytes": size_bytes
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save file: {str(e)}")

def scan_real_directory(dir_path: Path, max_depth: int = 6, current_depth: int = 0) -> List[Dict[str, Any]]:
    """Recursively scans the real directory tree for live interactive navigation."""
    if current_depth > max_depth or not dir_path.exists():
        return []
    
    entries = []
    try:
        items = sorted(list(dir_path.iterdir()), key=lambda x: (not x.is_dir(), x.name.lower()))
    except Exception:
        return []

    for item in items:
        if item.name.startswith(".") and item.name not in {".github"}:
            continue
        if item.name in IGNORED_DIRS:
            continue
            
        try:
            rel = str(item.relative_to(WORKSPACE_ROOT)).replace("\\", "/")
        except ValueError:
            rel = item.name

        if item.is_dir():
            sub = scan_real_directory(item, max_depth, current_depth + 1)
            if sub:
                entries.append({
                    "name": item.name,
                    "type": "folder",
                    "path": rel,
                    "open": current_depth < 2 or item.name in {
                        "imp_files", "kavach_platform", "01_KAVACH_Platform", "frontend",
                        "01_Google_ADK", "02_CrewAI", "03_Guardrails_And_Security",
                        "04_Agentic_Design_Patterns", "bharat_core_banking", "live_agent_swarm"
                    },
                    "children": sub
                })
        elif item.is_file():
            if item.suffix.lower() in ALLOWED_EXTS:
                size_bytes_file = 0
                try:
                    with open(item, "rb") as file_handle:
                        size_bytes_file = len(file_handle.read())
                except Exception:
                    size_bytes_file = 0
                size_kb = round(size_bytes_file / 1024, 1)
                badge = "PY" if item.suffix == ".py" else item.suffix[1:].upper()
                entries.append({
                    "name": item.name,
                    "type": "file",
                    "path": rel,
                    "badge": badge,
                    "size_kb": size_kb
                })
    return entries

@router.get("/tree")
def get_live_project_tree():
    """Return an active navigable tree of all real files across the entire workspace."""
    tree = scan_real_directory(WORKSPACE_ROOT, max_depth=6)
    return {"success": True, "tree": tree}
