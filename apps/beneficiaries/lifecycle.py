"""Beneficiary lifecycle tracking."""
from django.utils import timezone
from apps.programs.models import Payout


def get_beneficiary_lifecycle(beneficiary):
    """Return the full lifecycle stages of a beneficiary."""
    stages = []

    # Stage 1: Registration
    stages.append({
        "stage": "REGISTERED",
        "icon": "📝",
        "label": "Registered",
        "date": beneficiary.registered_at,
        "status": "COMPLETED",
        "detail": f"Registered in {beneficiary.program.name}",
    })

    # Stage 2: Verification (ID reference)
    has_id = bool(beneficiary.id_reference_hash)
    stages.append({
        "stage": "VERIFIED",
        "icon": "✓",
        "label": "Identity Verified",
        "date": beneficiary.registered_at if has_id else None,
        "status": "COMPLETED" if has_id else "PENDING",
        "detail": "ID reference hashed and stored" if has_id else "No ID reference provided",
    })

    # Stage 3: Flagged (if applicable)
    if beneficiary.detection_flags:
        stages.append({
            "stage": "FLAGGED",
            "icon": "🚩",
            "label": "Under Review",
            "date": beneficiary.registered_at,
            "status": "RESOLVED" if beneficiary.status == "ACTIVE" else "OPEN",
            "detail": f"{len(beneficiary.detection_flags)} flag(s) detected",
        })

    # Stage 4: First payout
    payouts = Payout.objects.filter(beneficiary=beneficiary).order_by("paid_at")
    first_payout = payouts.first()
    stages.append({
        "stage": "FIRST_PAYOUT",
        "icon": "💰",
        "label": "First Payment",
        "date": first_payout.paid_at if first_payout else None,
        "status": "COMPLETED" if first_payout else "PENDING",
        "detail": f"KSh {first_payout.amount:,.0f} via {first_payout.reference}" if first_payout else "Awaiting first disbursement",
    })

    # Stage 5: Total received
    total = sum(p.amount for p in payouts)
    stages.append({
        "stage": "TOTAL_RECEIVED",
        "icon": "📊",
        "label": "Total Received",
        "date": payouts.last().paid_at if payouts else None,
        "status": "ONGOING" if beneficiary.status == "ACTIVE" else "COMPLETED",
        "detail": f"KSh {total:,.0f} across {payouts.count()} payments",
    })

    return {
        "beneficiary": beneficiary,
        "stages": stages,
        "total_received": total,
        "payout_count": payouts.count(),
    }
