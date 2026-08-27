import re
from typing import List, Dict, Any

SYNONYM_DICTIONARY = {
    "meta ads": ["facebook ads", "instagram ads", "meta advertising", "fb ads"],
    "google analytics 4": ["ga4", "google analytics", "ga 4"],
    "microsoft excel": ["excel", "ms excel", "spreadsheet", "spreadsheets"],
    "google workspace": ["g suite", "gsuite", "google apps"],
    "customer support": ["customer service", "client support", "client service"],
    "mbbs": ["mbbs", "bachelor of medicine", "bachelor of surgery", "mb.chb", "m.b.b.s", "medical degree"],
    "mdcn": ["medical and dental council of nigeria", "mdcn license", "mdcn registration", "mdcn full registration", "medical council license"],
    "nysc": ["national youth service corps", "nysc discharge certificate", "nysc exemption"],
    "bls": ["basic life support", "bls certification"],
    "acls": ["advanced cardiovascular life support", "advanced cardiac life support", "acls certification"],
    "pals": ["pediatric advanced life support", "paediatric advanced life support"],
    "emr": ["electronic medical record", "electronic health record", "ehr", "hospital information system"],
    "general practice": ["primary care", "family medicine", "outpatient care", "general medicine"],
    "emergency medicine": ["emergency care", "casualty", "trauma care", "er care"],
    "paediatrics": ["pediatrics", "child health", "paediatric care", "pediatric care"],
    "obstetrics and gynaecology": ["ob/gyn", "obs and gynae", "maternal care", "obstetrics", "gynecology"]
}

class JDService:
    @staticmethod
    def normalize_term(term: str) -> str:
        term_clean = re.sub(r'[^\w\s]', '', term.lower()).strip()
        for canonical, synonyms in SYNONYM_DICTIONARY.items():
            if term_clean == canonical or term_clean in synonyms:
                return canonical
        return term_clean

    @classmethod
    def extract_requirements(cls, jd_text: str) -> List[Dict[str, Any]]:
        requirements = []
        lines = [line.strip() for line in jd_text.splitlines() if line.strip()]

        current_category = "REQUIRED"
        current_section = "General Requirements"

        bullet_pattern = re.compile(r'^[\bullet\*\-\d+\.\)\>]+\s*(.+)$')

        category_headers = {
            "KNOCKOUT": ["knockout", "non-negotiable", "mandatory requirements", "essential requirements", "disqualifying"],
            "REQUIRED": ["requirement", "requirements", "must have", "qualifications", "key responsibilities", "mandatory"],
            "PREFERRED": ["preferred", "nice to have", "desirable", "bonus", "plus", "added advantage"]
        }

        for line in lines:
            line_lower = line.lower()

            # Check header
            is_header = False
            for cat, keywords in category_headers.items():
                if any(kw in line_lower for kw in keywords) and len(line) < 60 and not bullet_pattern.match(line):
                    current_category = cat
                    current_section = line
                    is_header = True
                    break

            if is_header:
                continue

            match = bullet_pattern.match(line)
            req_text = match.group(1).strip() if match else (line if len(line) < 120 and not line.endswith(':') else "")

            if req_text and len(req_text) > 5:
                # Determine suggested classification
                suggested_cat = current_category
                req_text_lower = req_text.lower()

                # Explicit knockout triggers in line text
                if any(k in req_text_lower for k in ["mandatory", "knockout", "non-negotiable", "must possess valid", "license required", "must be registered", "nysc discharge", "degree required"]):
                    if "prefer" not in req_text_lower and "bonus" not in req_text_lower:
                        suggested_cat = "KNOCKOUT"
                elif any(k in req_text_lower for k in ["prefer", "bonus", "desirable", "plus"]):
                    suggested_cat = "PREFERRED"

                req_name = cls._derive_requirement_name(req_text)
                req_type = cls._determine_type(req_text)
                weight = 5.0 if suggested_cat == "KNOCKOUT" else (4.0 if suggested_cat == "REQUIRED" else 1.0)

                requirements.append({
                    "id": f"REQ-{len(requirements)+1:03d}",
                    "name": req_name,
                    "normalized_name": cls.normalize_term(req_name),
                    "suggested_category": suggested_cat,
                    "category": suggested_cat, # Default approved matches suggested
                    "type": req_type,
                    "weight": weight,
                    "source_section": current_section,
                    "source_excerpt": req_text,
                    "confidence": 0.90,
                    "provenance": "DETERMINISTIC_PARSER"
                })

        if not requirements and lines:
            for i, line in enumerate(lines[:10]):
                if len(line) > 10:
                    req_name = cls._derive_requirement_name(line)
                    requirements.append({
                        "id": f"REQ-{i+1:03d}",
                        "name": req_name,
                        "normalized_name": cls.normalize_term(req_name),
                        "suggested_category": "REQUIRED",
                        "category": "REQUIRED",
                        "type": cls._determine_type(line),
                        "weight": 4.0,
                        "source_section": "Unstructured Section",
                        "source_excerpt": line,
                        "confidence": 0.70,
                        "provenance": "DETERMINISTIC_PARSER_FALLBACK"
                    })

        return requirements

    @staticmethod
    def _derive_requirement_name(text: str) -> str:
        text_clean = re.sub(r'^[^\w]+', '', text).strip()
        parts = re.split(r'[,;:]', text_clean)
        name = parts[0].strip()
        return name[:60] if len(name) > 60 else name

    @staticmethod
    def _determine_type(text: str) -> str:
        txt = text.lower()
        if any(k in txt for k in ["license", "mdcn", "registration", "certified", "certification", "bls", "acls", "pals"]):
            return "certification"
        if any(k in txt for k in ["degree", "mbbs", "bachelor", "master", "qualification", "education"]):
            return "education"
        if any(k in txt for k in ["year", "years", "experience", "practice"]):
            return "experience"
        if any(k in txt for k in ["lagos", "location", "relocate", "resident"]):
            return "location"
        if any(k in txt for k in ["nysc", "work permit", "authorization"]):
            return "work authorization"
        if any(k in txt for k in ["emr", "excel", "tool", "software", "system"]):
            return "tool"
        return "skill"
