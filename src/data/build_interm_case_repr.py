"""Script for building an itermediate representation of the case data. Takes 
downloaded PDFs, converts to raw text using pymupdf and stores as two .txt, one 
for the higher instance (Hovrätten) part and one for the lower instance 
(Hyresnämnd/Tingsrätt etc.) part of the documents. Removes page headers and 
footers, unneccesary whitespaces/newlines and the common appendix "Hur man
överklagar". Also stores metadata as case.json.

TODO: Refine text cleaning.
TODO: Maybe add parsing of lower court and date of lower court decision
"""

import re
import json
from enum import StrEnum
from pathlib import Path
from dataclasses import dataclass

import pymupdf

from src.data.data_utils import CaseRegExPatterns, extract_date, \
    clean_text_block, INTERMEDIATE_CASES_DIR, RAW_CASES_DIR
INTERMEDIATE_CASES_DIR.mkdir(parents=True, exist_ok=True)

RAW_CASE_PATHS = list(RAW_CASES_DIR.glob("**/*.pdf"))

class PageClass(StrEnum):
    HIGHER_INSTANCE_DECISION = "higher_instance_decision"
    LOWER_INSTANCE_DECISION = "lower_instance_decision"
    APPEAL_INSTRUCTIONS = "appeal_instructions"
    OTHER_ATTACHMENT = "other_attachment"
    UNKNOWN = "unknown"

@dataclass
class TextBlock:
    bbox: tuple[float, float, float, float]
    text: str
    block_number: int
    block_type: int
        
@dataclass
class ExtractedPage:
    page_number: int
    width: float
    height: float
    text_raw: str
    blocks: list[TextBlock]
    page_class: PageClass = PageClass.UNKNOWN
    date: str | None = None
    text_cleaned: str = ""


def is_page_furniture(block: TextBlock, page: ExtractedPage) -> bool:
    text = " ".join(block.text.split())

    in_header_region = block.bbox[1] < page.height * 0.15
    in_footer_region = block.bbox[3] > page.height * 0.85

    return (
        in_header_region and bool(CaseRegExPatterns.HEADER_PATTERN.search(text))
    ) or (
        in_footer_region and bool(CaseRegExPatterns.FOOTER_PATTERN.search(text))
    )
    

def get_header_text(page: ExtractedPage) -> str:
    return "\n".join(
        block.text
        for block in page.blocks
        if block.bbox[1] < page.height * 0.15
    )


def classify_page(page: ExtractedPage) -> PageClass:
    header_text = get_header_text(page)

    appeal_instruction_matches = sum(
        bool(pattern.search(page.text_raw))
        for pattern in CaseRegExPatterns.APPEAL_INSTRUCTIONS_PATTERNS
    )

    # Require more than just "Hur man överklagar", since that can occur
    # as a short reference on the final substantive page.
    if appeal_instruction_matches >= 2:
        return PageClass.APPEAL_INSTRUCTIONS

    if CaseRegExPatterns.HIGHER_INSTANCE_PATTERN.search(header_text):
        return PageClass.HIGHER_INSTANCE_DECISION

    if CaseRegExPatterns.LOWER_INSTANCE_PATTERN.search(header_text):
        return PageClass.LOWER_INSTANCE_DECISION

    return PageClass.UNKNOWN


def classify_pages(pages: list[ExtractedPage]) -> None:
    current_segment = PageClass.UNKNOWN

    for page in pages:
        detected_class = classify_page(page)

        if detected_class in {
            PageClass.HIGHER_INSTANCE_DECISION,
            PageClass.LOWER_INSTANCE_DECISION,
        }:
            current_segment = detected_class
            page.page_class = detected_class

        elif detected_class == PageClass.APPEAL_INSTRUCTIONS:
            page.page_class = PageClass.APPEAL_INSTRUCTIONS

        elif current_segment != PageClass.UNKNOWN:
            # Continuation page without a recognizable court header
            page.page_class = current_segment


def extract_pdf(path: Path | str) -> list[ExtractedPage]:
    extracted_pages: list[ExtractedPage] = []

    with pymupdf.open(path) as doc:
        for page_number, page in enumerate(doc, start=1):
            raw_blocks = page.get_text("blocks", sort=True)

            blocks = [
                TextBlock(
                    bbox=(block[0], block[1], block[2], block[3]),
                    text=block[4],
                    block_number=block[5],
                    block_type=block[6],
                )
                for block in raw_blocks
                if block[6] == 0  # Text blocks only
            ]

            extracted_pages.append(
                ExtractedPage(
                    page_number=page_number,
                    width=page.rect.width,
                    height=page.rect.height,
                    text_raw=page.get_text("text", sort=True),
                    blocks=blocks,
                )
            )

    return extracted_pages


def process_pages(pages: list[ExtractedPage]) -> None:
    for page in pages:
        # Skip appeal instructions
        if page.page_class == PageClass.APPEAL_INSTRUCTIONS:
            continue
        
        # Extract date from raw page
        page.date = extract_date(page.text_raw)
        
        # Clean and concat text in blocks
        cleaned_blocks = []
        for block in page.blocks:
            # Skip page headers and footers
            if is_page_furniture(block, page):
                continue

            cleaned = clean_text_block(block.text)

            if cleaned:
                cleaned_blocks.append(cleaned)

        combined_blocks = "\n".join(cleaned_blocks)
        
        # Remove unnecessary linebreaks
        page.text_cleaned = re.sub(
            r"([a-zåäö0-9\-\.,])\n([a-zåäö0-9\(])", r"\1 \2", 
            combined_blocks)


def save_intermediate(pages: list[ExtractedPage], case_id: str) -> None:
    higher_instance_text = ""
    higher_instance_date = None
    higher_instance_pages = []
    
    lower_instance_text = ""
    lower_instance_date = None
    lower_instance_pages = []
    
    for page_number, page in enumerate(pages, start=1):
        
        if page.page_class == PageClass.HIGHER_INSTANCE_DECISION:
            higher_instance_text += page.text_cleaned
            
            if not higher_instance_date:
                higher_instance_date = page.date
                
            higher_instance_pages.append(page_number)
        
        elif page.page_class == PageClass.LOWER_INSTANCE_DECISION:
            lower_instance_text += page.text_cleaned
            
            if not lower_instance_date:
                lower_instance_date = page.date
                
            lower_instance_pages.append(page_number)
    
    case_dir = INTERMEDIATE_CASES_DIR / Path(case_id)
    case_dir.mkdir(exist_ok=True)
    
    # print(f"Saving processed case at {case_dir}")
    
    with open(case_dir / "case.json", "w", encoding="utf-8") as f:
        json.dump({
            "id": case_id,
            "source_pdf": f"{case_id}.pdf",
            "date": higher_instance_date,
            "components": {
                "higher_instance": {
                "court": "Svea Hovrätt",
                "case_number": case_id.replace("_", " "),
                "decision_date": higher_instance_date,
                "pages": higher_instance_pages,
                "text_file": "higher_instance.txt"
                },
                "lower_instance": {
                "court": "Not implemented", # TODO: Maybe implement this
                "case_number": "Not implemented", # TODO: Maybe implement this
                "decision_date": lower_instance_date,
                "pages": lower_instance_pages,
                "text_file": "lower_instance.txt"
                }
            },
        }, f, ensure_ascii=False, indent=2)        

    with open(case_dir / "higher_instance.txt", "w", encoding="utf-8") as f:
        f.write(higher_instance_text)

    with open(case_dir / "lower_instance.txt", "w", encoding="utf-8") as f:
        f.write(lower_instance_text)


def build_intermediate_case_representation(
    raw_case_paths: list[Path] = RAW_CASE_PATHS
    ) -> None:
    
    for i, case_path in enumerate(raw_case_paths, start=1):
        case_id = case_path.stem
        print(f"[{i}/{len(raw_case_paths)}] Processing case {case_id}...")
        
        pages = extract_pdf(case_path)
        classify_pages(pages)
        process_pages(pages)
        
        save_intermediate(pages, case_id)

    
if __name__ == "__main__":
    build_intermediate_case_representation()
