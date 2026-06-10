from typing import Dict, Any, List, Optional
from app.backend.utils.csv_loader import load_csv

# ─────────────────────────────────────────────────────────────
#  Coverage Matrix  (policy_coverage_matrix.csv)
#  Columns: Policy_ID, Diagnosis, Covered
# ─────────────────────────────────────────────────────────────
def check_diagnosis_coverage(policy_id: str, diagnosis: str) -> Dict[str, Any]:
    """
    Checks whether a given diagnosis is covered under a specific policy
    using the real policy_coverage_matrix.csv dataset.
    Returns {is_covered: bool, policy_id, diagnosis, note}
    """
    rows = load_csv("policy_coverage_matrix.csv")
    diagnosis_clean = diagnosis.strip().lower()

    for row in rows:
        pid = row.get("Policy_ID", "").strip()
        diag = row.get("Diagnosis", "").strip().lower()
        covered = row.get("Covered", "").strip()

        if pid == policy_id and diag == diagnosis_clean:
            is_covered = covered.lower() == "yes"
            return {
                "is_covered": is_covered,
                "policy_id": policy_id,
                "diagnosis": diagnosis,
                "note": (
                    f"'{diagnosis}' is covered under policy {policy_id}."
                    if is_covered
                    else f"'{diagnosis}' is NOT covered under policy {policy_id} (explicitly excluded)."
                )
            }

    # Diagnosis not found in matrix — treat as potentially covered (manual check needed)
    return {
        "is_covered": None,
        "policy_id": policy_id,
        "diagnosis": diagnosis,
        "note": f"'{diagnosis}' was not found in the coverage matrix for policy {policy_id}. Manual verification required."
    }


# ─────────────────────────────────────────────────────────────
#  Policy Name Lookup  (policy_documents_repository.csv)
#  Columns: Policy_ID, Policy_Name, Covered_Diseases
# ─────────────────────────────────────────────────────────────
def get_policy_name(policy_id: str) -> str:
    """Returns the human-readable plan name for a given Policy_ID."""
    rows = load_csv("policy_documents_repository.csv")
    for row in rows:
        if row.get("Policy_ID", "").strip() == policy_id:
            return row.get("Policy_Name", policy_id)
    return policy_id


# ─────────────────────────────────────────────────────────────
#  Hospital Network Check  (hospitals.csv)
#  Columns: Hospital_ID, Hospital_Name, City, Network_Hospital
# ─────────────────────────────────────────────────────────────
def check_hospital_network(hospital_id: str) -> Dict[str, Any]:
    """
    Returns hospital details and whether it is a network hospital.
    Cashless claims MUST come from a Network_Hospital=Yes hospital.
    """
    rows = load_csv("hospitals.csv")
    for row in rows:
        if row.get("Hospital_ID", "").strip() == hospital_id:
            is_network = row.get("Network_Hospital", "No").strip().lower() == "yes"
            return {
                "hospital_id": hospital_id,
                "hospital_name": row.get("Hospital_Name", hospital_id),
                "city": row.get("City", "Unknown"),
                "is_network_hospital": is_network
            }
    return {
        "hospital_id": hospital_id,
        "hospital_name": "Unknown Hospital",
        "city": "Unknown",
        "is_network_hospital": False
    }


# ─────────────────────────────────────────────────────────────
#  Legacy policy_rules.csv loader (kept for coverage limit/copay)
# ─────────────────────────────────────────────────────────────
def get_rules_for_plan(plan_id: str) -> Dict[str, Any]:
    """Retrieves rules for the specified plan from policy_rules.csv, falling back to defaults."""
    all_rules = load_csv("policy_rules.csv")
    plan_rules = {}
    default_rules = {}

    for row in all_rules:
        p_id = row.get("plan_id", "")
        rule_name = row.get("rule_name", "")
        val = row.get("value", "")

        if p_id == plan_id:
            plan_rules[rule_name] = val
        elif p_id == "default":
            default_rules[rule_name] = val

    combined = {}
    for rule_name in set(list(plan_rules.keys()) + list(default_rules.keys())):
        combined[rule_name] = plan_rules.get(rule_name, default_rules.get(rule_name))

    return combined


def validate_claim_against_policy(
    claim_amount: float,
    plan_id: str,
    diagnosis: str = "",
    hospital_id: str = "",
    claim_type: str = "cashless"
) -> Dict[str, Any]:
    """
    Full policy validation:
    1. Coverage amount check (policy_rules.csv)
    2. Diagnosis coverage check (policy_coverage_matrix.csv)
    3. Hospital network check (hospitals.csv)
    """
    rules = get_rules_for_plan(plan_id)
    findings = []
    is_valid = True

    # ── 1. Coverage limit check ──────────────────────────────
    cov_limit_str = rules.get("coverage_limit", "0")
    try:
        cov_limit = float(cov_limit_str)
        if claim_amount > cov_limit:
            is_valid = False
            findings.append({
                "status": "warning",
                "message": f"Claim amount (₹{claim_amount:,.0f}) exceeds the policy coverage limit (₹{cov_limit:,.0f})."
            })
        else:
            findings.append({
                "status": "success",
                "message": f"Claim amount (₹{claim_amount:,.0f}) is within the policy coverage limit (₹{cov_limit:,.0f})."
            })
    except ValueError:
        findings.append({"status": "info", "message": f"Coverage limit check skipped. Coverage: {cov_limit_str}."})

    # ── 2. Copay check ───────────────────────────────────────
    copay_str = rules.get("copay_percentage", "0")
    try:
        copay = float(copay_str)
        if copay > 0:
            estimated_copay = (copay / 100) * claim_amount
            findings.append({
                "status": "info",
                "message": f"Co-payment of {copay}% applies. Estimated patient liability: ₹{estimated_copay:,.0f}."
            })
        else:
            findings.append({"status": "success", "message": "No co-payment required for this plan."})
    except ValueError:
        pass

    # ── 3. Waiting period ────────────────────────────────────
    waiting_period = rules.get("waiting_period_months", "36")
    findings.append({
        "status": "info",
        "message": f"Pre-existing disease waiting period: {waiting_period} months."
    })

    # ── 4. Room rent limit ───────────────────────────────────
    room_rent = rules.get("room_rent_limit", "No Limit")
    findings.append({
        "status": "info",
        "message": f"Room rent limit for this plan: {room_rent}."
    })

    # ── 5. Diagnosis coverage matrix check ───────────────────
    if diagnosis:
        coverage_result = check_diagnosis_coverage(plan_id, diagnosis)
        if coverage_result["is_covered"] is True:
            findings.append({"status": "success", "message": coverage_result["note"]})
        elif coverage_result["is_covered"] is False:
            is_valid = False
            findings.append({"status": "warning", "message": coverage_result["note"]})
        else:
            findings.append({"status": "info", "message": coverage_result["note"]})

    # ── 6. Hospital network check ─────────────────────────────
    if hospital_id:
        hosp_result = check_hospital_network(hospital_id)
        if claim_type.lower() == "cashless" and not hosp_result["is_network_hospital"]:
            is_valid = False
            findings.append({
                "status": "warning",
                "message": f"Hospital '{hosp_result['hospital_name']}' ({hosp_result['city']}) is NOT a network hospital. Cashless claims are only valid at network hospitals."
            })
        elif hosp_result["is_network_hospital"]:
            findings.append({
                "status": "success",
                "message": f"Hospital '{hosp_result['hospital_name']}' ({hosp_result['city']}) is a verified HDFC ERGO network hospital."
            })
        else:
            findings.append({
                "status": "info",
                "message": f"Hospital '{hosp_result['hospital_name']}' ({hosp_result['city']}) is a non-network hospital. Reimbursement applicable."
            })

    return {
        "is_valid": is_valid,
        "findings": findings,
        "policy_rules": rules,
        "plan_name": get_policy_name(plan_id)
    }
