# Opportunity Hub CV Screener v3.0 - Scoring & Evidence Methodology

## Executive Statement
Opportunity Hub CV Screener v3.0 operates on an **Evidence-Based Screening Model**. The system evaluates candidates purely based on verifiable evidence extracted from submitted CV documents against recruiter-approved Job Description criteria.

AI may assist document parsing, but all final scores are calculated using deterministic, auditable rules.

## Core Formula & Scoring Architecture

### 1. Requirement Weighting & Categories
- **KNOCKOUT**: Critical mandatory requirement. Failure to demonstrate a Knockout requirement flags the candidate with `KNOCKOUT_FAILED` status regardless of aggregate score.
- **REQUIRED**: Mandatory core requirement (Default Weight: `4.0`).
- **PREFERRED**: Supplementary desirable skill or experience (Default Weight: `1.0`).

### 2. Evidence Levels & Point Multipliers
For each approved requirement, the candidate's CV is searched for supporting evidence:

| Evidence Level | Description | Point Multiplier |
|---|---|---|
| **Direct Evidence** | Explicit, exact match in CV (e.g., job title, specific tool, explicit statement). | 1.0 (100%) |
| **Strong Evidence** | Highly relevant contextual evidence or validated synonym match. | 0.85 (85%) |
| **Present Evidence** | General mention of skill/domain without detailed contextual depth. | 0.70 (70%) |
| **Weak / Limited Evidence** | Tangential mention or indirect relevance. | 0.40 (40%) |
| **Negative Evidence** | CV explicitly disclaims capability or specifies conflicting qualification. | 0.0 (0%) |
| **Not Demonstrated** | No supporting evidence found in CV text. | 0.0 (0%) |

*Note: The status "Not Demonstrated" is used instead of "Does Not Have", as absence of evidence in a CV does not conclusively prove lack of candidate capability.*

### 3. Score Calculations
- **Earned Points**: $\text{Points} = \text{Weight} \times \text{Multiplier}$
- **Mandatory Match %**: $\frac{\sum \text{Earned Points (Required Requirements)}}{\sum \text{Max Points (Required Requirements)}} \times 100$
- **Preferred Match %**: $\frac{\sum \text{Earned Points (Preferred Requirements)}}{\sum \text{Max Points (Preferred Requirements)}} \times 100$
- **Overall Score**: Weighted composite of Mandatory Match % (80% default weight) and Preferred Match % (20% default weight).

### 4. Ranking Tiers & Classification
- **STRONG MATCH** (80.0% – 100.0%): Candidate meets or exceeds all core requirements with strong evidence.
- **GOOD MATCH** (65.0% – 79.9%): Candidate meets key required criteria with solid evidence.
- **REVIEW** (50.0% – 64.9%): Candidate has partial coverage or ambiguous experience requiring human recruiter inspection.
- **WEAK MATCH** (< 50.0%): Candidate lacks critical required evidence.

### 5. Experience Engine Methodology
- Employment date ranges (e.g. `Jan 2020 - Present`, `2018 - 2022`) are extracted and converted to continuous time intervals.
- Overlapping employment periods are deduplicated to prevent artificial inflation of total experience.
- Ambiguous dates (e.g. `2020` without months) trigger lower confidence ratings in the candidate audit table.
