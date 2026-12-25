"""Lấy bài viết từ Zendesk API và chuyển thành Markdown sạch."""
import re

import requests
from bs4 import BeautifulSoup
from markdownify import markdownify

API_URL = "https://support.optisigns.com/api/v2/help_center/en-us/articles.json?per_page=100"


def fetch_articles(limit=0):
    """Lấy tất cả bài qua từng trang. limit=0 nghĩa là không giới hạn."""
    articles, url = [], API_URL
    while url:
        res = requests.get(url, timeout=30)
        res.raise_for_status()
        data = res.json()
        articles.extend(a for a in data["articles"] if a.get("body") and not a.get("draft"))
        url = data["next_page"]

    if limit:
        # Ưu tiên bài về YouTube để trả lời được câu hỏi mẫu, còn lại xếp theo id cho ổn định
        articles.sort(key=lambda a: ("youtube" not in a["title"].lower(), a["id"]))
        articles = articles[:limit]
    return articles


def make_slug(article):
    """.../articles/123-How-to-X -> 123-How-to-X"""
    slug = article["html_url"].rstrip("/").split("/")[-1]
    return re.sub(r"[^A-Za-z0-9_-]+", "-", slug)[:120]


def clean_html(html):
    soup = BeautifulSoup(html, "html.parser")

    for tag in soup(["script", "style", "nav", "form"]):
        tag.decompose()

    # Video nhúng: giữ lại đường link thay vì mất hẳn
    for frame in soup(["iframe", "video"]):
        src = frame.get("src")
        if src:
            link = soup.new_tag("a", href=src)
            link.string = frame.get("title") or "Video"
            frame.replace_with(link)
        else:
            frame.decompose()

    # Khung TIP/NOTE được làm bằng bảng 1 cột: đổi thành trích dẫn (>)
    for table in soup("table"):
        rows = [row(["td", "th"]) for row in table("tr")]
        if rows and all(len(cells) <= 1 for cells in rows) and not table.find("table"):
            quote = soup.new_tag("blockquote")
            for cells in rows:
                if cells and (cells[0].get_text(strip=True) or cells[0].find("img")):
                    cell = cells[0].extract()
                    cell.name = "div"
                    quote.append(cell)
            table.replace_with(quote)

    # Link rỗng không hiển thị gì trên web
    for link in soup("a", href=True):
        if not link.get_text(strip=True) and not link.find("img"):
            link.unwrap()

    # <strong>a</strong><strong>b</strong> sẽ thành **a****b**: gộp lại
    for bold in soup(["strong", "b"]):
        while bold.next_sibling is not None and bold.next_sibling.name in ("strong", "b"):
            other = bold.next_sibling.extract()
            for child in list(other.contents):
                bold.append(child)

    # H1 dành cho tiêu đề bài, nên H1 trong thân bài hạ xuống H2
    for heading in soup("h1"):
        heading.name = "h2"

    # Heading rỗng chỉ gây rác
    for heading in soup(["h1", "h2", "h3", "h4", "h5", "h6"]):
        if not heading.get_text(strip=True) and not heading.find("img"):
            heading.decompose()

    return str(soup)


def to_markdown(article):
    url_line = f"Article URL: {article['html_url']}"
    body = markdownify(clean_html(article["body"]), heading_style="ATX", bullets="-")
    body = body.replace("\xa0", " ")

    # Lặp lại link dưới mỗi heading cấp 2 và 3, để đoạn nào được tìm thấy cũng có nguồn
    lines, in_code = [], False
    for line in body.splitlines():
        if line.startswith("```"):
            in_code = not in_code
        lines.append(line if in_code else line.rstrip())
        if line.startswith(("## ", "### ")) and not in_code:
            lines += ["", url_line, ""]

    text = f"# {article['title']}\n\n{url_line}\n\n" + "\n".join(lines)
    return re.sub(r"\n{3,}", "\n\n", text).strip() + "\n"


if __name__ == "__main__":
    items = fetch_articles()
    print("Tổng số bài:", len(items))
    for item in items:
        if "youtube" in item["title"].lower():
            print("-", item["title"])
