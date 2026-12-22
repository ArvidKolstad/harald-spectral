import re
from pathlib import Path

RAW_LEGISLATION_DIR = Path("data/raw/legislation")
PROCESSED_LEGISLATION_DIR = Path("data/processed/legislation")

RAW_CASES_DIR = Path("data/raw/cases")
INTERMEDIATE_CASES_DIR = Path("data/intermediate/cases")
PROCESSED_CASES_DIR = Path("data/processed/cases")

HTTP_HEADERS = {
    "User-Agent": "Student project; contact: simoe@chalmers.se"
}

class LegislationRegExPatterns:
    CHAPTER_PATTERN = re.compile(
        r"^(?P<chapter>\d+)\s*kap",
        flags=re.IGNORECASE,
    )
    SECTION_PATTERN = re.compile(
        r"""
        ^(?:(?P<header>(?![ \t]*\.[ \t]*$)[^\r\n]+)\r?\n)?
        [ \t]*(?P<section>\d+(?:[ \t]*[a-zåäö])?)[ \t]*§[ \t]*\r?\n
        (?P<text>[\s\S]*?)
        ^\.[ \t]*\r?$
        """,
        flags=re.IGNORECASE | re.VERBOSE | re.MULTILINE
    )


class CaseRegExPatterns:
    HIGHER_INSTANCE_PATTERN = re.compile(
        r"\bSVEA\s+HOVRÄTT\b",
        flags=re.IGNORECASE,
    )
    LOWER_INSTANCE_PATTERN = re.compile(
        r"""
        HYRES[\s-]*(?:OCH[\s-]*ARRENDE[\s-]*)?NÄMNDEN
        |HYRESNÄMNDEN
        |TINGSRÄTT
        """,
        flags=re.IGNORECASE | re.VERBOSE,
    )
    APPEAL_INSTRUCTIONS_PATTERNS = (
        re.compile(r"HUR\s+MAN\s+ÖVERKLAGAR", re.IGNORECASE),
        re.compile(r"SÅ\s+HÄR\s+GÖR\s+DU", re.IGNORECASE),
        re.compile(r"PRÖVNINGSTILLSTÅND", re.IGNORECASE),
        re.compile(
            r"ÖVERKLAGANDET\s+SKA\s+HA\s+KOMMIT\s+IN",
            re.IGNORECASE,
        ),
    )
    HEADER_PATTERN = re.compile(
        r"""
        ^(?:Sid|Sida)\s+\d+(?:\s*\(\d+\))?
        |SVEA\s+HOVRÄTT
        |HYRES[\s-]+OCH[\s-]+ARRENDE[\s-]*NÄMNDEN
        |Avdelning\s+\d+
        |Mål\s+nr
        """,
        re.IGNORECASE | re.VERBOSE,
    )
    FOOTER_PATTERN = re.compile(
        r"""
        Dok\.Id
        |Postadress
        |Besöksadress
        |Expeditionstid
        |Öppettider
        |Telefon
        |Telefax
        |E-post
        |www\.
        |domstol\.se
        """,
        re.IGNORECASE | re.VERBOSE,
    )
    SECTION_PATTERNS = {
        "appealed_decision": [
            r"ÖVERKLAGAT AVGÖRANDE",
            r"BERÖRT AVGÖRANDE",
        ],
        "parties": [
            r"PARTER",
        ],
        "case_type": [
            r"SAKEN",
        ],
        "claims": [
            r"YRKANDE I HOVRÄTTEN",
            r"YRKANDEN I HOVRÄTTEN",
            r"YRKANDE OCH INSTÄLLNING",
            r"YRKANDEN M\.?M\.? I HOVRÄTTEN",
            r"YRKANDEN M\.?M\.?",
            r"YRKANDEN",
        ],
        "arguments": [
            r"PARTERNAS TALAN",
            r"PARTS TALAN",
            r"KLAGANDE PARTS TALAN",
            r"GRUNDER OCH UTVECKLING AV TALAN",
            r"GRUNDER OCH OMSTÄNDIGHETER",
            r"GRUNDER, OMSTÄNDIGHETER M\.?M\.?",
            r"UTVECKLING AV TALAN",
        ],
        "evidence": [
            r"UTREDNINGEN I MÅLET",
            r"UTREDNINGEN I HOVRÄTTEN",
            r"UTREDNINGEN",
            r"UTREDNING",
            r"BEVISNING",
        ],
        "reasons": [
            r"HOVRÄTTENS SKÄL",
            r"HOVRÄTTENS BEDÖMNING"
            r"HYRESNÄMNDENS SKÄL",
            r"HYRESNÄMNDENS BEDÖMNING",
            r"NÄMNDENS SKÄL",
            r"NÄMNDENS BEDÖMNING",
            r"BEDÖMNINGEN I SAK",
            r"SKÄL",
            r"SKÄL FÖR BESLUT",
        ],
        "outcome": [
            r"HOVRÄTTENS AVGÖRANDE",
            r"NÄMNDENS AVGÖRANDE",
            r"HYRENÄMNDENS AVGÖRANDE",
        ],
    }


def build_heading_pattern() -> re.Pattern:
    alternatives = [
        pattern
        for patterns in CaseRegExPatterns.SECTION_PATTERNS.values()
        for pattern in patterns
    ]

    alternatives.sort(key=len, reverse=True)

    return re.compile(
        rf"(?mi)^[ \t]*(?P<heading>{'|'.join(alternatives)})[ \t]*$",
        flags = re.IGNORECASE
    )


def extract_date(text: str) -> str | None:
    match = re.search(r"\d{4}-\d{2}-\d{2}", text)
    if not match:
        return None
    return match.group(0).strip()


def clean_text_block(text: str) -> str:
    # Remove divider lines
    text = re.sub(r"(?m)^[ \t]*_{2,}[ \t]*\r?\n?", "\n", text)
    
    # Remove uneccesary white space
    lines = [
        re.sub(r"[ \t]+", " ", line).strip()
        for line in text.splitlines()
    ]
    
    return "\n".join(line for line in lines if line)

