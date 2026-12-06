import sys, os, json
sys.path.insert(0, r"D:\CTIA\modules")
from ensemble import build_record, CARMA_RETRACTION_VALIDATED, W_CARMA_SUSPICIOUS

# synthetic trial: abstract-level CARMA suspicious (n large, SD tiny) + no registration mention
trial = {
    "pmid": "TEST001", "label": "clean",
    "title": "X vs Y in Z: a randomized trial", "journal": "J Test", "year": 2024,
    "n_authors": 3, "doi": "",
    "abstract": "In 20 patients, the mean score was 55.0 ± 8.0 favoring X (SD=8.0). No registration stated.",
}
ria_meta = {"problematic_score": 72, "decision": "problematic",
            "domains": {"retraction_risk": 1, "methods": 3}, "rationale": "test"}
bare_meta = {"problematic_score": 55}
pool = [72, 40, 30, 90, 10, 55]   # within-journal pool

card = build_record(trial, ria_meta, bare_meta, pool)
cm = card["signals"]["carma"]

print("=== ensemble deployment-norm verification ===")
print("CARMA_RETRACTION_VALIDATED =", CARMA_RETRACTION_VALIDATED, "| W_CARMA_SUSPICIOUS =", W_CARMA_SUSPICIOUS)
print("carma flag =", cm["flag"], "| carma proxy =", cm.get("carma"))
print("carma_bump_applied =", card["carma_bump_applied"], "(expect False: not validated -> no silent +10 on retraction axis)")
print("final_risk =", card["final_risk"], "(= rs 72 + no-reg 5, WITHOUT +10 CARMA bump = 77)")
print("would-be if CARMA silently added =", 72 + W_CARMA_SUSPICIOUS + 5, "(old behavior 87)")
print("within_journal_percentile =", card["within_journal_percentile"], "| tier =", card["tier"])
print("tier_action present:", bool(card.get("tier_action")))
print("guardrails keys:", list(card["guardrails"].keys()))
print("guardrails final_risk_is:", card["guardrails"]["final_risk_is"])
print("guardrails external_auc:", card["guardrails"]["external_auc"],
      "| PPV@1%:", card["guardrails"]["base_rate_ppv"]["pi_0.01"],
      "| reviews/TP@1%:", card["guardrails"]["reviews_per_true_positive"]["pi_0.01"])

ok = (card["carma_bump_applied"] is False
      and card["final_risk"] == 77.0
      and "base_rate_ppv" in card["guardrails"]
      and card["guardrails"]["external_auc"] == 0.651)
print("\nRESULT:", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
