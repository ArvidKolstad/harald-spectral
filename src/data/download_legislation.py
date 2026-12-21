"""Script for downloading sfs-1970-994 (Jordabalken) from Riksdagen.

Part of project "Retrieval-augmented outcome prediction for Swedish tenancy 
disputes." in course DAT450 Machine learning for natural language processing.
"""

import re
import os

import requests
from bs4 import BeautifulSoup


URL = "https://data.riksdagen.se/dokument/sfs-1970-994.html"
HTTP_HEADERS = {
    "User-Agent": "Student project; contact: simoe@chalmers.se"
}
OUTPUT_DIR = "data/raw/legislation"
os.makedirs(OUTPUT_DIR, exist_ok=True)


def download_legislation(save_html: bool = False) -> str:
    http_response = requests.get(URL, headers=HTTP_HEADERS)
    http_response.raise_for_status()
    
    print(f"Data downloaded from {URL}")
    
    soup = BeautifulSoup(http_response.text, "html.parser")
    
    if save_html:
        with open("data/raw/legislation/sfs-1970-994.html", "w") as f:
            f.write(soup.prettify())
        print("Data saved as data/raw/legislation/sfs-1970-994.html")
    
    return soup.get_text(separator="\n", strip=True)


def extract_chapter(text: str, chapter: int) -> str:
    # Regex for "everything from 12 Kap to 13 Kap"
    pattern = r"^12\s+kap\.\s+Hyra\s*$.*?(?=^13\s+kap\.)"
    pattern = (
        rf"^{chapter} [Kk]ap\. [A-ZÅÄÖ][^\n]*$"
        rf".*?(?=^{chapter + 1} [Kk]ap\. [A-ZÅÄÖ]|^Övergångsbestämmelser$)"
    )
    
    matches = list(re.finditer(
        pattern, text, flags=re.MULTILINE | re.DOTALL
    ))

    if len(matches) < 2:
        raise ValueError(f"Chapter {chapter} not found")

    return matches[1].group(0).strip()
    

def main() -> None:
    text = download_legislation(save_html=False)
    
    with open(f"{OUTPUT_DIR}/sfs-1970-994.txt", "w") as f:
        f.write(text)
    print(f"Full text saved as {OUTPUT_DIR}/sfs-1970-994.txt")    
    
    
    # Extract and save chapter
    chapter = 12
    k12_text = extract_chapter(text, chapter)
    
    out_path = f"{OUTPUT_DIR}/sfs-1970-994-k{chapter}.txt"
    with open(out_path, "w") as f:
        f.write(k12_text)
    print(f"Chapter {chapter} text saved as {out_path}")    


if __name__ == "__main__":
    main()
