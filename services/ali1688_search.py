
import re
import time
from pathlib import Path
from urllib.parse import urlencode, urljoin

from playwright.sync_api import (
    sync_playwright,
    TimeoutError as PlaywrightTimeoutError,
)

BASE_URL = "https://s.1688.com"
SEARCH_URL = "https://s.1688.com/selloffer/offer_search.htm"
PROFILE_DIR = Path(__file__).resolve().parent.parent / "1688_chrome_profile"
MAX_RESULTS = 10


def build_search_url(search_query):
    """Build a 1688 search URL using UTF-8 Chinese keywords."""
    params = {"keywords": search_query, "charset": "utf8"}
    return SEARCH_URL + "?" + urlencode(params, encoding="utf-8")


def open_1688_search(search_query):
    """Optional helper to open a search in the default browser."""
    import webbrowser

    search_url = build_search_url(search_query)
    print("\nOpening 1688 search...")
    print(search_url)
    webbrowser.open(search_url)
    return search_url


def normalize_text(text):
    """Normalize whitespace into single spaces."""
    if not text:
        return ""
    return re.sub(r"\s+", " ", str(text)).strip()


def clean_offer_url(url):
    """Return a canonical 1688 offer URL without tracking parameters."""
    if not url:
        return ""

    absolute = urljoin(BASE_URL, url)
    match = re.search(r"/offer/(\d+)", absolute)

    if not match:
        return absolute

    offer_id = match.group(1)
    return f"https://detail.1688.com/offer/{offer_id}.html"


def extract_price(text):
    """
    Extract prices like ¥52, ¥29.96, ¥ 29 .96 or ￥1,299.00.
    Returns a normalized string, e.g. ¥29.96.
    """
    if not text:
        return ""

    text = str(text)

    match = re.search(
        r"[¥￥]\s*([\d,]+(?:\s*\.\s*\d{1,2})?)",
        text
    )

    if not match:
        return ""

    value = match.group(1).replace(",", "").replace(" ", "")

    if "." in value:
        whole, decimal = value.split(".", 1)
        value = f"{whole}.{decimal}"

    return "¥" + value


def clean_title(title, card_text=""):
    """Clean title text and remove promotional text."""
    title = normalize_text(title)

    if not title:
        return ""

    title = re.split(
        r"[¥￥]\s*\d",
        title,
        maxsplit=1
    )[0].strip()

    promo_patterns = [
        r"\s*分享再减.*$",
        r"\s*首单减.*$",
        r"\s*元宝可抵.*$",
        r"\s*全网\d+.*$",
        r"\s*\d+\+件.*$",
        r"\s*退货包运费.*$",
        r"\s*先采后付.*$",
        r"\s*回头率\d+%.*$",
        r"\s*7天无理由.*$",
    ]

    for pattern in promo_patterns:
        title = re.sub(
            pattern,
            "",
            title,
            flags=re.IGNORECASE
        ).strip()

    if len(title) > 180 and card_text:
        lines = [
            normalize_text(x)
            for x in card_text.splitlines()
        ]

        lines = [
            x for x in lines
            if x and not extract_price(x)
        ]

        for line in lines:
            if len(line) >= 8 and not is_supplier_line(line):
                title = line
                break

    return title[:300].strip()


def is_supplier_line(line):
    """Identify likely Chinese supplier/company-name lines."""
    line = normalize_text(line)

    suffixes = (
        "有限公司",
        "制鞋厂",
        "鞋业厂",
        "鞋厂",
        "贸易商行",
        "商行",
        "经营部",
        "服装店",
        "电子商务有限公司",
        "贸易公司",
    )

    return any(suffix in line for suffix in suffixes)


def extract_supplier(card_text):
    """
    Extract supplier from original multiline card text.
    Preserve line breaks; do not normalize the whole card first.
    """
    if not card_text:
        return ""

    lines = [
        normalize_text(line)
        for line in str(card_text).splitlines()
    ]

    lines = [line for line in lines if line]

    for line in lines:
        if is_supplier_line(line) and len(line) <= 100:
            if extract_price(line):
                continue

            return line

    text = normalize_text(card_text)

    pattern = (
        r"[\u4e00-\u9fffA-Za-z0-9（）()·\-]{2,}"
        r"(?:电子商务有限公司|有限公司|制鞋厂|鞋业厂|鞋厂|"
        r"贸易商行|商行|经营部|服装店|贸易公司)"
    )

    match = re.search(pattern, text)

    return match.group(0).strip() if match else ""


def is_valid_product(product):
    """Reject navigation links and incomplete product records."""
    url = product.get("url", "")
    title = normalize_text(product.get("title", ""))
    price = product.get("price", "")

    if not re.search(r"/offer/\d+", url):
        return False

    if not title or not price:
        return False

    invalid_titles = {
        "find goods",
        "industrial products",
        "找货",
        "工业品",
        "首页",
        "搜索",
    }

    if title.lower() in invalid_titles:
        return False

    return True


def extract_product_from_link(link):
    """
    Extract one product from a 1688 offer link.
    Returns a dictionary or None.
    """
    try:
        href = link.get_attribute("href")

        if not href or not re.search(r"/offer/\d+", href):
            return None

        href = clean_offer_url(href)

        card_data = link.evaluate(
            """
            (anchor) => {
                let current = anchor;
                let best = anchor.parentElement || anchor;
                let bestScore = -1;

                for (let i = 0; i < 10 && current; i++) {
                    const text = current.innerText || "";
                    const imgs = current.querySelectorAll("img");
                    const hasPrice = /[¥￥]\\s*[\\d]/.test(text);

                    const score =
                        (imgs.length ? 2 : 0) +
                        (hasPrice ? 3 : 0) +
                        (text.length > 15 && text.length < 1800 ? 1 : 0);

                    if (score > bestScore) {
                        bestScore = score;
                        best = current;
                    }

                    if (
                        imgs.length > 0 &&
                        hasPrice &&
                        text.length < 1800
                    ) {
                        best = current;
                        break;
                    }

                    current = current.parentElement;
                }

                const image = best.querySelector("img");

                const imageUrl = image
                    ? (
                        image.getAttribute("src") ||
                        image.getAttribute("data-src") ||
                        image.getAttribute("data-lazy-src") ||
                        image.getAttribute("data-original") ||
                        image.getAttribute("data-ks-lazyload") ||
                        ""
                    )
                    : "";

                return {
                    anchorTitle: anchor.getAttribute("title") || "",
                    anchorText: anchor.innerText || "",
                    imageAlt: image ? (image.getAttribute("alt") || "") : "",
                    cardText: best.innerText || "",
                    image: imageUrl
                };
            }
            """
        )

        raw_card_text = card_data.get("cardText", "")
        card_text = normalize_text(raw_card_text)

        price = extract_price(card_text)

        if not price:
            price = extract_price(
                card_data.get("anchorText", "")
            )

        title_candidates = [
            card_data.get("anchorTitle", ""),
            card_data.get("anchorText", ""),
            card_data.get("imageAlt", ""),
        ]

        title = ""

        for candidate in title_candidates:
            candidate = clean_title(
                candidate,
                raw_card_text
            )

            if candidate and not is_supplier_line(candidate):
                if len(candidate) <= 180:
                    title = candidate
                    break

        if not title:
            lines = [
                normalize_text(x)
                for x in raw_card_text.splitlines()
            ]

            for line in lines:
                if (
                    len(line) >= 8
                    and len(line) <= 180
                    and not extract_price(line)
                    and not is_supplier_line(line)
                ):
                    title = clean_title(
                        line,
                        raw_card_text
                    )

                    if title:
                        break

        supplier = extract_supplier(raw_card_text)

        image = card_data.get("image", "")

        if image:
            image = urljoin(BASE_URL, image)

        if image.startswith("data:") or "placeholder" in image.lower():
            image = ""

        product = {
            "title": title,
            "price": price,
            "supplier": supplier,
            "image": image,
            "url": href,
        }

        if not is_valid_product(product):
            return None

        return product

    except Exception as error:
        print(f"Could not extract product: {error}")
        return None


def collect_1688_results(
    search_query,
    max_results=MAX_RESULTS
):
    """
    Search 1688 and collect product listings with persistent Chrome login.

    This function opens the 1688 search page itself.
    Do not call open_1688_search() separately in main.py.
    """
    if not search_query or not normalize_text(search_query):
        raise ValueError("search_query cannot be empty")

    max_results = max(1, int(max_results))

    search_url = build_search_url(search_query)

    products = []
    seen_urls = set()

    print("\nCollecting 1688 product results...")

    PROFILE_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    with sync_playwright() as playwright:
        context = playwright.chromium.launch_persistent_context(
            user_data_dir=str(PROFILE_DIR),
            headless=False,
            viewport={
                "width": 1440,
                "height": 900,
            },
            locale="zh-CN",
            args=[
                "--disable-blink-features=AutomationControlled",
            ],
        )

        if context.pages:
            page = context.pages[0]
        else:
            page = context.new_page()

        page.set_default_timeout(15000)

        print("\nOpening Chrome with persistent profile...")
        print("Opening 1688 search page...")

        try:
            page.goto(
                search_url,
                wait_until="commit",
                timeout=90000,
            )

            print("Navigation started successfully.")

        except PlaywrightTimeoutError:
            print(
                "Navigation timed out; "
                "continuing with current page."
            )

        time.sleep(5)

        # Handle login redirect.
        if (
            "login.taobao.com" in page.url
            or "login.1688.com" in page.url
        ):
            print("\n1688 login required.")
            print("Log in manually in the opened Chrome window.")

            input(
                "After login, press Enter in this terminal..."
            )

            try:
                page.goto(
                    search_url,
                    wait_until="commit",
                    timeout=90000,
                )

            except PlaywrightTimeoutError:
                print("Search navigation timed out; continuing.")

            time.sleep(8)

        # Handle CAPTCHA manually.
        try:
            page_title = page.title()
        except Exception:
            page_title = ""

        if (
            "punish" in page.url.lower()
            or "captcha" in page_title.lower()
        ):
            print("\nCAPTCHA verification detected.")
            print("Complete verification manually in Chrome.")

            input(
                "After verification, press Enter..."
            )

            try:
                page.goto(
                    search_url,
                    wait_until="commit",
                    timeout=90000,
                )

            except PlaywrightTimeoutError:
                print("Navigation timed out; continuing.")

            time.sleep(8)

        print("\nWaiting for product links...")

        try:
            page.wait_for_selector(
                "a[href*='/offer/']",
                timeout=30000,
            )

        except PlaywrightTimeoutError:
            print(
                "Product links did not appear immediately."
            )

        # Scroll to trigger lazy loading.
        for _ in range(5):
            page.mouse.wheel(0, 1000)
            time.sleep(2)

        print("\n===== PAGE DEBUG =====")
        print("Current URL:", page.url)

        try:
            print("Page title:", page.title())
        except Exception:
            pass

        # Save debug screenshot.
        try:
            page.screenshot(
                path="1688_debug.png",
                full_page=True,
                timeout=30000,
            )

            print("Screenshot saved: 1688_debug.png")

        except Exception as error:
            print("Screenshot error:", error)

        # Save HTML for debugging.
        try:
            with open(
                "1688_debug.html",
                "w",
                encoding="utf-8"
            ) as file:
                file.write(page.content())

            print("HTML saved: 1688_debug.html")

        except Exception as error:
            print("HTML save error:", error)

        try:
            page_text = page.locator("body").inner_text(
                timeout=10000
            )

            print("\n===== PAGE TEXT PREVIEW =====")
            print(page_text[:3000])

        except Exception:
            pass

        links = page.locator(
            "a[href*='/offer/']"
        )

        link_count = links.count()

        print("\nProduct links found:", link_count)
        print("\nExtracting product information...")

        for index in range(link_count):
            if len(products) >= max_results:
                break

            link = links.nth(index)

            try:
                raw_href = link.get_attribute("href")

                if not raw_href:
                    continue

                canonical_url = clean_offer_url(raw_href)

                if not canonical_url or canonical_url in seen_urls:
                    continue

                product = extract_product_from_link(link)

                if not product:
                    continue

                if product["url"] in seen_urls:
                    continue

                seen_urls.add(product["url"])
                products.append(product)

                print(f"\nProduct {len(products)}")
                print("Title:", product["title"])
                print("Price:", product["price"])
                print("Supplier:", product["supplier"])
                print("Image:", product["image"])
                print("URL:", product["url"])

            except Exception as error:
                print(
                    f"Could not extract product "
                    f"{index + 1}: {error}"
                )

        print("\n===== PRODUCT COLLECTION COMPLETE =====")
        print("Products collected:", len(products))

        print(
            "\nChrome will remain open for inspection."
        )

        return products


