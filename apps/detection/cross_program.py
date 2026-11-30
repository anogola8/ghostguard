"""Cross-program duplicate detection.

Finds people registered in multiple programs under different guises.
The classic fraud: NGO staff register relatives in multiple relief programs.
"""
from collections import defaultdict
from apps.beneficiaries.models import Beneficiary


def find_cross_program_matches():
    """Find beneficiaries who appear in more than one program."""
    all_beneficiaries = Beneficiary.objects.select_related("program").all()

    # Group by phone
    by_phone = defaultdict(list)
    for b in all_beneficiaries:
        if b.phone:
            by_phone[b.phone].append(b)

    # Group by id_reference_hash
    by_id = defaultdict(list)
    for b in all_beneficiaries:
        if b.id_reference_hash:
            by_id[b.id_reference_hash].append(b)

    cross_matches = []

    # Find phone matches across programs
    for phone, group in by_phone.items():
        programs = set(b.program_id for b in group)
        if len(programs) > 1:
            cross_matches.append({
                "type": "PHONE",
                "value": phone,
                "beneficiaries": group,
                "program_count": len(programs),
                "programs": [b.program.name for b in group],
                "names": [b.full_name for b in group],
            })

    # Find ID matches across programs
    for id_hash, group in by_id.items():
        programs = set(b.program_id for b in group)
        if len(programs) > 1:
            cross_matches.append({
                "type": "ID",
                "value": id_hash[:16] + "...",
                "beneficiaries": group,
                "program_count": len(programs),
                "programs": [b.program.name for b in group],
                "names": [b.full_name for b in group],
            })

    return cross_matches


def cross_program_risk_score():
    """Return a summary risk score based on cross-program matches."""
    matches = find_cross_program_matches()
    if not matches:
        return {"score": 0, "total_matches": 0, "details": matches}

    score = min(len(matches) * 10, 100)
    return {
        "score": score,
        "total_matches": len(matches),
        "details": matches,
    }
