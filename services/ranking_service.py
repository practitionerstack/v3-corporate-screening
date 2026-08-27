from typing import List, Dict, Any
from config.settings import TIER_STRONG, TIER_GOOD, TIER_REVIEW

class RankingService:
    @classmethod
    def rank_candidates(cls, candidates: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        # Sort candidates: non-knockout failures first, then by overall score descending, then by mandatory score descending
        def sort_key(c):
            is_ko_failed = c.get("knockout_failed", False)
            score = c.get("overall_score", 0.0)
            mand_score = c.get("evaluation_data", {}).get("mandatory_score", 0.0)
            return (0 if not is_ko_failed else 1, -score, -mand_score)

        sorted_cands = sorted(candidates, key=sort_key)

        ranked = []
        for rank, cand in enumerate(sorted_cands, start=1):
            cand_copy = dict(cand)
            cand_copy["rank_order"] = rank

            score = cand_copy.get("overall_score", 0.0)
            is_ko = cand_copy.get("knockout_failed", False)

            if is_ko:
                cand_copy["tier"] = "KNOCKOUT FAILED"
                cand_copy["tier_color"] = "red"
                cand_copy["recommendation"] = "DO NOT SHORTLIST - Failed mandatory knockout requirements."
            elif score >= TIER_STRONG:
                cand_copy["tier"] = "STRONG MATCH"
                cand_copy["tier_color"] = "green"
                cand_copy["recommendation"] = "RECOMMENDED FOR SHORTLIST - Meets or exceeds core requirements with strong evidence."
            elif score >= TIER_GOOD:
                cand_copy["tier"] = "GOOD MATCH"
                cand_copy["tier_color"] = "blue"
                cand_copy["recommendation"] = "SUITABLE FOR INTERVIEW - Demonstrates solid coverage of required criteria."
            elif score >= TIER_REVIEW:
                cand_copy["tier"] = "REVIEW"
                cand_copy["tier_color"] = "orange"
                cand_copy["recommendation"] = "MANUAL REVIEW REVISION - Partial requirement coverage or ambiguous experience."
            else:
                cand_copy["tier"] = "WEAK MATCH"
                cand_copy["tier_color"] = "gray"
                cand_copy["recommendation"] = "LOW SUITABILITY - High degree of missing mandatory requirement evidence."

            # Generate Strengths & Gaps
            eval_data = cand_copy.get("evaluation_data", {})
            audit_items = eval_data.get("audit_items", [])

            strengths = [item["requirement"] for item in audit_items if item.get("points_earned", 0) > 0 and item.get("status") in ["MET", "DIRECT"]]
            gaps = [item["requirement"] for item in audit_items if item.get("category") == "REQUIRED" and item.get("points_earned", 0) == 0]

            cand_copy["strengths"] = strengths
            cand_copy["gaps"] = gaps

            ranked.append(cand_copy)

        return ranked
