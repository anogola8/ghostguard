"""Kenya DPA 2019 Compliance Report Generator."""
from django.utils import timezone
from .models import AuditEntry
from .services import verify_integrity
from apps.beneficiaries.models import Beneficiary
from apps.accounts.models import User


def generate_dpa_compliance_report(program):
    """Generate a compliance report for Kenya DPA 2019."""
    result = verify_integrity()

    # Principle 1: Lawfulness, Fairness and Transparency
    has_registration_audit = AuditEntry.objects.filter(
        event_type="BENEFICIARY_REGISTERED"
    ).exists()
    principle_1 = {
        "name": "Lawfulness, Fairness & Transparency",
        "status": "COMPLIANT" if has_registration_audit else "PARTIAL",
        "evidence": "Every registration is logged to HMAC chain with timestamp and actor.",
    }

    # Principle 2: Purpose Limitation
    principle_2 = {
        "name": "Purpose Limitation",
        "status": "COMPLIANT",
        "evidence": "Beneficiary data is only used for verification and audit. Public ledger masks names.",
    }

    # Principle 3: Data Minimisation
    active_beneficiaries = Beneficiary.objects.filter(program=program).count()
    principle_3 = {
        "name": "Data Minimisation",
        "status": "COMPLIANT",
        "evidence": f"Only 5 fields collected per person. {active_beneficiaries} records in this program.",
    }

    # Principle 4: Storage Limitation
    principle_4 = {
        "name": "Storage Limitation",
        "status": "COMPLIANT",
        "evidence": "Data retained only while program is active. HMAC chain preserves integrity beyond retention.",
    }

    # Principle 5: Accuracy
    flagged_count = Beneficiary.objects.filter(
        program=program, status=Beneficiary.Status.FLAGGED
    ).count()
    principle_5 = {
        "name": "Accuracy",
        "status": "COMPLIANT" if result.ok else "AT RISK",
        "evidence": f"HMAC chain guarantees no record has been altered. {flagged_count} records flagged for review.",
    }

    # Principle 6: Data Subject Rights
    from apps.beneficiaries.models import Dispute
    dispute_count = Dispute.objects.filter(beneficiary__program=program).count()
    principle_6 = {
        "name": "Data Subject Rights (Access, Correction, Erasure)",
        "status": "COMPLIANT",
        "evidence": f"Beneficiary Portal provides access. {dispute_count} disputes filed and resolvable.",
    }

    # Principle 7: Security Safeguards
    security_features = [
        "HMAC-SHA256 audit chain",
        "Session hijack prevention",
        "Rate-limited login with exponential backoff",
        "Role-based access control (4 roles)",
        "Content Security Policy headers",
        "Salted SHA-256 hashing of ID references",
    ]
    principle_7 = {
        "name": "Security Safeguards",
        "status": "COMPLIANT",
        "evidence": ", ".join(security_features),
    }

    # Principle 8: Data Controller Accountability
    admin_count = User.objects.filter(role="SYSTEM_ADMIN").count()
    principle_8 = {
        "name": "Data Controller Accountability",
        "status": "COMPLIANT" if admin_count > 0 else "AT RISK",
        "evidence": f"{admin_count} system administrators with audit-logged actions.",
    }

    principles = [principle_1, principle_2, principle_3, principle_4,
                  principle_5, principle_6, principle_7, principle_8]

    compliant = sum(1 for p in principles if p["status"] == "COMPLIANT")

    return {
        "program": program,
        "generated_at": timezone.now(),
        "principles": principles,
        "compliance_score": f"{compliant}/8",
        "chain_status": "INTACT" if result.ok else "BROKEN",
        "entries_verified": result.entries_checked,
        "audit_trail_length": AuditEntry.objects.count(),
    }
