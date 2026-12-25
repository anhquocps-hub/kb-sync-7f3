import scraper

ARTICLE = {
    "id": 1,
    "title": "Demo",
    "html_url": "https://support.optisigns.com/hc/en-us/articles/1-Demo",
    "body": (
        "<script>bad()</script><h2>Setup</h2>"
        '<p>See <a href="/hc/en-us/articles/2">this</a></p>'
        "<pre><code>## not a heading\nx = 1</code></pre>"
        "<h3>Details</h3>"
        "<table><tr><th></th></tr><tr><td>NOTE</td></tr><tr><td>Be careful</td></tr></table>"
        "<table><tr><th>Plan</th><th>Price</th></tr><tr><td>Pro</td><td>10</td></tr></table>"
        '<video src="https://example.com/v.mp4" title="Demo video"></video>'
    ),
}


def test_slug():
    assert scraper.make_slug(ARTICLE) == "1-Demo"


def test_keeps_headings_links_and_code():
    text = scraper.to_markdown(ARTICLE)
    assert "## Setup" in text
    assert "[this](/hc/en-us/articles/2)" in text
    assert "```\n## not a heading\nx = 1\n```" in text


def test_removes_scripts():
    assert "bad()" not in scraper.to_markdown(ARTICLE)


def test_callout_becomes_quote_but_real_table_stays():
    text = scraper.to_markdown(ARTICLE)
    assert "> NOTE" in text
    assert "> Be careful" in text
    assert "| Pro | 10 |" in text


def test_video_becomes_link():
    assert "[Demo video](https://example.com/v.mp4)" in scraper.to_markdown(ARTICLE)


def test_url_under_title_h2_and_h3():
    # Dòng "## not a heading" trong khối code không được tính
    assert scraper.to_markdown(ARTICLE).count("Article URL:") == 3
