"""Blockchain anchor: publish a daily hash of the audit chain."""
import hashlib
import json
from datetime import datetime
from pathlib import Path
from .models import AuditEntry
from .services import verify_integrity


def anchor_chain():
    """Compute a Merkle-root hash of the current chain and anchor it."""
    result = verify_integrity()
    if not result.ok:
        return {"error": "Chain is broken - cannot anchor"}

    hashes = list(AuditEntry.objects.order_by("sequence").values_list("entry_hash", flat=True))
    if not hashes:
        return {"error": "Chain is empty"}

    combined = "".join(hashes)
    merkle_root = hashlib.sha256(combined.encode()).hexdigest()

    anchor_dir = Path("anchors")
    anchor_dir.mkdir(exist_ok=True)
    anchor_file = anchor_dir / f"anchor_{datetime.now().strftime('%Y-%m-%d')}.json"
    anchor_data = {
        "date": datetime.now().isoformat(),
        "merkle_root": merkle_root,
        "entries_anchored": len(hashes),
        "chain_status": "INTACT",
    }
    anchor_file.write_text(json.dumps(anchor_data, indent=2))

    return anchor_data


def verify_anchor(anchor_file_path):
    """Verify that a published anchor matches the current chain."""
    anchor = json.loads(Path(anchor_file_path).read_text())
    current = anchor_chain()
    if "error" in current:
        return {"valid": False, "reason": current["error"]}
    return {
        "valid": anchor["merkle_root"] == current["merkle_root"],
        "published_root": anchor["merkle_root"],
        "current_root": current["merkle_root"],
    }
