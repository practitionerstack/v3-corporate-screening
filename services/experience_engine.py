import re
from datetime import datetime
from typing import List, Tuple, Dict, Any

MONTH_MAP = {
    'jan': 1, 'january': 1, 'feb': 2, 'february': 2, 'mar': 3, 'march': 3,
    'apr': 4, 'april': 4, 'may': 5, 'jun': 6, 'june': 6, 'jul': 7, 'july': 7,
    'aug': 8, 'august': 8, 'sep': 9, 'september': 9, 'oct': 10, 'october': 10,
    'nov': 11, 'november': 11, 'dec': 12, 'december': 12
}

class ExperienceEngine:
    @classmethod
    def extract_date_ranges_with_context(cls, text: str) -> List[Dict[str, Any]]:
        """
        Extracts employment date ranges alongside surrounding sentence context (role, employer, description).
        Returns list of dicts: {start_dt, end_dt, raw_excerpt, context_text, confidence}
        """
        results = []
        now = datetime.now()

        lines = [line.strip() for line in text.splitlines() if line.strip()]

        p1 = re.compile(
            r'\b(Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+(\d{4})\s*[\–\—\-to\s]+\s*(Present|Current|Now|(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+(\d{4}))\b',
            re.IGNORECASE
        )

        p2 = re.compile(
            r'\b(20\d{2}|19\d{2})\s*[\–\—\-to\s]+\s*(Present|Current|Now|20\d{2}|19\d{2})\b',
            re.IGNORECASE
        )

        for line in lines:
            for match in p1.finditer(line):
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
                        "context_text": line,
                        "confidence": 1.0
                    })

            for match in p2.finditer(line):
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
                        "context_text": line,
                        "confidence": 0.75
                    })

        return results

    @classmethod
    def calculate_experience_years(cls, date_entries: List[Dict[str, Any]], domain_keywords: List[str] = None) -> Tuple[float, List[str], float]:
        """
        Deduplicates overlapping date ranges.
        If domain_keywords supplied, filters to entries matching domain context to compute RELEVANT EXPERIENCE.
        """
        if not date_entries:
            return 0.0, [], 0.0

        filtered = []
        if domain_keywords:
            kw_lower = [k.lower() for k in domain_keywords]
            for entry in date_entries:
                ctx = entry.get("context_text", "").lower()
                if any(kw in ctx for kw in kw_lower):
                    filtered.append(entry)
            # If domain filtering matches nothing, fallback to empty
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
