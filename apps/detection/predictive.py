"""Predictive fraud risk scoring for programs and villages."""
from apps.beneficiaries.models import Beneficiary
from django.db.models import Count, Q


def score_program_risk(program):
    """Return a risk score (0-100) for a program."""
    beneficiaries = Beneficiary.objects.filter(program=program)
    total = beneficiaries.count()
    if total < 10:
        return {"score": 0, "signals": ["Too few records to predict"]}

    flagged = beneficiaries.filter(status=Beneficiary.Status.FLAGGED).count()
    flagged_pct = (flagged / total) * 100
    flag_signal = min(flagged_pct * 5, 40)

    shared_phones = (
        Beneficiary.objects.filter(program=program)
        .values("phone")
        .annotate(c=Count("id"))
        .filter(c__gt=1)
        .count()
    )
    shared_pct = (shared_phones / total) * 100 if total else 0
    shared_signal = min(shared_pct * 3, 30)

    top_device = (
        Beneficiary.objects.filter(program=program)
        .values("device_id")
        .annotate(c=Count("id"))
        .order_by("-c")
        .first()
    )
    device_signal = 0
    if top_device and top_device["c"] > 20:
        device_signal = min((top_device["c"] / total) * 100, 30)

    total_score = min(flag_signal + shared_signal + device_signal, 100)

    signals = []
    if flagged_pct > 5:
        signals.append(f"{flagged_pct:.1f}% of records flagged")
    if shared_pct > 2:
        signals.append(f"{shared_pct:.1f}% phone duplication")
    if device_signal > 0:
        signals.append(f"{top_device['c']} registrations from one device")

    return {
        "score": round(total_score),
        "flagged_pct": round(flagged_pct, 1),
        "shared_phone_pct": round(shared_pct, 1),
        "signals": signals,
    }


def score_village_risk(program):
    """Score each village in a program for fraud risk."""
    from collections import defaultdict
    villages = defaultdict(lambda: {"total": 0, "flagged": 0})
    for b in Beneficiary.objects.filter(program=program):
        v = b.village or "Unknown"
        villages[v]["total"] += 1
        if b.status == Beneficiary.Status.FLAGGED:
            villages[v]["flagged"] += 1

    result = []
    for village, data in villages.items():
        if data["total"] < 5:
            continue
        flag_rate = (data["flagged"] / data["total"]) * 100
        result.append({
            "village": village,
            "total": data["total"],
            "flagged": data["flagged"],
            "flag_rate": round(flag_rate, 1),
            "risk": "HIGH" if flag_rate > 10 else ("MEDIUM" if flag_rate > 3 else "LOW"),
        })
    result.sort(key=lambda x: -x["flag_rate"])
    return result
