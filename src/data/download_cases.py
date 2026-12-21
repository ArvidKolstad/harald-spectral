""" Script for downloading cases from 
https://www.domstol.se/svea-hovratt/svea-hovratts-hyresrattsliga-avgoranden/. 
Only cases before Mars 2025. Cases after are downloaded manually from 
https://rattspraxis.etjanst.domstol.se/sok/sokning.

Part of project "Retrieval-augmented outcome prediction for Swedish tenancy 
disputes." in course DAT450 Machine learning for natural language processing.

NOTE: Code by ChatGPT.

TODO: Maybe add automatic download of cases newer than Mars 2025.
"""

import re
import time
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

LIST_URL = (
    "https://www.domstol.se/svea-hovratt/"
    "svea-hovratts-hyresrattsliga-avgoranden/"
)
HTTP_HEADERS = {
    "User-Agent": "Student project; contact: simoe@chalmers.se"
}

OUTPUT_DIR = Path("data/raw/cases")
OUTPUT_DIR.mkdir(exist_ok=True)

def get_case_links() -> list[str]:
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")

    driver = webdriver.Chrome(options=options)
    wait = WebDriverWait(driver, 15)

    try:
        driver.get(LIST_URL)

        result_selector = "a.search-result-item__title__title"

        wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, result_selector)
            )
        )

        failed_attempts = 0

        while True:
            results = driver.find_elements(
                By.CSS_SELECTOR,
                result_selector,
            )
            previous_count = len(results)

            print(f"Currently loaded: {previous_count}")

            try:
                button = WebDriverWait(driver, 5).until(
                    EC.element_to_be_clickable(
                        (By.XPATH, "//button[@title='Visa mer']")
                    )
                )
            except TimeoutException:
                # The button has disappeared: all cases are loaded.
                break

            driver.execute_script(
                "arguments[0].scrollIntoView({block: 'center'});",
                button,
            )

            # Give React time to finish updating the previous batch.
            time.sleep(0.5)

            driver.execute_script(
                "arguments[0].click();",
                button,
            )

            try:
                wait.until(
                    lambda d: len(
                        d.find_elements(
                            By.CSS_SELECTOR,
                            result_selector,
                        )
                    ) > previous_count
                )

                failed_attempts = 0

                # Avoid clicking again before the site has finished
                # processing the previous click.
                time.sleep(1)

            except TimeoutException:
                failed_attempts += 1
                print(
                    f"No new results loaded "
                    f"(attempt {failed_attempts}/3)"
                )

                # Do not stop after only one ignored click.
                if failed_attempts >= 3:
                    print("Stopping after three failed attempts.")
                    break

        elements = driver.find_elements(
            By.CSS_SELECTOR,
            result_selector,
        )

        urls = [
            element.get_attribute("href")
            for element in elements
            if element.get_attribute("href")
        ]

        return list(dict.fromkeys(urls))

    finally:
        driver.quit()


def download_pdf(case_url: str, session: requests.Session) -> None:
    response = session.get(case_url, timeout=30)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")

    pdf_link = soup.find(
        "a",
        href=re.compile(r"\.pdf(?:\?.*)?$", re.IGNORECASE),
    )

    if pdf_link is None:
        print(f"No PDF found: {case_url}")
        return

    pdf_url = urljoin(case_url, pdf_link["href"])

    heading = soup.find("h1")
    if heading:
        case_number = heading.get_text(" ", strip=True)
        case_number = case_number.removeprefix("Mål:").strip()
    else:
        case_number = pdf_url.rsplit("/", 1)[-1].removesuffix(".pdf")

    filename = re.sub(r"[^\w.-]+", "_", case_number) + ".pdf"
    destination = OUTPUT_DIR / filename

    if destination.exists():
        print(f"Already downloaded: {destination.name}")
        return

    pdf_response = session.get(pdf_url, timeout=60)
    pdf_response.raise_for_status()

    destination.write_bytes(pdf_response.content)
    print(f"Downloaded: {destination.name}")

def main() -> None:
    case_links = get_case_links()
    print(f"Found {len(case_links)} case pages")
    
    print(case_links)

    session = requests.Session()
    session.headers["User-Agent"] = (
        HTTP_HEADERS["User-Agent"]
    )

    for number, case_url in enumerate(case_links, start=1):
        print(f"[{number}/{len(case_links)}] {case_url}")

        try:
            download_pdf(case_url, session)
        except requests.RequestException as error:
            print(f"Download failed: {error}")

        time.sleep(0.5)

    
if __name__ == "__main__":
    main()
