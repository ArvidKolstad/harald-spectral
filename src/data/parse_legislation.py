"""Script for parsing a chapter of legislation and saving in .jsonl format.

NOTE: "text" should be a single chapter. Maybe implement for multiple chapters.

TODO: Complete find_references()
TODO: Add check for "Upphör att gälla U: XXXX-XX-XX" and "Träder i kraft I:
XXXX-XX-XX"
"""

import re
import json
from collections.abc import Iterator

from src.data.data_utils import LegislationRegExPatterns, \
    PROCESSED_LEGISLATION_DIR, RAW_LEGISLATION_DIR
PROCESSED_LEGISLATION_DIR.mkdir(parents=True, exist_ok=True)

def extract_chapter(text: str) -> int | None:
    chapter_match = LegislationRegExPatterns.CHAPTER_PATTERN.search(text)

    if chapter_match:
        return int(chapter_match.group("chapter"))
    else:
        return None


def find_sections(text: str) -> Iterator[re.Match]:
    return LegislationRegExPatterns.SECTION_PATTERN.finditer(text)


def find_referenced_sections(chapter_text: str) -> list[str]:
    # TODO: Implement this
    raise NotImplementedError()


def parse_legislation_chapter_to_jsonl(text: str) -> None:
    chapter = extract_chapter(text)
    current_header = None

    matches = find_sections(text)

    output_path = PROCESSED_LEGISLATION_DIR / f"sfs-1970-994-k{chapter}.jsonl"
    with output_path.open("w", encoding="utf-8") as f:
        for match in matches:
            section = match.group("section").replace(" ", "")
            new_header = match.group("header")

            if new_header is not None:
                current_header = new_header.strip()

            data = {
                "id": f"sfs-1970-994-k{chapter}-p{section}",
                "document_type": "legislation",
                "chapter": chapter,
                "section": section,
                "heading": current_header,
                "text": match.group("text").strip(),
                "referenced_sections": [],  # TODO: Implement this
            }

            json.dump(data, f, ensure_ascii=False, separators=(", ", ": "))
            f.write("\n")

    print(f"Parsed legislation saved in {output_path}")


def main() -> None:
    raw_text_path = RAW_LEGISLATION_DIR / "sfs-1970-994-k12.txt"

    with raw_text_path.open("r", encoding="utf-8") as f:
        text = f.read()

    parse_legislation_chapter_to_jsonl(text)


if __name__ == "__main__":
    main()
