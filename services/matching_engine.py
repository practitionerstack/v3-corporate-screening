import re
from typing import List, Dict, Any, Tuple
from config.settings import DEFAULT_WEIGHT_REQUIRED, DEFAULT_WEIGHT_PREFERRED, DEFAULT_WEIGHT_KNOCKOUT, MANDATORY_SCORE_WEIGHT, PREFERRED_SCORE_WEIGHT
from services.experience_engine import ExperienceEngine

class MatchingEngine:
    @classmethod
    def evaluate_candidate(cls, candidate_parsed: Dict[str, Any], jd_requirements: List[Dict[str, Any]]) -> Dict[str, Any]:
        cv_text = candidate_parsed.get("scoring_payload_text", candidate_parsed.get("raw_text", ""))
        cv_text_lower = cv_text.lower()

        date_entries = ExperienceEngine.extract_date_ranges_with_context(cv_text)
        total_exp_years, _, _ = ExperienceEngine.calculate_experience_years(date_entries)

        # General clinical experience calculation
        rel_exp_years, rel_excerpts, rel_conf = ExperienceEngine.calculate_experience_years(
            date_entries, domain_keywords=["medical", "clinical", "doctor", "hospital", "clinic", "gp", "general practitioner", "primary care", "officer"]
        )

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
            category = req.get("category", req.get("suggested_category", "REQUIRED")).upper()
            req_type = req.get("type", "skill").lower()

            weight = float(req.get("weight", DEFAULT_WEIGHT_KNOCKOUT if category == "KNOCKOUT" else (DEFAULT_WEIGHT_REQUIRED if category == "REQUIRED" else DEFAULT_WEIGHT_PREFERRED)))

            ev_level, ev_type, ev_text, points_multiplier, conf = cls._evaluate_type_specific_evidence(
                req_name, norm_name, req_type, cv_text, cv_text_lower, total_exp_years, rel_exp_years, rel_excerpts
            )

            earned_points = weight * points_multiplier
            total_confidences.append(conf)

            if category in ["REQUIRED", "KNOCKOUT"]:
                mandatory_max += weight
                mandatory_earned += earned_points
                if category == "KNOCKOUT" and points_multiplier < 0.70:
                    knockout_failed = True
                    knockout_reasons.append(f"Failed knockout requirement: '{req_name}' (Status: {ev_type})")
            else: # PREFERRED
                preferred_max += weight
                preferred_earned += earned_points

            audit_items.append({
                "req_id": req_id,
                "requirement": req_name,
                "category": category,
                "type": req_type,
                "weight": weight,
                "jd_source_excerpt": req.get("source_excerpt", ""),
                "cv_evidence": ev_text if ev_text else "No supporting evidence extracted from CV.",
                "evidence_type": ev_type,
                "evidence_level": ev_level,
                "status": "MET" if points_multiplier >= 0.70 else ("PARTIAL" if points_multiplier > 0 else "NOT_DEMONSTRATED"),
                "points_earned": round(earned_points, 2),
                "confidence": conf
            })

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
            "total_exp_years": total_exp_years,
            "relevant_exp_years": rel_exp_years,
            "audit_items": audit_items
        }

    @classmethod
    def _evaluate_type_specific_evidence(
        cls, req_name: str, norm_name: str, req_type: str, cv_text: str, cv_text_lower: str, total_exp: float, rel_exp: float, rel_excerpts: List[str]
    ) -> Tuple[str, str, str, float, float]:
        req_lower = req_name.lower()

        # Check explicit negative evidence
        if any(neg in cv_text_lower for neg in ["no mbbs", "no mdcn", "unregistered", "missing degree", "no medical license", "non-medical background"]):
            if any(k in req_lower for k in ["mbbs", "mdcn", "medical degree", "license"]):
                snippet = cls._find_surrounding_text(cv_text, "no ")
                return "NEGATIVE", "Explicit Negative Evidence", f"CV disclaims requirement or indicates lack of qualification: {snippet}", 0.0, 0.95

        # Type-specific evaluation
        if req_type == "certification" or "license" in req_lower or "mdcn" in req_lower:
            if "mdcn" in req_lower or "license" in req_lower:
                if any(k in cv_text_lower for k in ["mdcn", "medical and dental council", "practicing license", "full registration"]):
                    snippet = cls._find_surrounding_text(cv_text, "mdcn") or cls._find_surrounding_text(cv_text, "license")
                    return "DIRECT", "Verified Licence Evidence", snippet, 1.0, 0.95
                else:
                    return "NOT_DEMONSTRATED", "No Licence Evidence", "No valid medical council registration or practicing license evidence found.", 0.0, 0.90

            if "nysc" in req_lower:
                if "nysc" in cv_text_lower or "discharge" in cv_text_lower or "exemption" in cv_text_lower:
                    snippet = cls._find_surrounding_text(cv_text, "nysc")
                    return "DIRECT", "Verified NYSC Evidence", snippet, 1.0, 0.95
                else:
                    return "NOT_DEMONSTRATED", "No NYSC Evidence", "No NYSC discharge or exemption certificate evidence found.", 0.0, 0.90

            if "bls" in req_lower or "acls" in req_lower or "pals" in req_lower:
                cert_key = "bls" if "bls" in req_lower else ("acls" if "acls" in req_lower else "pals")
                if cert_key in cv_text_lower or "life support" in cv_text_lower:
                    snippet = cls._find_surrounding_text(cv_text, cert_key)
                    return "DIRECT", "Direct Certification Match", snippet, 1.0, 0.95
                else:
                    return "NOT_DEMONSTRATED", "No Certification Found", f"No {cert_key.upper()} certification mentioned in CV.", 0.0, 0.90

        elif req_type == "education" or "degree" in req_lower or "mbbs" in req_lower:
            if "mbbs" in req_lower or "degree" in req_lower or "medical" in req_lower:
                if any(k in cv_text_lower for k in ["mbbs", "mb.chb", "m.b.b.s", "bachelor of medicine"]):
                    snippet = cls._find_surrounding_text(cv_text, "mbbs") or cls._find_surrounding_text(cv_text, "bachelor")
                    return "DIRECT", "Verified Degree Evidence", snippet, 1.0, 0.95
                else:
                    return "NOT_DEMONSTRATED", "No Degree Evidence", "No MBBS or equivalent medical degree found in CV.", 0.0, 0.95

        elif req_type == "experience" or "year" in req_lower or "experience" in req_lower:
            req_years = cls._extract_required_years(req_name)
            # Call requirement-specific experience evaluation
            eval_res = ExperienceEngine.evaluate_requirement_specific_experience(req_name, cv_text)
            req_spec_years = eval_res["relevant_years"]
            audit_exp = eval_res["audit_explanation"]
            conf = eval_res["confidence"]

            if req_years > 0:
                if req_spec_years >= req_years:
                    return "DIRECT", "Direct Requirement Experience", f"Calculated {req_spec_years} years requirement-specific experience ({audit_exp}) meeting {req_years}+ years requirement.", 1.0, conf
                elif total_exp >= req_years and req_spec_years < req_years:
                    return "WEAK", "General Unrelated Experience", f"Total career duration is {total_exp} years, but requirement-specific relevant experience is only {req_spec_years} years vs required {req_years}+ years ({audit_exp}).", 0.40, conf
                elif req_spec_years > 0:
                    return "WEAK", "Partial Relevant Experience", f"Calculated {req_spec_years} years requirement-specific experience vs required {req_years}+ years ({audit_exp}).", 0.40, conf
                else:
                    return "NOT_DEMONSTRATED", "No Relevant Experience", f"No requirement-specific experience found ({audit_exp}).", 0.0, conf

        elif req_type == "location" or "lagos" in req_lower:
            if "lagos" in cv_text_lower or "ikeja" in cv_text_lower or "yaba" in cv_text_lower or "surulere" in cv_text_lower or "lekki" in cv_text_lower or "victoria island" in cv_text_lower:
                snippet = cls._find_surrounding_text(cv_text, "lagos")
                return "DIRECT", "Explicit Location Match", snippet, 1.0, 0.95
            else:
                return "NOT_DEMONSTRATED", "No Location Evidence", "CV does not specify residency or location in Lagos.", 0.0, 0.85

        # Fallback keyword matching
        if req_lower in cv_text_lower:
            snippet = cls._find_surrounding_text(cv_text, req_lower)
            return "DIRECT", "Direct Keyword Match", snippet, 1.0, 0.95

        if norm_name and norm_name in cv_text_lower:
            snippet = cls._find_surrounding_text(cv_text, norm_name)
            return "STRONG", "Validated Synonym Match", snippet, 0.85, 0.90

        words = [w for w in re.findall(r'\b\w{4,}\b', req_lower) if w not in ["with", "have", "must", "from", "that", "this", "year", "years", "degree", "required", "preferred"]]
        if words:
            matched = [w for w in words if w in cv_text_lower]
            if len(matched) == len(words) and len(words) > 1:
                snippet = cls._find_surrounding_text(cv_text, matched[0])
                return "STRONG", "Strong Contextual Match", snippet, 0.85, 0.85
            elif len(matched) >= max(1, len(words) // 2):
                snippet = cls._find_surrounding_text(cv_text, matched[0])
                return "PRESENT", "Present Mention", snippet, 0.70, 0.75

        return "NOT_DEMONSTRATED", "Not Demonstrated", "No supporting evidence extracted from CV text.", 0.0, 0.90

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
