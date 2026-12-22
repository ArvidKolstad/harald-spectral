"""Script for parsing the intermediate text representations of a case into
relevant sections and metadata. Parsing done using RegEx. Stores a final parsed
representation in json format (jsonl for all cases).

TODO: Improve parsing of sections. Add more common section headings in RegEx
pattersn.
TODO: Parse out gold labels for use in model.
TODO: Maybe add warnings when necessary sections not found, etc.
"""


import re
import json
from pathlib import Path
from dataclasses import dataclass

from src.data.data_utils import CaseRegExPatterns, build_heading_pattern, \
    INTERMEDIATE_CASES_DIR, PROCESSED_CASES_DIR
PROCESSED_CASES_DIR.mkdir(exist_ok=True)

CASE_DIRS = list(INTERMEDIATE_CASES_DIR.glob("*"))

@dataclass
class ParsedSection:
    section_type: str
    heading: str
    text: str
    start: int # Maybe dont need these but could be useful for debugging
    end: int # Maybe dont need these but could be useful for debugging


def heading_to_type(heading: str) -> str:
    for section_type, patterns in CaseRegExPatterns.SECTION_PATTERNS.items():
        for pattern in patterns:
            if re.fullmatch(pattern, heading, flags=re.IGNORECASE):
                return section_type
    return "other"


def parse_sections(text: str) -> list[ParsedSection]:
    heading_pattern = build_heading_pattern()
    matches = list(heading_pattern.finditer(text))

    sections = []

    for index, match in enumerate(matches):
        content_start = match.end()
        content_end = (
            matches[index + 1].start()
            if index + 1 < len(matches)
            else len(text)
        )

        heading = match.group("heading").strip()

        sections.append(
            ParsedSection(
                section_type=heading_to_type(heading),
                heading=heading,
                text=text[content_start:content_end].strip(),
                start=match.start(),
                end=content_end,
            )
        )

    return sections


def load_intermediate_case_data(case_path: Path) -> tuple[str, str, dict]:
    higher_instance_path = case_path / "higher_instance.txt"
    with higher_instance_path.open("r", encoding="utf-8") as f:
        higher_instance_text = f.read()
    
    lower_instance_path = case_path / "lower_instance.txt"
    with lower_instance_path.open("r", encoding="utf-8") as f:
        lower_instance_text = f.read()
    
    case_metadata_path = case_path / "case.json"
    with case_metadata_path.open("r", encoding="utf-8") as f:
        case_metadata = json.load(f)
        
    return higher_instance_text, lower_instance_text, case_metadata


def build_case_data(case_dir: Path, save_json: bool = False) -> dict:
    text_higher, text_lower, metadata = load_intermediate_case_data(case_dir)
    
    sections_higher = parse_sections(text_higher)
    sections_lower = parse_sections(text_lower)
    
    parse_warnings = [] # Not used. TODO: Maybe use
    
    # Init case data
    case_type = None
    higher_instance_parties = None
    lower_instance_parties = None
    appealed_decision = None
    
    higher_instance_sections = {
        "claims": [],
        "arguments": [],
        "evidence": [],
        "outcome": [],
        "reasons": [],
        "other": [],
    }
    lower_instance_sections = {
        "claims": [],
        "arguments": [],
        "evidence": [],
        "outcome": [],
        "reasons": [],
        "other": [],
    }
    
    # Store parsed section data in case data
    for parsed_section in sections_higher:
        
        section_type = parsed_section.section_type
        
        if not case_type and section_type == "case_type":
            case_type = parsed_section.text
            
        elif not higher_instance_parties and section_type == "parties":
            higher_instance_parties = parsed_section.text
            
        elif not appealed_decision and section_type == "appealed_decision":
            appealed_decision = parsed_section.text
            
        elif section_type in higher_instance_sections.keys():
            higher_instance_sections[section_type].append({
                "heading": parsed_section.heading,
                "text": parsed_section.text
            })

    for parsed_section in sections_lower:
        
        section_type = parsed_section.section_type
        
        if not case_type and section_type == "case_type":
            case_type = parsed_section.text
            
        elif not lower_instance_parties and section_type == "parties":
            lower_instance_parties = parsed_section.text
            
        elif section_type in lower_instance_sections.keys():
            lower_instance_sections[section_type].append({
                "heading": parsed_section.heading,
                "text": parsed_section.text
            })
            
    # Build case data
    case_data = {
        "id": metadata["id"],
        "case_type": case_type,
        "decision_date": metadata["date"],
        "higher_instance": {
            "court": metadata["components"]["higher_instance"]["court"],
            "case_number": metadata["components"]["higher_instance"]["case_number"],
            "date": metadata["components"]["higher_instance"]["decision_date"],
            "parties": higher_instance_parties,
            "appealed_decision": appealed_decision,
            "text": text_higher,
            "sections": higher_instance_sections,
        },
        "lower_instance": {
            "court": metadata["components"]["lower_instance"]["court"],
            "case_number": metadata["components"]["lower_instance"]["case_number"],
            "date": metadata["components"]["lower_instance"]["decision_date"],
            "parties": higher_instance_parties,
            "text": text_lower,
            "sections": lower_instance_sections,
        },
        "gold_label": {
            "appeal_disposition": "Not implemented", # TODO: Implement this
            "lower_decision_changed": None # True/False
        },
        "parse_warnings": parse_warnings
    }
    
    if save_json:
        output_path = PROCESSED_CASES_DIR / "individual" / f"{metadata["id"]}.json"
        
        with output_path.open("w", encoding="utf-8") as f:
            json.dump(case_data, f, indent=2, ensure_ascii=False)
            
        # print(f"Case {metadata["id"]} save in {output_path}")
            
    return case_data


def parse_individual_cases_to_json(intermadiate_case_dirs: list[Path] = CASE_DIRS) -> None:
    output_dir = PROCESSED_CASES_DIR / "individual"
    output_dir.mkdir(exist_ok=True)
    
    for i, case_dir in enumerate(intermadiate_case_dirs, start=1):
        case_data = build_case_data(case_dir, save_json=True)

    print(f"{i} individual parsed cases saved in {output_dir}")


def parse_cases_to_jsonl(intermadiate_case_dirs: list[Path] = CASE_DIRS) -> None:
    output_path = PROCESSED_CASES_DIR / "cases.jsonl"
    with output_path.open("w", encoding="utf-8") as f:
        for i, case_dir in enumerate(intermadiate_case_dirs, start=1):
            case_data = build_case_data(case_dir)
            
            json.dump(case_data, f, ensure_ascii=False)
            f.write("\n")

    print(f"{i} parsed cases saved in {output_path}")


if __name__ == "__main__":
    print(CASE_DIRS)
    parse_individual_cases_to_json()
    parse_cases_to_jsonl()