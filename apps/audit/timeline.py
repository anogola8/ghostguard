"""Build a forensic timeline for any entity by combining
AuditEntries, Payouts, Detections, and Disputes."""
from django.utils import timezone
from .models import AuditEntry
from apps.programs.models import Payout
from apps.beneficiaries.models import Dispute


def build_beneficiary_timeline(beneficiary):
    """Return a chronological list of events for a beneficiary."""
    events = []

    # 1. Registration event
    events.append({
        "timestamp": beneficiary.registered_at,
        "type": "REGISTERED",
        "icon": "[+]",
        "title": "Registered in " + beneficiary.program.name,
        "detail": "Village: " + (beneficiary.village or "N/A"),
        "severity": "info",
    })

    # 2. Duplicate detection flags
    if beneficiary.detection_flags:
        for flag in beneficiary.detection_flags:
            events.append({
                "timestamp": beneficiary.registered_at,
                "type": "FLAG",
                "icon": "[!]",
                "title": str(flag.get("layer", "DETECTED")) + " flag triggered",
                "detail": flag.get("reason", "No reason given"),
                "severity": "danger",
            })

    # 3. Payout events
    for payout in Payout.objects.filter(beneficiary=beneficiary).order_by("paid_at"):
        events.append({
            "timestamp": payout.paid_at,
            "type": "PAYOUT",
            "icon": "[$]",
            "title": f"Paid KSh {payout.amount:,.2f}",
            "detail": f"Reference: {payout.reference}",
            "severity": "success",
        })

    # 4. Dispute events
    for dispute in Dispute.objects.filter(beneficiary=beneficiary).order_by("created_at"):
        events.append({
            "timestamp": dispute.created_at,
            "type": "DISPUTE",
            "icon": "[?]",
            "title": f"Dispute filed ({dispute.get_status_display()})",
            "detail": dispute.reason[:100],
            "severity": "warning",
        })
        if dispute.resolved_at:
            events.append({
                "timestamp": dispute.resolved_at,
                "type": "DISPUTE_RESOLVED",
                "icon": "[OK]",
                "title": "Dispute resolved",
                "detail": dispute.get_status_display(),
                "severity": "success",
            })

    # 5. Audit entries mentioning this beneficiary's public_id
    for entry in AuditEntry.objects.filter(
        payload__public_id=beneficiary.public_id
    ).order_by("created_at")[:20]:
        events.append({
            "timestamp": entry.created_at,
            "type": "AUDIT",
            "icon": "[*]",
            "title": "Audit: " + entry.get_event_type_display(),
            "detail": "By " + (entry.actor_username or "system"),
            "severity": "info",
        })

    events.sort(key=lambda e: e["timestamp"])
    return events
