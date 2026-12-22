"""Script for downloading sfs-1970-994 (Jordabalken) from Riksdagen.
"""

import re

import requests
from bs4 import BeautifulSoup

from src.data.data_utils import HTTP_HEADERS, RAW_LEGISLATION_DIR
RAW_LEGISLATION_DIR.mkdir(parents=True, exist_ok=True)

URL = "https://data.riksdagen.se/dokument/sfs-1970-994.html"

def download_legislation(save_txt: bool = True, save_html: bool = False) -> str:
    http_response = requests.get(URL, headers=HTTP_HEADERS)
    http_response.raise_for_status()

    print(f"Data downloaded from {URL}")

    soup = BeautifulSoup(http_response.text, "html.parser")
    text = soup.get_text(separator="\n", strip=True)

    if save_html:
        output_path = RAW_LEGISLATION_DIR / "sfs-1970-994.html"
        with output_path.open("w") as f:
            f.write(soup.prettify())
        print(f"Legislation saved as HTML in {output_path}")
        
    if save_txt:
        output_path = RAW_LEGISLATION_DIR / "sfs-1970-994.txt"
        with output_path.open("w", encoding="utf-8") as f:
            f.write(text)
        print(f"Legislation saved as txt in {output_path}")

    return text

def extract_chapter(text: str, chapter: int, save_txt: bool = True) -> str:
    # Regex for "everything from 12 Kap to 13 Kap"
    pattern = r"^12\s+kap\.\s+Hyra\s*$.*?(?=^13\s+kap\.)"
    pattern = (
        rf"^{chapter} [Kk]ap\. [A-ZÅÄÖ][^\n]*$"
        rf".*?(?=^{chapter+1} [Kk]ap\. [A-ZÅÄÖ]|^Övergångsbestämmelser$)"
    )

    matches = list(re.finditer(pattern, text, flags=re.MULTILINE | re.DOTALL))

    if len(matches) < 2:
        raise ValueError(f"Chapter {chapter} not found")

    chapter_text = matches[1].group(0).strip()

    if save_txt:
        chapter_output_path = RAW_LEGISLATION_DIR / f"sfs-1970-994-k{chapter}.txt"
        with chapter_output_path.open("w", encoding="utf-8") as f:
            f.write(chapter_text)
        print(f"Chapter {chapter} text saved in {chapter_output_path}")

    return chapter_text


if __name__ == "__main__":
    text = download_legislation(save_txt=True)
    chapter_text = extract_chapter(text, chapter=12, save_txt=True)
