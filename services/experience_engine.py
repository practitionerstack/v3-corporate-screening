import re
from datetime import datetime
from typing import List, Tuple, Dict, Any

MONTH_MAP = {
    'jan': 1, 'january': 1, 'feb': 2, 'february': 2, 'mar': 3, 'march': 3,
    'apr': 4, 'april': 4, 'may': 5, 'jun': 6, 'june': 6, 'jul': 7, 'july': 7,
    'aug': 8, 'august': 8, 'sep': 9, 'september': 9, 'oct': 10, 'october': 10,
    'nov': 11, 'november': 11, 'dec': 12, 'december': 12
}

DOMAIN_EQUIVALENCES = {
    "general_practice": ["general practice", "general practitioner", "general medical practitioner", "primary care", "outpatient clinic", "family medicine", "general medicine", "gp clinic", "gp"],
    "emergency_medicine": ["emergency medicine", "emergency care", "casualty", "trauma care", "er doctor"],
    "paediatrics": ["paediatrics", "pediatrics", "child health", "infant care", "children hospital"],
    "chronic_disease": ["chronic disease", "hypertension", "diabetes", "long-term care"],
    "software": ["software developer", "software engineer", "programmer", "software development"],
    "administration": ["hospital administrator", "hr manager", "legal practitioner", "compliance consultant"]
}

class ExperienceEngine:
    @classmethod
    def extract_date_ranges_with_context(cls, text: str) -> List[Dict[str, Any]]:
        results = []
        now = datetime.now()

        p1 = re.compile(
            r'\b(Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+(\d{4})\s*[\–\—\-to\s]+\s*(Present|Current|Now|(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+(\d{4}))\b',
            re.IGNORECASE
        )

        p2 = re.compile(
            r'\b(20\d{2}|19\d{2})\s*[\–\—\-to\s]+\s*(Present|Current|Now|20\d{2}|19\d{2})\b',
            re.IGNORECASE
        )

        # Look at individual lines to associate date with its local line context
        lines = [l.strip() for l in text.splitlines() if l.strip()]
        for line_str in lines:
            for match in p1.finditer(line_str):
                m1, y1, end_str, y2 = match.groups()
                start_month = MONTH_MAP.get(m1.lower(), 1)
                start_year = int(y1)
                start_dt = datetime(start_year, start_month, 1)

                if end_str.lower() in ['present', 'current', 'now']:
                    end_dt = now
                else:
                    end_m_str = end_str.split()[0].lower()
                    end_month = MONTH_MAP.get(end_m_str, 12)
                    end_year = int(y2)
                    end_dt = datetime(end_year, end_month, 28)

                if start_dt <= end_dt:
                    results.append({
                        "start_dt": start_dt,
                        "end_dt": end_dt,
                        "raw_excerpt": match.group(0),
                        "context_text": line_str,
                        "confidence": 1.0
                    })

            for match in p2.finditer(line_str):
                y1_str, end_str = match.groups()
                start_year = int(y1_str)
                start_dt = datetime(start_year, 1, 1)

                if end_str.lower() in ['present', 'current', 'now']:
                    end_dt = now
                else:
                    end_year = int(end_str)
                    end_dt = datetime(end_year, 12, 31)

                already_covered = any(abs((r["start_dt"] - start_dt).days) < 365 and abs((r["end_dt"] - end_dt).days) < 365 for r in results)
                if not already_covered and start_dt <= end_dt:
                    results.append({
                        "start_dt": start_dt,
                        "end_dt": end_dt,
                        "raw_excerpt": match.group(0),
                        "context_text": line_str,
                        "confidence": 0.75
                    })

        # Fallback if no per-line date matches found
        if not results:
            for match in p1.finditer(text):
                m1, y1, end_str, y2 = match.groups()
                start_month = MONTH_MAP.get(m1.lower(), 1)
                start_year = int(y1)
                start_dt = datetime(start_year, start_month, 1)
                end_dt = now if end_str.lower() in ['present', 'current', 'now'] else datetime(int(y2), MONTH_MAP.get(end_str.split()[0].lower(), 12), 28)
                m_start = match.start()
                c_start = max(0, m_start - 100)
                c_end = min(len(text), match.end() + 250)
                results.append({
                    "start_dt": start_dt,
                    "end_dt": end_dt,
                    "raw_excerpt": match.group(0),
                    "context_text": text[c_start:c_end].replace('\n', ' ').strip(),
                    "confidence": 1.0
                })

        return results

    @classmethod
    def evaluate_record_relevance(cls, req_name: str, context_text: str) -> Tuple[str, str]:
        req_lower = req_name.lower()
        ctx_lower = context_text.lower()

        has_medical = any(med_term in ctx_lower for med_term in ["mbbs", "medical officer", "doctor", "clinic", "hospital", "general practitioner", "gp", "medical", "outpatient", "patient", "clinical"])
        has_unrelated = any(unrel in ctx_lower for unrel in DOMAIN_EQUIVALENCES["software"] + DOMAIN_EQUIVALENCES["administration"])

        if has_unrelated and not has_medical:
            return "NOT_RELEVANT", f"Role '{context_text[:50]}' is in non-medical domain."

        # General Practice / Primary Care matching
        if any(k in req_lower for k in ["general practice", "general medical practice", "gp", "primary care", "outpatient", "post-nysc"]):
            if any(term in ctx_lower for term in ["general practitioner", "general medical practitioner", "gp clinic", "general practice"]):
                return "DIRECT", f"Direct title match in '{context_text[:50]}'"
            if any(term in ctx_lower for term in ["primary care", "family medicine", "outpatient", "clinical practice"]):
                return "HIGHLY_RELEVANT", f"Highly relevant primary care role in '{context_text[:50]}'"
            if "medical officer" in ctx_lower or re.search(r'\bgp\b', ctx_lower):
                if any(resp in ctx_lower for resp in ["primary care", "outpatient", "diagnosis", "consultation", "general practice", "clinical", "disease", "hospital"]):
                    return "HIGHLY_RELEVANT", f"Medical Officer role with explicit primary care responsibilities in '{context_text[:50]}'"
                return "PARTIALLY_RELEVANT", f"Medical Officer role in '{context_text[:50]}'"

        # Emergency Medicine
        if "emergency" in req_lower or "trauma" in req_lower or "casualty" in req_lower:
            if any(term in ctx_lower for term in ["emergency", "casualty", "trauma", "er care"]):
                return "DIRECT", f"Direct emergency medicine match in '{context_text[:50]}'"

        # Paediatrics
        if "paediatric" in req_lower or "pediatric" in req_lower or "child" in req_lower:
            if any(term in ctx_lower for term in ["paediatric", "pediatric", "child health", "infant"]):
                return "DIRECT", f"Direct paediatric care match in '{context_text[:50]}'"

        req_words = [w for w in re.findall(r'\b\w{4,}\b', req_lower) if w not in ["years", "year", "experience", "minimum", "required", "postnysc"]]
        if req_words:
            matches = [w for w in req_words if w in ctx_lower]
            if len(matches) == len(req_words):
                return "HIGHLY_RELEVANT", f"Context matches requirement keywords in '{context_text[:50]}'"
            elif len(matches) > 0:
                return "PARTIALLY_RELEVANT", f"Context partially matches requirement keywords in '{context_text[:50]}'"

        return "LOW_RELEVANCE", f"Low contextual relevance in '{context_text[:50]}'"

    @classmethod
    def evaluate_requirement_specific_experience(cls, req_name: str, cv_text: str) -> Dict[str, Any]:
        date_entries = cls.extract_date_ranges_with_context(cv_text)
        if not date_entries:
            return {
                "relevant_years": 0.0,
                "record_audits": [],
                "confidence": 0.0,
                "audit_explanation": "No dated employment records extracted from CV."
            }

        relevant_intervals = []
        record_audits = []
        confidences = []

        for entry in date_entries:
            ctx = entry["context_text"]
            rel_class, explanation = cls.evaluate_record_relevance(req_name, ctx)

            is_included = rel_class in ["DIRECT", "HIGHLY_RELEVANT", "PARTIALLY_RELEVANT"]

            dur_days = (entry["end_dt"] - entry["start_dt"]).days
            dur_years = round(dur_days / 365.25, 1)

            audit_item = {
                "raw_excerpt": entry["raw_excerpt"],
                "context_text": ctx,
                "start_dt": entry["start_dt"],
                "end_dt": entry["end_dt"],
                "duration_years": dur_years,
                "relevance_classification": rel_class,
                "explanation": explanation,
                "included": is_included,
                "confidence": entry["confidence"]
            }
            record_audits.append(audit_item)

            if is_included:
                relevant_intervals.append((entry["start_dt"], entry["end_dt"]))
                confidences.append(entry["confidence"])

        if not relevant_intervals:
            return {
                "relevant_years": 0.0,
                "record_audits": record_audits,
                "confidence": 0.0,
                "audit_explanation": f"No employment records met relevance threshold for '{req_name}'."
            }

        sorted_intervals = sorted(relevant_intervals, key=lambda x: x[0])
        merged = []
        cur_start, cur_end = sorted_intervals[0]

        for next_start, next_end in sorted_intervals[1:]:
            if next_start <= cur_end:
                cur_end = max(cur_end, next_end)
            else:
                merged.append((cur_start, cur_end))
                cur_start, cur_end = next_start, next_end
        merged.append((cur_start, cur_end))

        total_days = sum((end - start).days for start, end in merged)
        rel_years = round(total_days / 365.25, 1)
        avg_conf = round(sum(confidences) / len(confidences), 2) if confidences else 0.80

        explanation_parts = [f"{a['relevance_classification']} [{a['duration_years']} yrs]: {a['explanation']}" for a in record_audits if a['included']]
        audit_explanation = f"Total non-overlapping relevant experience: {rel_years} years ({'; '.join(explanation_parts)})"

        return {
            "relevant_years": rel_years,
            "record_audits": record_audits,
            "confidence": avg_conf,
            "audit_explanation": audit_explanation
        }

    @classmethod
    def calculate_experience_years(cls, date_entries: List[Dict[str, Any]], domain_keywords: List[str] = None) -> Tuple[float, List[str], float]:
        if not date_entries:
            return 0.0, [], 0.0

        filtered = []
        if domain_keywords:
            kw_lower = [k.lower() for k in domain_keywords]
            for entry in date_entries:
                ctx = entry.get("context_text", "").lower()
                if any(kw in ctx for kw in kw_lower):
                    filtered.append(entry)
        else:
            filtered = date_entries

        if not filtered:
            return 0.0, [], 0.0

        sorted_entries = sorted(filtered, key=lambda x: x["start_dt"])
        merged_intervals = []
        excerpts = []
        confidences = []

        cur_start = sorted_entries[0]["start_dt"]
        cur_end = sorted_entries[0]["end_dt"]
        excerpts.append(f"{sorted_entries[0]['raw_excerpt']} ({sorted_entries[0]['context_text'][:60]}...)")
        confidences.append(sorted_entries[0]["confidence"])

        for next_entry in sorted_entries[1:]:
            next_start = next_entry["start_dt"]
            next_end = next_entry["end_dt"]

            if next_start <= cur_end:
                cur_end = max(cur_end, next_end)
            else:
                merged_intervals.append((cur_start, cur_end))
                cur_start, cur_end = next_start, next_end

            exc_str = f"{next_entry['raw_excerpt']} ({next_entry['context_text'][:60]}...)"
            if exc_str not in excerpts:
                excerpts.append(exc_str)
            confidences.append(next_entry["confidence"])

        merged_intervals.append((cur_start, cur_end))

        total_days = sum((end - start).days for start, end in merged_intervals)
        total_years = round(total_days / 365.25, 1)
        avg_confidence = round(sum(confidences) / len(confidences), 2) if confidences else 0.0

        return total_years, excerpts, avg_confidence

    @classmethod
    def extract_date_ranges(cls, text: str) -> List[Tuple[datetime, datetime, str, float]]:
        entries = cls.extract_date_ranges_with_context(text)
        return [(e["start_dt"], e["end_dt"], e["raw_excerpt"], e["confidence"]) for e in entries]

    @classmethod
    def calculate_total_experience_years(cls, date_ranges: List[Tuple[datetime, datetime, str, float]]) -> Tuple[float, List[str], float]:
        entries = [{"start_dt": r[0], "end_dt": r[1], "raw_excerpt": r[2], "context_text": r[2], "confidence": r[3]} for r in date_ranges]
        return cls.calculate_experience_years(entries)
