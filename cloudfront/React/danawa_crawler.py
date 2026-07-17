"""
다나와 노트북 목록 크롤러
https://prod.danawa.com/list/?cate=112758 에서 노트북 30개의
상품명, 회사명, 이미지, 금액, 스펙(인치/무게/화면/CPU/그래픽/램)을 수집한다.

- Playwright: JS로 렌더링되는 상품 목록을 로드
- BeautifulSoup: 렌더링된 HTML을 파싱
- 상품 항목별 수집 후 1초 sleep으로 과도한 요청을 방지
"""

import csv
import re
import time
from pathlib import Path

import requests
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

URL = "https://prod.danawa.com/list/?cate=112758"
TARGET_COUNT = 30

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
IMAGE_DIR = DATA_DIR / "images"
CSV_PATH = DATA_DIR / "laptops.csv"

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"
)

SPEC_LABEL_PATTERN = re.compile(r"\[(.*?)\]\s*(.*?)(?=/\[|$)", re.DOTALL)
INCH_PATTERN = re.compile(r"(\d+(?:\.\d+)?인치)")
WEIGHT_PATTERN = re.compile(r"(\d+(?:\.\d+)?kg)")
RAM_PATTERN = re.compile(r"(\d+GB)")


def fetch_rendered_html() -> str:
    """Playwright로 상품 목록이 렌더링된 페이지의 HTML을 가져온다."""
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(user_agent=USER_AGENT)
        page.goto(URL, wait_until="networkidle", timeout=60000)
        page.wait_for_selector("div.main_prodlist li.prod_item", timeout=20000)
        html = page.content()
        browser.close()
        return html


def clean_text(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def parse_specs(spec_full_text: str, spec_short_text: str) -> dict:
    """스펙 텍스트에서 인치/무게/화면/CPU/그래픽/램을 추출한다."""
    labeled = {label.strip(): clean_text(value) for label, value in SPEC_LABEL_PATTERN.findall(spec_full_text)}

    screen = labeled.get("화면", "")
    cpu = labeled.get("CPU", "")
    graphics = labeled.get("그래픽", "")
    composition = labeled.get("구성", "")

    inch_match = INCH_PATTERN.search(spec_short_text)
    weight_match = WEIGHT_PATTERN.search(spec_short_text)
    ram_match = RAM_PATTERN.search(composition) or RAM_PATTERN.search(spec_short_text)

    return {
        "인치": inch_match.group(1) if inch_match else "",
        "무게": weight_match.group(1) if weight_match else "",
        "화면": screen,
        "CPU": cpu,
        "그래픽": graphics,
        "램": ram_match.group(1) if ram_match else "",
    }


def download_image(url: str, product_code: str) -> str:
    """이미지를 data/images 폴더에 저장하고 상대 경로를 반환한다."""
    ext = Path(url.split("?")[0]).suffix or ".jpg"
    filename = f"{product_code}{ext}"
    dest = IMAGE_DIR / filename

    try:
        resp = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=15)
        resp.raise_for_status()
        dest.write_bytes(resp.content)
        return f"images/{filename}"
    except requests.RequestException as exc:
        print(f"  [경고] 이미지 다운로드 실패 ({product_code}): {exc}")
        return ""


def parse_products(html: str) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    items = soup.select("div.main_prodlist ul.product_list > li.prod_item")

    results = []
    for item in items[:TARGET_COUNT]:
        product_id = item.get("id", "")
        product_code = product_id.replace("productItem", "") or f"item{len(results)+1}"

        name_tag = item.select_one("p.prod_name > a")
        if not name_tag:
            continue
        full_name = clean_text(name_tag.get_text())
        company = full_name.split(" ")[0] if full_name else ""

        img_tag = item.select_one("div.thumb_image img")
        img_url = ""
        if img_tag:
            img_url = img_tag.get("data-original") or img_tag.get("src", "")
        if img_url.startswith("//"):
            img_url = "https:" + img_url

        price_tag = item.select_one("p.price_sect strong")
        price = clean_text(price_tag.get_text()) + "원" if price_tag else ""

        spec_short_tag = item.select_one('div.spec-box[data-simple-description-open-area="N"] div.spec_list')
        spec_full_tag = item.select_one('div.spec-box[data-simple-description-open-area="Y"] div.spec_list')
        spec_short_text = clean_text(spec_short_tag.get_text(separator="")) if spec_short_tag else ""
        spec_full_text = clean_text(spec_full_tag.get_text(separator="")) if spec_full_tag else spec_short_text

        specs = parse_specs(spec_full_text, spec_short_text)

        print(f"[{len(results)+1}/{TARGET_COUNT}] {full_name}")
        image_path = download_image(img_url, product_code) if img_url else ""

        results.append(
            {
                "상품명": full_name,
                "회사명": company,
                "이미지": image_path,
                "금액": price,
                "인치": specs["인치"],
                "무게": specs["무게"],
                "화면": specs["화면"],
                "CPU": specs["CPU"],
                "그래픽": specs["그래픽"],
                "램": specs["램"],
            }
        )

        time.sleep(1)  # 항목별 수집 후 1초 대기 (사이트 차단 방지)

    return results


def save_csv(rows: list[dict]) -> None:
    fieldnames = ["상품명", "회사명", "이미지", "금액", "인치", "무게", "화면", "CPU", "그래픽", "램"]
    with CSV_PATH.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    DATA_DIR.mkdir(exist_ok=True)
    IMAGE_DIR.mkdir(exist_ok=True)

    print("페이지 로딩 중...")
    html = fetch_rendered_html()

    print("상품 정보 파싱 및 수집 중...")
    rows = parse_products(html)

    save_csv(rows)
    print(f"\n완료: {len(rows)}개 상품을 {CSV_PATH} 에 저장했습니다.")
    print(f"이미지는 {IMAGE_DIR} 에 저장되었습니다.")


if __name__ == "__main__":
    main()
