"""Persistent local production knowledge & user feedback store (retrieval-based, zero fake training)."""
import json
import tempfile
from datetime import datetime, timezone
from pathlib import Path

FEEDBACK_CATEGORIES = (
    "Approved",
    "Rejected",
    "Needs improvement",
    "Character inconsistency",
    "Incorrect body parts",
    "Incorrect rigging",
    "Incorrect background",
    "Incorrect voice",
    "Incorrect animation",
    "Preferred style",
)

POSITIVE_CATEGORIES = {"Approved", "Preferred style"}
NEGATIVE_CATEGORIES = set(FEEDBACK_CATEGORIES) - POSITIVE_CATEGORIES

KNOWLEDGE_SUBDIRS = (
    "character_references",
    "approved_characters",
    "approved_backgrounds",
    "rig_templates",
    "motion_library",
    "style_profiles",
    "voice_profiles",
    "user_preferences",
)


def default_knowledge_root() -> Path:
    return Path(__file__).resolve().parents[1] / "knowledge"


def ensure_knowledge_tree(kb_root: Path | None = None) -> Path:
    root = (kb_root or default_knowledge_root()).resolve()
    for sub in KNOWLEDGE_SUBDIRS:
        (root / sub).mkdir(parents=True, exist_ok=True)
    return root


def _index_path(kb_root: Path) -> Path:
    return kb_root / "knowledge_index.json"


def _load_index(kb_root: Path) -> dict:
    p = _index_path(kb_root)
    if p.is_file():
        return json.loads(p.read_text(encoding="utf-8-sig"))
    return {"entries": [], "feedback": [], "repairs": []}


def _save_index(kb_root: Path, data: dict) -> None:
    p = _index_path(kb_root)
    with tempfile.NamedTemporaryFile(mode="w", dir=kb_root, delete=False, encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
        tmp_name = fh.name
    Path(tmp_name).replace(p)


def record_asset_feedback(
    asset_id: str,
    asset_type: str,
    category: str,
    metadata: dict | None = None,
    notes: str = "",
    kb_root: Path | None = None,
) -> dict:
    """Record Approved / Rejected / repair feedback; rejected assets are excluded from positive retrieval."""
    if category not in FEEDBACK_CATEGORIES:
        raise ValueError(f"Unknown feedback category '{category}'. Expected one of {FEEDBACK_CATEGORIES}")
    root = ensure_knowledge_tree(kb_root)
    idx = _load_index(root)

    status = "approved" if category in POSITIVE_CATEGORIES else "rejected"
    entry = {
        "assetId": asset_id,
        "assetType": asset_type,
        "category": category,
        "status": status,
        "notes": notes,
        "metadata": metadata or {},
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }

    # Replace any existing status for same assetId+assetType so a later rejection removes approval
    idx["entries"] = [
        e for e in idx["entries"] if not (e.get("assetId") == asset_id and e.get("assetType") == asset_type)
    ]
    idx["entries"].append(entry)
    idx["feedback"].append(entry)
    _save_index(root, idx)
    return entry


def record_repair_strategy(error_code: str, strategy: str, succeeded: bool, kb_root: Path | None = None) -> dict:
    root = ensure_knowledge_tree(kb_root)
    idx = _load_index(root)
    item = {
        "errorCode": error_code,
        "strategy": strategy,
        "succeeded": bool(succeeded),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    idx["repairs"].append(item)
    _save_index(root, idx)
    return item


def search_knowledge(
    query: str = "",
    asset_type: str | None = None,
    approved_only: bool = True,
    kb_root: Path | None = None,
) -> list[dict]:
    """Search knowledge entries; when approved_only=True, never returns Rejected or Needs improvement entries."""
    root = ensure_knowledge_tree(kb_root)
    idx = _load_index(root)
    q = query.strip().lower()
    results = []
    for e in idx["entries"]:
        if approved_only and e.get("status") != "approved":
            continue
        if asset_type and e.get("assetType") != asset_type:
            continue
        haystack = json.dumps(e, ensure_ascii=False).lower()
        if not q or q in haystack:
            results.append(e)
    return results


def validate_training_request(
    dataset_dir: Path,
    base_model: str,
    rights_verified: bool,
    hardware_vram_gb: float,
    explicit_user_approval: bool,
) -> tuple[bool, list[str]]:
    """Strict safety gate ensuring optional LoRA/model training never runs silently or on invalid inputs."""
    blockers: list[str] = []
    if not explicit_user_approval:
        blockers.append("Explicit user approval is required before starting model training.")
    if not rights_verified:
        blockers.append("Dataset asset rights must be verified before training.")
    if not dataset_dir.is_dir() or not any(dataset_dir.iterdir()):
        blockers.append(f"Training dataset directory is missing or empty: {dataset_dir}")
    if not base_model.strip():
        blockers.append("Compatible base AI model must be specified.")
    if hardware_vram_gb < 6.0:
        blockers.append(f"Insufficient GPU VRAM ({hardware_vram_gb} GB) for local training.")
    return len(blockers) == 0, blockers
