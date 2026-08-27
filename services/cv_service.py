import re
from typing import Dict, Any, List

class CVService:
    @classmethod
    def parse_cv(cls, text: str) -> Dict[str, Any]:
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        name = cls._extract_candidate_name(lines)
        email = cls._extract_email(text)
        phone = cls._extract_phone(text)

        skills = cls._extract_skills(text)
        certifications = cls._extract_certifications(text)
        education = cls._extract_education(text)

        # Build clean scoring payload (without direct identifiers)
        scoring_payload_text = cls.strip_direct_identifiers(text, name, email, phone)

        return {
            "candidate_name": name,
            "email": email,
            "phone": phone,
            "raw_text": text,
            "scoring_payload_text": scoring_payload_text,
            "skills": skills,
            "certifications": certifications,
            "education": education
        }

    @classmethod
    def strip_direct_identifiers(cls, text: str, name: str, email: str, phone: str) -> str:
        clean = text
        if name and len(name) > 2:
            clean = clean.replace(name, "[CANDIDATE_NAME]")
        if email:
            clean = clean.replace(email, "[CANDIDATE_EMAIL]")
        if phone:
            clean = clean.replace(phone, "[CANDIDATE_PHONE]")

        # Strip standard email/phone regex
        clean = re.sub(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', '[ANONYMIZED_EMAIL]', clean)
        clean = re.sub(r'(\+?\d{1,3}[\s-]?)?\(?\d{3}\)?[\s-]?\d{3}[\s-]?\d{4,6}', '[ANONYMIZED_PHONE]', clean)
        return clean

    @staticmethod
    def _extract_candidate_name(lines: List[str]) -> str:
        if not lines:
            return "Unknown Candidate"
        for line in lines[:5]:
            if len(line) < 50 and not any(k in line.lower() for k in ["curriculum", "resume", "cv", "email", "phone", "profile", "summary"]):
                clean = re.sub(r'^(Dr\.|Mr\.|Mrs\.|Ms\.|Prof\.)\s*', '', line, flags=re.IGNORECASE).strip()
                if clean:
                    return clean
        return lines[0][:40]

    @staticmethod
    def _extract_email(text: str) -> str:
        match = re.search(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', text)
        return match.group(0) if match else ""

    @staticmethod
    def _extract_phone(text: str) -> str:
        match = re.search(r'(\+?\d{1,3}[\s-]?)?\(?\d{3}\)?[\s-]?\d{3}[\s-]?\d{4,6}', text)
        return match.group(0) if match else ""

    @staticmethod
    def _extract_skills(text: str) -> List[str]:
        known_skills = [
            "Emergency Medicine", "Primary Care", "General Practice", "Paediatrics", "Pediatrics",
            "Obstetrics", "Gynaecology", "Gynecology", "Chronic Disease Management",
            "Outpatient Care", "Inpatient Care", "Surgery", "Minor Surgery", "Clinical Diagnostics",
            "EMR", "Electronic Medical Records", "Patient Consultation", "Triage", "Internal Medicine",
            "Meta Ads", "Google Analytics 4", "GA4", "Microsoft Excel", "Excel", "Google Workspace",
            "Customer Support", "Customer Service"
        ]
        text_lower = text.lower()
        found = []
        for s in known_skills:
            if re.search(r'\b' + re.escape(s.lower()) + r'\b', text_lower):
                found.append(s)
        return found

    @staticmethod
    def _extract_certifications(text: str) -> List[str]:
        certs = []
        patterns = [
            r'MDCN\s*(?:Full|Temporary)?\s*(?:Registration|License)?\s*(?:No\.?:?\s*\w+)?',
            r'NYSC\s*(?:Discharge|Exemption)?\s*(?:Certificate)?',
            r'BLS|Basic Life Support',
            r'ACLS|Advanced Cardiovascular Life Support',
            r'PALS|Pediatric Advanced Life Support',
            r'PLAB|USMLE'
        ]
        for p in patterns:
            matches = re.findall(p, text, re.IGNORECASE)
            for m in matches:
                if m and m not in certs:
                    certs.append(m)
        return certs

    @staticmethod
    def _extract_education(text: str) -> List[str]:
        edu = []
        patterns = [
            r'MBBS', r'MB\.ChB', r'M\.B\.B\.S', r'Doctor of Medicine', r'Bachelor of Medicine',
            r'B\.Sc\s+[\w\s]+', r'M\.Sc\s+[\w\s]+', r'Ph\.D'
        ]
        for p in patterns:
            matches = re.findall(p, text, re.IGNORECASE)
            for m in matches:
                if m and m not in edu:
                    edu.append(m)
        return edu

    @classmethod
    def anonymize_cv_data(cls, candidate_data: Dict[str, Any], candidate_index: int) -> Dict[str, Any]:
        anon_data = dict(candidate_data)
        anon_id = f"CAND-{candidate_index:03d}"
        anon_data["display_name"] = anon_id
        anon_data["original_name"] = candidate_data.get("candidate_name", "Unknown")
        anon_data["email"] = "[ANONYMIZED]"
        anon_data["phone"] = "[ANONYMIZED]"

        if "parsed_data" in anon_data and isinstance(anon_data["parsed_data"], dict):
            pdata = dict(anon_data["parsed_data"])
            pdata["candidate_name"] = anon_id
            pdata["email"] = "[ANONYMIZED]"
            pdata["phone"] = "[ANONYMIZED]"
            anon_data["parsed_data"] = pdata

        return anon_data
