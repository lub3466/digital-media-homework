# -*- coding: utf-8 -*-
"""
crawler.py — 合规抓取 books.toscrape.com（书名/价格/星级/链接）→ items.csv

自律参数：自定义 UA、超时、退避重试、翻页去重、访问间隔。
目标站 robots.txt 返回 404（未声明规则），按协议惯例按"允许"处理，
但保持自律：限速 1s/请求、只抓前 3 页、仅记录公开字段。
"""
import csv
import time
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

BASE = "http://books.toscrape.com/"
ROBOTS = BASE + "robots.txt"
UA = "EDU-Crawler/1.0 (course-lab; lwb806@qq.com)"   # 仅 ASCII：HTTP 头不支持非 latin-1
TIMEOUT = 10
MAX_PAGES = 3
DELAY = 1.0
MAX_RETRIES = 3
FIELDS = ["title", "price", "rating", "url"]


def fetch(session, url):
    """带超时与退避重试的 GET。"""
    last = None
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            r = session.get(url, timeout=TIMEOUT)
            r.raise_for_status()
            r.encoding = "utf-8"          # 站点未声明 charset，强制按 UTF-8 解码，避免 £ 变 Â£
            return r
        except requests.RequestException as e:
            last = e
            time.sleep(attempt * 0.5)
    raise last


def check_robots(session):
    r = session.get(ROBOTS, timeout=TIMEOUT)
    if r.status_code == 404:
        return "robots.txt 返回 404（站点未声明规则）→ 按协议惯例允许，但自律限速"
    return f"robots.txt 状态 {r.status_code}"


def parse_items(html, base_url):
    soup = BeautifulSoup(html, "html.parser")
    out = []
    for pod in soup.select("article.product_pod"):
        a = pod.select_one("h3 a")
        if not a:
            continue
        title = (a.get("title") or "").strip()
        href = (a.get("href") or "").strip()
        price_el = pod.select_one("p.price_color")
        price = price_el.get_text(strip=True) if price_el else ""
        rating_el = pod.select_one("p.star-rating")
        rating = ""
        if rating_el:
            rating = next((c for c in rating_el.get("class", []) if c != "star-rating"), "")
        if title and href:
            out.append({"title": title, "url": urljoin(base_url, href),
                        "price": price, "rating": rating})
    return out


def main():
    session = requests.Session()
    session.headers["User-Agent"] = UA

    print("robots:", check_robots(session))

    seen, rows = set(), []
    url = BASE + "index.html"
    for page in range(1, MAX_PAGES + 1):
        r = fetch(session, url)
        items = parse_items(r.text, url)
        added = 0
        for it in items:
            if it["url"] not in seen:
                seen.add(it["url"])
                rows.append(it)
                added += 1
        print(f"第 {page} 页: HTTP {r.status_code} / {len(r.content)} 字节 / 新增 {added} 条 / 累计 {len(rows)} 条")

        soup = BeautifulSoup(r.text, "html.parser")
        nxt = soup.select_one("li.next a")
        if not nxt:
            print("已到末页，停止翻页")
            break
        url = urljoin(url, nxt["href"])   # 相对链接按当前页解析，避免 catalogue/catalogue 重复
        time.sleep(DELAY)

    with open("items.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)

    print(f"已写入 items.csv：{len(rows)} 条无重复记录（表头 + {len(rows)} 行）")
    for it in rows[:5]:
        print(f"  - {it['title']}  |  {it['price']}  |  {it['rating']}")


if __name__ == "__main__":
    main()
