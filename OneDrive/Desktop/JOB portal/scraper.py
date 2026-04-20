# scraper.py

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup
import time

def scrape_naukri(keyword, location="Chennai", max_pages=5):
    jobs = []
    options = Options()
    options.add_argument("--headless")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1920,1080")
    options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                         "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36")

    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

    for page in range(1, max_pages + 1):
        url = f"https://www.naukri.com/{keyword.replace(' ', '-')}-jobs-in-{location.replace(' ', '-')}"
        if page > 1:
            url += f"-{page}"
        
        driver.get(url)
        time.sleep(4)
        soup = BeautifulSoup(driver.page_source, "html.parser")

        listings = soup.find_all("div", class_="srp-jobtuple-wrapper")
        if not listings:
            break

        for job_elem in listings:
            title_elem = job_elem.find("a", class_="title")
            company_elem = job_elem.find("a", class_="comp-name")

            if not title_elem or not company_elem:
                continue

            job_url = title_elem["href"]
            title = title_elem.get_text(strip=True)
            company = company_elem.get_text(strip=True)
            salary_elem = job_elem.find("span", class_="sal-wrap")
            salary = salary_elem.get_text(strip=True) if salary_elem else "Not Disclosed"
            location_elem = job_elem.find("span", class_="loc-wrap")
            location_text = location_elem.get_text(strip=True) if location_elem else "Not Disclosed"

            jobs.append({
                "title": title,
                "company": company,
                "location": location_text,
                "salary": salary,
                "url": job_url,
                "source": "Naukri"
            })

        time.sleep(2)
    driver.quit()
    return jobs


def scrape_linkedin(keyword, location="Chennai", max_pages=3):
    jobs = []
    options = Options()
    options.add_argument("--headless")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1920,1080")
    options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                         "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36")

    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

    url = f"https://www.linkedin.com/jobs/search/?keywords={keyword.replace(' ', '%20')}&location={location.replace(' ', '%20')}"
    driver.get(url)
    time.sleep(4)

    for _ in range(max_pages):
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(3)

    soup = BeautifulSoup(driver.page_source, "html.parser")
    cards = soup.select("ul.jobs-search__results-list li")

    for card in cards[:20]:
        title_elem = card.find("h3")
        company_elem = card.find("h4")
        loc_elem = card.find("span", class_="job-result-card__location")
        link_elem = card.find("a", href=True)

        if not (title_elem and company_elem and link_elem):
            continue

        jobs.append({
            "title": title_elem.get_text(strip=True),
            "company": company_elem.get_text(strip=True),
            "location": loc_elem.get_text(strip=True) if loc_elem else "Not Specified",
            "salary": "Not Specified",
            "url": link_elem["href"],
            "source": "LinkedIn"
        })

    driver.quit()
    return jobs