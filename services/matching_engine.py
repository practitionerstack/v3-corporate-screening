import re
from typing import List, Dict, Any
from config.settings import DEFAULT_WEIGHT_REQUIRED, DEFAULT_WEIGHT_PREFERRED, MANDATORY_SCORE_WEIGHT, PREFERRED_SCORE_WEIGHT, EVIDENCE_MULTIPLIERS
from services.experience_engine import ExperienceEngine

class MatchingEngine:
    @classmethod
    def evaluate_candidate(cls, candidate_parsed: Dict[str, Any], jd_requirements: List[Dict[str, Any]]) -> Dict[str, Any]:
        cv_text = candidate_parsed.get("raw_text", "")
        cv_text_lower = cv_text.lower()

        # Calculate experience
        date_ranges = ExperienceEngine.extract_date_ranges(cv_text)
        exp_years, exp_excerpts, exp_confidence = ExperienceEngine.calculate_total_experience_years(date_ranges)

        audit_items = []
        mandatory_max = 0.0
        mandatory_earned = 0.0
        preferred_max = 0.0
        preferred_earned = 0.0
        knockout_failed = False
        knockout_reasons = []

        total_confidences = []

        for req in jd_requirements:
            req_id = req.get("id", "")
            req_name = req.get("name", "")
            norm_name = req.get("normalized_name", req_name.lower())
            category = req.get("category", "REQUIRED").upper()
            weight = float(req.get("weight", DEFAULT_WEIGHT_REQUIRED if category != "PREFERRED" else DEFAULT_WEIGHT_PREFERRED))

            ev_level, ev_type, ev_text, points_multiplier, conf = cls._find_evidence(
                req_name, norm_name, req.get("type", "skill"), cv_text, cv_text_lower, exp_years, exp_excerpts
            )

            earned_points = weight * points_multiplier
            total_confidences.append(conf)

            # Accumulate scores
            if category in ["REQUIRED", "KNOCKOUT"]:
                mandatory_max += weight
                mandatory_earned += earned_points
                if category == "KNOCKOUT" and points_multiplier < 0.70:
                    knockout_failed = True
                    knockout_reasons.append(f"Failed knockout requirement: {req_name}")
            else: # PREFERRED
                preferred_max += weight
                preferred_earned += earned_points

            audit_items.append({
                "req_id": req_id,
                "requirement": req_name,
                "category": category,
                "weight": weight,
                "jd_source_excerpt": req.get("source_excerpt", ""),
                "cv_evidence": ev_text if ev_text else "No supporting evidence extracted from CV.",
                "evidence_type": ev_type,
                "evidence_level": ev_level,
                "status": "MET" if points_multiplier >= 0.70 else ("PARTIAL" if points_multiplier > 0 else "NOT_DEMONSTRATED"),
                "points_earned": round(earned_points, 2),
                "confidence": conf
            })

        # Calculate percentage matches
        mandatory_pct = (mandatory_earned / mandatory_max * 100.0) if mandatory_max > 0 else 100.0
        preferred_pct = (preferred_earned / preferred_max * 100.0) if preferred_max > 0 else 100.0

        if mandatory_max > 0 and preferred_max > 0:
            overall_score = round((mandatory_pct * MANDATORY_SCORE_WEIGHT) + (preferred_pct * PREFERRED_SCORE_WEIGHT), 1)
        elif mandatory_max > 0:
            overall_score = round(mandatory_pct, 1)
        else:
            overall_score = round(preferred_pct, 1)

        avg_confidence = round(sum(total_confidences) / len(total_confidences), 2) if total_confidences else 1.0

        return {
            "overall_score": overall_score,
            "mandatory_score": round(mandatory_pct, 1),
            "preferred_score": round(preferred_pct, 1),
            "knockout_failed": knockout_failed,
            "knockout_reasons": knockout_reasons,
            "confidence": avg_confidence,
            "exp_years": exp_years,
            "audit_items": audit_items
        }

    @classmethod
    def _find_evidence(cls, req_name: str, norm_name: str, req_type: str, cv_text: str, cv_text_lower: str, exp_years: float, exp_excerpts: List[str]):
        req_lower = req_name.lower()

        # 1. Experience-based requirement evaluation
        if req_type == "experience" or "year" in req_lower or "experience" in req_lower:
            req_years = cls._extract_required_years(req_name)
            if req_years > 0:
                if exp_years >= req_years:
                    excerpt_str = "; ".join(exp_excerpts) if exp_excerpts else f"{exp_years} years dated experience found"
                    return "DIRECT", "Direct Dated Evidence", f"Calculated {exp_years} years experience ({excerpt_str}) meeting requirement of {req_years}+ years.", 1.0, 0.95
                elif exp_years > 0:
                    return "WEAK", "Partial Dated Evidence", f"Calculated {exp_years} years experience vs required {req_years}+ years.", 0.40, 0.70

        # 2. Exact match in CV text
        if req_lower in cv_text_lower:
            snippet = cls._find_surrounding_text(cv_text, req_lower)
            return "DIRECT", "Direct Evidence", snippet, 1.0, 0.95

        # 3. Normalized / Synonym match
        if norm_name and norm_name in cv_text_lower:
            snippet = cls._find_surrounding_text(cv_text, norm_name)
            return "STRONG", "Validated Synonym Match", snippet, 0.85, 0.90

        # 4. Multi-word keyword subset match
        words = [w for w in re.findall(r'\b\w{4,}\b', req_lower) if w not in ["with", "have", "must", "from", "that", "this", "year", "years", "degree", "required", "preferred"]]
        if words:
            matched_words = [w for w in words if w in cv_text_lower]
            if len(matched_words) == len(words) and len(words) > 1:
                snippet = cls._find_surrounding_text(cv_text, matched_words[0])
                return "STRONG", "Strong Contextual Match", snippet, 0.85, 0.85
            elif len(matched_words) >= max(1, len(words) // 2):
                snippet = cls._find_surrounding_text(cv_text, matched_words[0])
                return "PRESENT", "Present Mention", snippet, 0.70, 0.75

        return "NOT_DEMONSTRATED", "No Evidence Found", "No supporting evidence found in CV text.", 0.0, 0.90

    @staticmethod
    def _extract_required_years(text: str) -> float:
        match = re.search(r'(\d+)\+?\s*year', text, re.IGNORECASE)
        if match:
            return float(match.group(1))
        return 0.0

    @staticmethod
    def _find_surrounding_text(full_text: str, keyword: str, window: int = 140) -> str:
        idx = full_text.lower().find(keyword.lower())
        if idx == -1:
            return ""
        start = max(0, idx - 40)
        end = min(len(full_text), idx + len(keyword) + window)
        snippet = full_text[start:end].replace('\n', ' ').strip()
        return f"...{snippet}..." if start > 0 else snippet
