"""Script for parsing a chapter of legislation and create .json files
for each chapter.

Part of project "Retrieval-augmented outcome prediction for Swedish tenancy 
disputes." in course DAT450 Machine learning for natural language processing.

NOTE: "text" should be a single chapter. Maybe implement for multiple chapters.

TODO: Complete find_references()
TODO: Add check for "Upphör att gälla U: XXXX-XX-XX" and "Träder i kraft I: 
XXXX-XX-XX"
"""

import re
import os
import json
from typing import Iterator

OUTPUT_DIR = "data/jsons/legislation"
os.makedirs(OUTPUT_DIR, exist_ok=True)

def extract_chapter(text: str) -> int | None:
    pattern = r"^(?P<chapter>\d+)\s*kap"

    chapter_match = re.search(pattern, text, flags=re.IGNORECASE)

    if chapter_match:
        return int(chapter_match.group("chapter"))
    else:
        return None


def find_sections(text: str) -> Iterator[re.Match]:
    pattern = (
        r"^"
        r"(?:(?P<header>(?![ \t]*\.[ \t]*$)[^\r\n]+)\r?\n)?"
        r"[ \t]*(?P<section>\d+(?:[ \t]*[a-zåäö])?)[ \t]*§[ \t]*\r?\n"
        r"(?P<text>[\s\S]*?)"
        r"^\.[ \t]*\r?$"
    )

    return re.finditer(
        pattern,
        text,
        flags=re.MULTILINE | re.IGNORECASE,
    )


def find_referenced_sections(chapter_text: str) -> list[str]:
    raise NotImplementedError()


def build_jsonl(text: str) -> None:
    chapter = extract_chapter(text)
    current_header = None
    
    matches = find_sections(text)
    
    output_path = f"{OUTPUT_DIR}/sfs-1970-994-k{chapter}.jsonl"
    
    with open(output_path, "w", encoding="utf-8") as f:
    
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
                "referenced_sections": [], # TODO: Implement this
            }
            
            json.dump(data, f, ensure_ascii=False, separators=(", ", ": "))
            f.write("\n")
    
    print(f"Parsed legislation saved at {output_path}")
    

def main() -> None:
    raw_text_path = "data/raw/legislation/sfs-1970-994-k12.txt"
    
    with open(raw_text_path, "r", encoding="utf-8") as f:
        text = f.read()
        
    build_jsonl(text)


if __name__ == "__main__":
    main()