import re
from rapidfuzz import fuzz

def normalize_name(name: str) -> str:
    if not name:
        return ""
    clean = re.sub(r'[^\w\s]', '', name.lower())
    tokens = clean.split()
    tokens.sort()
    return " ".join(tokens)


def detect_duplicates(new_name, new_phone, new_id_hash, program_id, candidates=None):
    if candidates is None:
        from apps.beneficiaries.models import Beneficiary
        # Only load candidates in the same program (fuzzy match is program-scoped anyway)
        # This reduces the candidate list from 10,000+ to ~50-500 per program
        candidates = list(Beneficiary.objects.filter(program_id=program_id))

    flags = []
    norm_new = normalize_name(new_name)

    for b in candidates:
        # Faster path: check cheap exact matches first
        if new_phone and b.phone == new_phone:
            flags.append({
                "layer": "EXACT",
                "matched_id": b.id,
                "score": 1.0,
                "reason": f"Phone matches {b.full_name}",
            })
            continue
        if new_id_hash and b.id_reference_hash == new_id_hash:
            flags.append({
                "layer": "EXACT",
                "matched_id": b.id,
                "score": 1.0,
                "reason": f"ID hash matches {b.full_name}",
            })
            continue
        if b.program_id == program_id and b.phone != new_phone:
            score = fuzz.token_sort_ratio(norm_new, normalize_name(b.full_name)) / 100.0
            if score > 0.85:
                flags.append({
                    "layer": "FUZZY",
                    "matched_id": b.id,
                    "score": score,
                    "reason": f"Name similarity ({int(score * 100)}%) with {b.full_name}",
                })
    return flags



def detect_influence_risk(new_name, new_phone, new_id_hash, program_id, registered_by_id=None, device_id=None):
    """Detect undue influence: staff registering own relatives, bulk register in short window."""
    from apps.beneficiaries.models import Beneficiary
    from datetime import timedelta
    from django.utils import timezone
    
    flags = []
    
    # Rule 1: High-density registration from one device
    if device_id:
        thirty_min_ago = timezone.now() - timedelta(minutes=30)
        recent_from_device = Beneficiary.objects.filter(
            device_id=device_id,
            registered_at__gte=thirty_min_ago,
        ).count()
        if recent_from_device > 20:
            flags.append({
                "layer": "INFLUENCE",
                "score": 0.7,
                "reason": f"{recent_from_device} registrations from device {device_id[:8]}... in 30 minutes",
            })
    
    # Rule 2: Same staff member registering same surname repeatedly
    if registered_by_id:
        surname = new_name.split()[-1] if new_name else ""
        if surname:
            same_surname = Beneficiary.objects.filter(
                registered_by_id=registered_by_id,
                full_name__endswith=surname,
            ).exclude(phone=new_phone).count()
            if same_surname > 5:
                flags.append({
                    "layer": "INFLUENCE",
                    "score": 0.8,
                    "reason": f"Staff registered {same_surname} people with surname '{surname}'",
                })
    
    return flags



def detect_image_duplicate(new_photo_hash, program_id):
    """Detect duplicate photos (same image, different name)."""
    if not new_photo_hash:
        return []
    
    from apps.beneficiaries.models import Beneficiary
    matches = Beneficiary.objects.filter(
        photo_hash=new_photo_hash,
        program_id=program_id,
    ).exclude(photo_hash="")
    
    flags = []
    for m in matches:
        flags.append({
            "layer": "IMAGE",
            "score": 0.95,
            "matched_id": m.id,
            "reason": f"Photo matches existing beneficiary {m.full_name}",
        })
    return flags
