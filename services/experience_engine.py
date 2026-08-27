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
    def extract_date_ranges(cls, text: str) -> List[Tuple[datetime, datetime, str, float]]:
        """
        Extracts employment date ranges and returns (start_date, end_date, raw_excerpt, confidence).
        """
        ranges = []
        now = datetime.now()

        # Pattern 1: Month YYYY - Month YYYY / Present
        p1 = re.compile(
            r'\b(Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+(\d{4})\s*[\–\—\-to\s]+\s*(Present|Current|Now|(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+(\d{4}))\b',
            re.IGNORECASE
        )

        # Pattern 2: YYYY - YYYY / Present
        p2 = re.compile(
            r'\b(20\d{2}|19\d{2})\s*[\–\—\-to\s]+\s*(Present|Current|Now|20\d{2}|19\d{2})\b',
            re.IGNORECASE
        )

        for match in p1.finditer(text):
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
                ranges.append((start_dt, end_dt, match.group(0), 1.0))

        # Check YYYY - YYYY matches if no month matches found near them
        for match in p2.finditer(text):
            y1_str, end_str = match.groups()
            start_year = int(y1_str)
            start_dt = datetime(start_year, 1, 1)

            if end_str.lower() in ['present', 'current', 'now']:
                end_dt = now
            else:
                end_year = int(end_str)
                end_dt = datetime(end_year, 12, 31)

            # Avoid duplication if already covered by m1
            already_covered = any(abs((r[0] - start_dt).days) < 365 and abs((r[1] - end_dt).days) < 365 for r in ranges)
            if not already_covered and start_dt <= end_dt:
                ranges.append((start_dt, end_dt, match.group(0), 0.75)) # Lower confidence for year-only

        return ranges

    @classmethod
    def calculate_total_experience_years(cls, date_ranges: List[Tuple[datetime, datetime, str, float]]) -> Tuple[float, List[str], float]:
        """
        Deduplicates overlapping date ranges and returns (total_years, audit_excerpts, aggregate_confidence).
        """
        if not date_ranges:
            return 0.0, [], 0.0

        # Sort intervals by start date
        sorted_ranges = sorted(date_ranges, key=lambda x: x[0])
        merged_intervals = []
        excerpts = []
        confidences = []

        cur_start, cur_end, cur_excerpt, cur_conf = sorted_ranges[0]
        excerpts.append(cur_excerpt)
        confidences.append(cur_conf)

        for next_start, next_end, next_excerpt, next_conf in sorted_ranges[1:]:
            if next_start <= cur_end:
                # Overlap detected, merge
                cur_end = max(cur_end, next_end)
            else:
                merged_intervals.append((cur_start, cur_end))
                cur_start, cur_end = next_start, next_end

            if next_excerpt not in excerpts:
                excerpts.append(next_excerpt)
            confidences.append(next_conf)

        merged_intervals.append((cur_start, cur_end))

        total_days = sum((end - start).days for start, end in merged_intervals)
        total_years = round(total_days / 365.25, 1)
        avg_confidence = round(sum(confidences) / len(confidences), 2) if confidences else 0.0

        return total_years, excerpts, avg_confidence
