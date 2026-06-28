import html as html_lib
import re
import time
import math
from datetime import datetime, timezone
from urllib.parse import quote_plus, urlparse

import feedparser
import requests
import streamlit as st
from streamlit.components.v1 import html as components_html


# ============================================================
# Portfolio configuration
# ============================================================
COMPANIES = {
    "Siemens Healthineers": {
        "tickers": ["SHL.DE"],
        "company_queries": [
            '"Siemens Healthineers"',
            '"Siemens Healthineers" OR Varian',
        ],
        "sector_queries": [
            '"medical imaging" OR radiotherapy OR diagnostics OR "healthcare equipment"',
            '"medical devices" OR "hospital spending"',
        ],
        "direct_terms": ["siemens healthineers", "varian"],
        "sector_terms": ["medical imaging", "radiotherapy", "diagnostics", "healthcare equipment", "medical devices", "hospital spending"],
    },
    "ANTA Sports": {
        "tickers": ["2020.HK"],
        "company_queries": [
            '"ANTA Sports" OR "Anta Sports Products"',
            '"FILA China" OR "Amer Sports" OR Salomon',
        ],
        "sector_queries": [
            '"China retail sales" OR "Chinese consumer" OR sportswear',
            '"athletic apparel" OR "China consumer demand"',
        ],
        "direct_terms": ["anta sports", "anta sports products", "fila china", "amer sports", "salomon", "arc'teryx"],
        "sector_terms": ["china retail sales", "chinese consumer", "consumer demand", "sportswear", "athletic apparel", "china retail"],
    },
    "Tomra": {
        "tickers": ["TOM.OL"],
        "company_queries": [
            '"Tomra Systems" OR "Tomra"',
            '"Tomra Systems ASA"',
        ],
        "sector_queries": [
            '"deposit return" OR "reverse vending" OR "recycling regulation"',
            '"waste sorting" OR "circular economy" OR "bottle recycling"',
        ],
        "direct_terms": ["tomra", "tomra systems", "tomra systems asa"],
        "sector_terms": ["deposit return", "reverse vending", "recycling regulation", "waste sorting", "circular economy", "bottle recycling"],
    },
    "Verbund": {
        "tickers": ["VER.VI"],
        "company_queries": [
            '"Verbund AG" OR "Verbund" electricity',
            '"Verbund" hydropower OR "Verbund" Austria',
        ],
        "sector_queries": [
            '"European power prices" OR "Austrian electricity" OR hydropower',
            '"electricity prices" OR "energy regulation" OR "renewable power"',
        ],
        "direct_terms": ["verbund ag", "verbund"],
        "sector_terms": ["european power prices", "austrian electricity", "hydropower", "electricity prices", "energy regulation", "renewable power"],
    },
}

SOURCE_MAPS = {
    "Strict finance sources": {
        "reuters.com": "Reuters",
        "bloomberg.com": "Bloomberg",
        "ft.com": "Financial Times",
        "wsj.com": "Wall Street Journal",
        "cnbc.com": "CNBC",
        "marketwatch.com": "MarketWatch",
        "morningstar.com": "Morningstar",
        "barrons.com": "Barron's",
    },
    "Balanced sources": {
        "reuters.com": "Reuters",
        "bloomberg.com": "Bloomberg",
        "ft.com": "Financial Times",
        "wsj.com": "Wall Street Journal",
        "cnbc.com": "CNBC",
        "marketwatch.com": "MarketWatch",
        "morningstar.com": "Morningstar",
        "barrons.com": "Barron's",
        "apnews.com": "Associated Press",
        "bbc.com": "BBC",
        "bbc.co.uk": "BBC",
        "dw.com": "Deutsche Welle",
        "euronews.com": "Euronews",
        "scmp.com": "South China Morning Post",
        "nikkei.com": "Nikkei Asia",
        "caixinglobal.com": "Caixin Global",
        "finance.yahoo.com": "Yahoo Finance",
        "investing.com": "Investing.com",
        "marketscreener.com": "MarketScreener",
        "nasdaq.com": "Nasdaq",
        "globenewswire.com": "GlobeNewswire",
        "businesswire.com": "Business Wire",
        "prnewswire.com": "PR Newswire",
    },
    "Broad coverage": {
        "reuters.com": "Reuters",
        "bloomberg.com": "Bloomberg",
        "ft.com": "Financial Times",
        "wsj.com": "Wall Street Journal",
        "cnbc.com": "CNBC",
        "marketwatch.com": "MarketWatch",
        "morningstar.com": "Morningstar",
        "barrons.com": "Barron's",
        "apnews.com": "Associated Press",
        "bbc.com": "BBC",
        "bbc.co.uk": "BBC",
        "dw.com": "Deutsche Welle",
        "euronews.com": "Euronews",
        "scmp.com": "South China Morning Post",
        "nikkei.com": "Nikkei Asia",
        "caixinglobal.com": "Caixin Global",
        "finance.yahoo.com": "Yahoo Finance",
        "investing.com": "Investing.com",
        "marketscreener.com": "MarketScreener",
        "nasdaq.com": "Nasdaq",
        "globenewswire.com": "GlobeNewswire",
        "businesswire.com": "Business Wire",
        "prnewswire.com": "PR Newswire",
        "seekingalpha.com": "Seeking Alpha",
        "stocktitan.net": "StockTitan",
        "finanznachrichten.de": "FinanzNachrichten",
        "zacks.com": "Zacks",
        "fool.com": "Motley Fool",
        "tipranks.com": "TipRanks",
        "thestreet.com": "TheStreet",
        "google.com": "Google News",
    },
}

EVENT_TERMS = [
    "earnings", "results", "profit", "revenue", "sales", "margin", "guidance", "outlook",
    "forecast", "shares", "stock", "dividend", "acquisition", "merger", "deal", "contract",
    "regulation", "tariff", "lawsuit", "ceo", "cfo", "upgrade", "downgrade", "analyst",
    "market", "demand", "prices", "growth", "costs", "investment", "warning",
]

EXCLUDE_TERMS = [
    "job", "jobs", "career", "careers", "hiring", "coupon", "discount", "promo",
    "advertisement", "sponsored", "celebrity", "football match", "basketball game",
]

RECENCY_OPTIONS = {
    "Last 1 day": "1d",
    "Last 3 days": "3d",
    "Last 1 week": "7d",
    "Last 2 weeks": "14d",
    "Last 1 month": "30d",
    "Last 3 months": "90d",
}

ORDER_OPTIONS = {
    "Best match first": "relevance",
    "Newest first": "date",
}


# ============================================================
# Streamlit setup
# ============================================================
st.set_page_config(page_title="Portfolio News Dashboard", page_icon="📰", layout="wide")

st.markdown(
    """
    <style>
    .main .block-container { padding-top: 1.3rem; padding-bottom: 2rem; max-width: 1550px; }
    .small-muted { color: #a0a7b4; font-size: 0.92rem; }
    .safe-note {
        border-left: 4px solid #ff4b4b;
        padding: 0.7rem 1rem;
        background: rgba(255,75,75,0.08);
        border-radius: 0.3rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ============================================================
# Helpers
# ============================================================
def clean_text(value) -> str:
    if not value:
        return ""
    text = html_lib.unescape(str(value))
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def normalize_domain(value: str) -> str:
    if not value:
        return ""
    value = value.strip().lower()
    if value.startswith("http"):
        value = urlparse(value).netloc.lower()
    return value.replace("www.", "")


def base_domain(value: str) -> str:
    domain = normalize_domain(value)
    parts = domain.split(".")
    if len(parts) >= 2:
        return ".".join(parts[-2:])
    return domain


def source_name(domain_or_url: str, source_map: dict, fallback: str = "") -> str:
    domain = normalize_domain(domain_or_url)
    base = base_domain(domain)

    if fallback and fallback.lower() not in ["google news", "news"]:
        return clean_text(fallback)

    if domain in source_map:
        return source_map[domain]
    if base in source_map:
        return source_map[base]

    for trusted_domain, name in source_map.items():
        if domain.endswith("." + trusted_domain):
            return name

    if base:
        return base.split(".")[0].replace("-", " ").title()
    return fallback or "Source"


def is_trusted_source(article: dict, source_map: dict) -> bool:
    domain = normalize_domain(article.get("domain") or article.get("url") or "")
    base = base_domain(domain)
    source = clean_text(article.get("source", "")).lower()

    if domain in source_map or base in source_map:
        return True

    if any(domain.endswith("." + trusted_domain) for trusted_domain in source_map):
        return True

    # RSS entries sometimes only have a source name, not a clean final domain.
    return any(name.lower() in source for name in source_map.values())


def article_blob(article: dict) -> str:
    return " ".join(
        [
            clean_text(article.get("title", "")),
            clean_text(article.get("summary", "")),
            clean_text(article.get("source", "")),
            clean_text(article.get("domain", "")),
            clean_text(article.get("url", "")),
        ]
    ).lower()


def contains_any(text: str, terms: list[str]) -> list[str]:
    lower = text.lower()
    return [term for term in terms if term.lower() in lower]


def is_excluded(article: dict) -> bool:
    text = article_blob(article)
    return any(term.lower() in text for term in EXCLUDE_TERMS)


def format_date(article: dict) -> str:
    if article.get("published"):
        return article["published"]
    return ""


def sort_timestamp(article: dict) -> float:
    return float(article.get("published_ts", 0) or 0)


def short_summary(article: dict) -> str:
    summary = clean_text(article.get("summary", ""))
    title = clean_text(article.get("title", ""))

    # Google News RSS descriptions often repeat a list of related headlines.
    if summary and len(summary) > 40:
        return summary[:620] + ("…" if len(summary) > 620 else "")

    if title:
        return "This article discusses: " + title

    return "No short summary was available for this article."


def deduplicate(articles: list[dict]) -> list[dict]:
    seen = set()
    output = []
    for article in articles:
        url = clean_text(article.get("url", "")).lower()
        title = clean_text(article.get("title", "")).lower()
        source = clean_text(article.get("source", "")).lower()
        key = url or f"{title}|{source}"
        if not key or key in seen:
            continue
        seen.add(key)
        output.append(article)
    return output


def google_news_rss_url(query: str, recency: str) -> str:
    # Google News RSS supports search queries and common search operators like when:7d.
    q = f"({query}) when:{recency}"
    encoded = quote_plus(q)
    return f"https://news.google.com/rss/search?q={encoded}&hl=en-US&gl=US&ceid=US:en"


def yahoo_finance_rss_url(ticker: str) -> str:
    encoded = quote_plus(ticker)
    return f"https://feeds.finance.yahoo.com/rss/2.0/headline?s={encoded}&region=US&lang=en-US"


def parse_feed_date(entry) -> tuple[str, float]:
    parsed = getattr(entry, "published_parsed", None) or getattr(entry, "updated_parsed", None)
    if parsed:
        try:
            dt = datetime.fromtimestamp(time.mktime(parsed), tz=timezone.utc)
            return dt.strftime("%d %b %Y"), dt.timestamp()
        except Exception:
            pass
    return clean_text(getattr(entry, "published", "") or getattr(entry, "updated", ""))[:16], 0.0


@st.cache_data(ttl=4 * 60 * 60, show_spinner=False)
def fetch_rss_feed(url: str) -> dict:
    headers = {
        "User-Agent": "Mozilla/5.0 PortfolioNewsDashboard/1.0"
    }

    start = time.time()

    try:
        response = requests.get(url, headers=headers, timeout=20)
    except Exception as exc:
        return {"ok": False, "message": f"Network problem: {exc}", "articles": [], "seconds": round(time.time() - start, 1)}

    seconds = round(time.time() - start, 1)

    if response.status_code != 200:
        return {"ok": False, "message": f"RSS feed returned HTTP {response.status_code}", "articles": [], "seconds": seconds}

    feed = feedparser.parse(response.content)

    if getattr(feed, "bozo", False) and not feed.entries:
        return {"ok": False, "message": "RSS feed could not be parsed.", "articles": [], "seconds": seconds}

    articles = []
    for entry in feed.entries:
        title = clean_text(getattr(entry, "title", ""))
        link = clean_text(getattr(entry, "link", ""))
        summary = clean_text(getattr(entry, "summary", "") or getattr(entry, "description", ""))

        source = ""
        source_obj = getattr(entry, "source", None)
        if source_obj:
            source = clean_text(source_obj.get("title", "") if isinstance(source_obj, dict) else getattr(source_obj, "title", ""))

        # Yahoo feeds sometimes identify the publisher in tags/summary; Google News often uses entry.source.
        domain = normalize_domain(link)
        published, published_ts = parse_feed_date(entry)

        articles.append(
            {
                "title": title,
                "summary": summary,
                "url": link,
                "domain": domain,
                "source": source,
                "published": published,
                "published_ts": published_ts,
            }
        )

    return {"ok": True, "message": "OK", "articles": articles, "seconds": seconds}


def fetch_section_feeds(company: dict, section: str, settings: dict) -> dict:
    recency = settings["recency"]
    queries = company["company_queries"] if section == "company" else company["sector_queries"]

    feed_urls = []
    source_notes = []

    if section == "company" and settings["include_yahoo_finance"]:
        for ticker in company["tickers"]:
            feed_urls.append(("Yahoo Finance", yahoo_finance_rss_url(ticker)))

    for query in queries:
        feed_urls.append(("Google News", google_news_rss_url(query, recency)))

    if not settings["use_extra_queries"]:
        feed_urls = feed_urls[:2] if section == "company" and settings["include_yahoo_finance"] else feed_urls[:1]

    raw_articles = []
    request_results = []

    for feed_name, url in feed_urls:
        result = fetch_rss_feed(url)
        result["feed_name"] = feed_name
        result["url_hidden"] = True
        request_results.append(result)
        raw_articles.extend(result["articles"])
        time.sleep(0.4)

    return {
        "raw_articles": raw_articles,
        "requests": request_results,
    }


def score_article(article: dict, company: dict, section: str, source_map: dict) -> tuple[int, str]:
    text = article_blob(article)
    title = clean_text(article.get("title", "")).lower()

    direct_hits = contains_any(text, company["direct_terms"])
    direct_title_hits = contains_any(title, company["direct_terms"])
    sector_hits = contains_any(text, company["sector_terms"])
    event_hits = contains_any(text, EVENT_TERMS)

    score = 0
    reasons = []

    if section == "company":
        if direct_title_hits:
            score += 60
            reasons.append("company named in title")
        elif direct_hits:
            score += 45
            reasons.append("company directly mentioned")
        else:
            score -= 20
            reasons.append("weaker direct-company link")
    else:
        if sector_hits:
            score += 40
            reasons.append("sector driver: " + ", ".join(sector_hits[:2]))
        if direct_hits:
            score += 15
            reasons.append("also mentions company/brand")

    if event_hits:
        score += min(30, len(event_hits) * 5)
        reasons.append("market event: " + ", ".join(event_hits[:3]))

    if is_trusted_source(article, source_map):
        score += 25
        reasons.append("trusted source")

    if article.get("published"):
        score += 5
        reasons.append("recent article")

    if is_excluded(article):
        score -= 100
        reasons.append("excluded topic")

    if not reasons:
        reasons.append("matched search query")

    return score, "; ".join(reasons[:4]) + "."


def filter_rank_articles(raw_articles: list[dict], company: dict, section: str, settings: dict) -> tuple[list[dict], int]:
    source_map = settings["source_map"]
    articles = deduplicate(raw_articles)
    unique_count = len(articles)
    filtered = []

    for article in articles:
        if is_excluded(article):
            continue

        if settings["strict_sources"] and not is_trusted_source(article, source_map):
            continue

        score, reason = score_article(article, company, section, source_map)
        min_score = 10 if section == "sector" else 15

        if score < min_score:
            continue

        article["_score"] = score
        article["_why"] = reason
        filtered.append(article)

    if settings["order"] == "date":
        filtered.sort(key=lambda a: (sort_timestamp(a), int(a.get("_score", 0))), reverse=True)
    else:
        filtered.sort(key=lambda a: (int(a.get("_score", 0)), sort_timestamp(a)), reverse=True)

    return filtered[: settings["top_n"]], unique_count


def load_section(company: dict, section: str, settings: dict) -> dict:
    feed_result = fetch_section_feeds(company, section, settings)
    ranked, unique_count = filter_rank_articles(feed_result["raw_articles"], company, section, settings)

    return {
        "articles": ranked,
        "raw_count": len(feed_result["raw_articles"]),
        "unique_count": unique_count,
        "shown_count": len(ranked),
        "requests": feed_result["requests"],
    }


def render_news_table(articles: list[dict], source_map: dict) -> None:
    if not articles:
        st.info("No articles survived filtering. Try: Broad coverage, trusted-source filter OFF, Last 1 month/3 months, extra RSS queries ON.")
        return

    rows = []

    for article in articles:
        url = clean_text(article.get("url", ""))
        title = clean_text(article.get("title", "Untitled article"))
        summary = short_summary(article)
        why = clean_text(article.get("_why", "Matched search query."))
        score_value = int(article.get("_score", 0))
        date = format_date(article)
        publisher = source_name(article.get("domain") or url, source_map, fallback=article.get("source", ""))

        safe_url = html_lib.escape(url, quote=True)
        safe_title = html_lib.escape(title)
        safe_summary = html_lib.escape(summary)
        safe_why = html_lib.escape(why)
        safe_date = html_lib.escape(date)
        safe_publisher = html_lib.escape(publisher)

        title_html = f'<a href="{safe_url}" target="_blank" rel="noopener noreferrer">{safe_title}</a>' if url else safe_title
        publisher_html = f'<a href="{safe_url}" target="_blank" rel="noopener noreferrer">{safe_publisher}</a>' if url else safe_publisher

        rows.append(
            f"""
            <tr>
                <td class="title">{title_html}</td>
                <td class="summary">{safe_summary}</td>
                <td class="why"><span class="score-pill">Score {score_value}</span><br>{safe_why}</td>
                <td class="date">{safe_date}</td>
                <td class="publisher">{publisher_html}</td>
            </tr>
            """
        )

    table_html = f"""
    <html>
    <head>
        <style>
            body {{
                margin: 0;
                font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif;
                background: transparent;
            }}
            table.news-table {{
                width: 100%;
                border-collapse: collapse;
                table-layout: fixed;
                font-size: 15px;
                background: #0f1117;
                color: #f4f6fb;
                border: 1px solid #303642;
                border-radius: 10px;
                overflow: hidden;
            }}
            .news-table th {{
                text-align: left;
                background: #1d2430;
                color: #f4f6fb;
                border-bottom: 1px solid #3b4252;
                padding: 11px 12px;
                font-weight: 750;
            }}
            .news-table td {{
                border-bottom: 1px solid #2c3340;
                vertical-align: top;
                padding: 13px 12px;
                line-height: 1.48;
                overflow-wrap: anywhere;
                color: #e7eaf0;
            }}
            .news-table tr:nth-child(even) td {{ background: #151922; }}
            .news-table tr:nth-child(odd) td {{ background: #11151d; }}
            .title {{ width: 24%; font-weight: 650; }}
            .summary {{ width: 38%; color: #e7eaf0 !important; font-weight: 400; }}
            .why {{ width: 20%; color: #ff4b4b !important; font-weight: 650; }}
            .date {{ width: 8%; white-space: nowrap; color: #d3d8e2 !important; }}
            .publisher {{ width: 10%; font-weight: 650; }}
            a {{ color: #8ab4ff; text-decoration: none; font-weight: 650; }}
            a:hover {{ text-decoration: underline; }}
            .score-pill {{
                display: inline-block;
                background: rgba(255,75,75,0.14);
                color: #ff6b6b;
                border: 1px solid rgba(255,75,75,0.45);
                border-radius: 999px;
                padding: 2px 8px;
                margin-bottom: 6px;
                font-size: 12px;
            }}
        </style>
    </head>
    <body>
        <table class="news-table">
            <thead>
                <tr>
                    <th>Title of Article</th>
                    <th>Short Summary</th>
                    <th>Why relevant?</th>
                    <th>Date</th>
                    <th>Publisher</th>
                </tr>
            </thead>
            <tbody>{''.join(rows)}</tbody>
        </table>
    </body>
    </html>
    """

    components_html(table_html, height=min(1000, 90 + len(articles) * 170), scrolling=True)


def render_debug(section_name: str, result: dict, settings: dict) -> None:
    if not settings["show_debug"]:
        return

    with st.expander(f"Debug details: {section_name}", expanded=False):
        st.write(f"Raw articles returned: **{result['raw_count']}**")
        st.write(f"Unique articles after duplicate removal: **{result['unique_count']}**")
        st.write(f"Articles shown after filtering/ranking: **{result['shown_count']}**")
        for i, request_result in enumerate(result["requests"], start=1):
            st.write(
                f"Feed {i}: **{request_result['feed_name']}**, "
                f"status: `{request_result['message']}`, "
                f"raw articles: `{len(request_result['articles'])}`, "
                f"time: `{request_result['seconds']}s`"
            )


def render_loaded_results(results: dict, settings: dict) -> None:
    for company_name, company_result in results.items():
        if len(results) > 1:
            st.markdown("---")
            st.subheader(company_name)

        st.markdown("## Company News")
        st.markdown('<div class="small-muted">Direct articles about the company, brands, subsidiaries, or stock-related entity.</div>', unsafe_allow_html=True)
        render_debug("Company News", company_result["company_news"], settings)
        render_news_table(company_result["company_news"]["articles"], settings["source_map"])

        st.markdown("## Sector News / Events Affecting the Company")
        st.markdown('<div class="small-muted">Broader sector, regulation, consumer, energy, or market events that may influence the company.</div>', unsafe_allow_html=True)
        render_debug("Sector News", company_result["sector_news"], settings)
        render_news_table(company_result["sector_news"]["articles"], settings["source_map"])



# ============================================================
# Portfolio overview data and chart rendering
# ============================================================
PORTFOLIO_PRODUCTS = [
    {
        "name": "Siemens Healthineers",
        "abbr": "SHL.DE",
        "value": 852.00,
        "market_category": "Europe",
        "reason": "German",
        "color": "#667A93",
    },
    {
        "name": "Verbund",
        "abbr": "VER.VI",
        "value": 838.50,
        "market_category": "Europe",
        "reason": "Austria",
        "color": "#758D75",
    },
    {
        "name": "Tomra Systems",
        "abbr": "TOM.OL",
        "value": 1011.60,
        "market_category": "Europe",
        "reason": "Norway",
        "color": "#9A7A5F",
    },
    {
        "name": "ANTA Sports",
        "abbr": "2020.HK",
        "value": 944.13,
        "market_category": "China",
        "reason": "China/Hong Kong",
        "color": "#8F6666",
    },
    {
        "name": "MS Europe 26/27 ABJ",
        "abbr": "MS EU 26/27",
        "value": 1017.40,
        "market_category": "Europe",
        "reason": "Europe-Exposure",
        "color": "#776E8F",
    },
]

MARKET_CATEGORY_COLORS = {
    "Europe": "#62748F",
    "USA": "#A67C52",
    "China": "#8B5E5E",
    "Global": "#657D68",
}

MARKET_CATEGORY_ORDER = ["Europe", "USA", "China", "Global"]


def portfolio_total_value() -> float:
    return round(sum(item["value"] for item in PORTFOLIO_PRODUCTS), 2)


def format_eur(value: float) -> str:
    return f"€{value:,.2f}"


def format_pct(value: float, total: float) -> str:
    if total <= 0:
        return "0.00%"
    return f"{(value / total * 100):.2f}%"


def polar_to_cartesian(cx: float, cy: float, r: float, angle_degrees: float) -> tuple[float, float]:
    angle_radians = math.radians(angle_degrees)
    return cx + (r * math.cos(angle_radians)), cy + (r * math.sin(angle_radians))


def pie_slice_path(cx: float, cy: float, r: float, start_angle: float, end_angle: float) -> str:
    start_x, start_y = polar_to_cartesian(cx, cy, r, start_angle)
    end_x, end_y = polar_to_cartesian(cx, cy, r, end_angle)
    large_arc_flag = 1 if end_angle - start_angle > 180 else 0
    return (
        f"M {cx:.3f} {cy:.3f} "
        f"L {start_x:.3f} {start_y:.3f} "
        f"A {r:.3f} {r:.3f} 0 {large_arc_flag} 1 {end_x:.3f} {end_y:.3f} "
        "Z"
    )


def build_product_pie_data() -> list[dict]:
    total = portfolio_total_value()
    chart_data = []
    for item in PORTFOLIO_PRODUCTS:
        if item["value"] <= 0:
            continue
        percentage = format_pct(item["value"], total)
        chart_data.append(
            {
                "label": item["name"],
                "chart_label": item["abbr"],
                "abbr": item["abbr"],
                "value": item["value"],
                "percentage": percentage,
                "reason": item["reason"],
                "color": item["color"],
                "tooltip": f"{item['abbr']} - {item['name']}: {format_eur(item['value'])} - {percentage}",
            }
        )
    return chart_data


def build_market_pie_data() -> list[dict]:
    totals = {category: 0.0 for category in MARKET_CATEGORY_ORDER}
    reasons = {category: [] for category in MARKET_CATEGORY_ORDER}

    for item in PORTFOLIO_PRODUCTS:
        category = item["market_category"]
        totals.setdefault(category, 0.0)
        reasons.setdefault(category, [])
        totals[category] += item["value"]
        if item["reason"] not in reasons[category]:
            reasons[category].append(item["reason"])

    portfolio_total = portfolio_total_value()
    chart_data = []
    for category in MARKET_CATEGORY_ORDER:
        value = totals.get(category, 0.0)
        if value <= 0:
            continue
        reason = ", ".join(reasons.get(category, []))
        chart_data.append(
            {
                "label": category,
                "chart_label": category,
                "value": round(value, 2),
                "percentage": format_pct(value, portfolio_total),
                "reason": reason,
                "color": MARKET_CATEGORY_COLORS.get(category, "#7A7168"),
                "tooltip": f"{category} - {reason}",
            }
        )
    return chart_data


def render_svg_pie_chart(title: str, chart_data: list[dict], description: str) -> None:
    visible_data = [item for item in chart_data if item["value"] > 0]
    if not visible_data:
        st.info("No portfolio data to display yet.")
        return

    total = sum(item["value"] for item in visible_data)
    cx, cy, radius = 250, 250, 174
    start_angle = -90.0
    slices_html = []
    labels_html = []
    legend_html = []

    for item in visible_data:
        share = item["value"] / total if total else 0
        end_angle = start_angle + share * 360
        path = pie_slice_path(cx, cy, radius, start_angle, end_angle)
        tooltip = html_lib.escape(item["tooltip"])
        label = html_lib.escape(item["label"])
        chart_label = html_lib.escape(item.get("chart_label", item["label"]))
        percentage = html_lib.escape(item["percentage"])
        value = html_lib.escape(format_eur(item["value"]))
        reason = html_lib.escape(item.get("reason", ""))
        color = html_lib.escape(item["color"])

        slices_html.append(
            f'''
            <path class="pie-slice" d="{path}" fill="{color}" tabindex="0">
                <title>{tooltip}</title>
            </path>
            '''
        )

        if share >= 0.07:
            mid_angle = (start_angle + end_angle) / 2
            label_x, label_y = polar_to_cartesian(cx, cy, radius * 0.64, mid_angle)
            labels_html.append(
                f'''
                <text class="slice-label" x="{label_x:.1f}" y="{label_y:.1f}" text-anchor="middle" dominant-baseline="middle">
                    {chart_label}
                </text>
                '''
            )

        legend_reason = f'<div class="legend-reason">{reason}</div>' if reason and title == "Companies" else ""
        legend_html.append(
            f'''
            <div class="legend-row" title="{tooltip}">
                <span class="legend-color" style="background:{color};"></span>
                <div class="legend-text">
                    <div class="legend-main"><span class="legend-name">{label}</span><span class="legend-percentage">{percentage}</span></div>
                    <div class="legend-value">{value}</div>
                    {legend_reason}
                </div>
            </div>
            '''
        )
        start_angle = end_angle

    html = f'''
    <html>
    <head>
        <style>
            :root {{ color-scheme: dark; }}
            body {{
                margin: 0;
                background: transparent;
                font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif;
                color: #d9dee7;
            }}
            .portfolio-chart-shell {{
                display: flex;
                justify-content: center;
                align-items: center;
                width: 100%;
                padding: 8px 0 18px 0;
            }}
            .portfolio-chart-card {{
                width: min(980px, 96vw);
                border: 1px solid #2a303a;
                border-radius: 18px;
                background: linear-gradient(145deg, #12161d, #171b24);
                box-shadow: 0 16px 34px rgba(0,0,0,0.24);
                padding: 24px 26px 26px 26px;
                animation: chartEnter 560ms cubic-bezier(.16,.84,.28,1) both;
                transform-origin: center center;
            }}
            @keyframes chartEnter {{
                0% {{ opacity: 0; transform: translateY(18px) scale(0.965) rotate(-6deg); filter: blur(1px); }}
                72% {{ opacity: 1; transform: translateY(0) scale(1.008) rotate(0.8deg); filter: blur(0); }}
                100% {{ opacity: 1; transform: translateY(0) scale(1) rotate(0deg); filter: blur(0); }}
            }}
            .chart-title {{
                text-align: center;
                font-size: 27px;
                font-weight: 500;
                letter-spacing: -0.01em;
                margin: 0 0 6px 0;
                color: #e1e5ec;
            }}
            .chart-description {{
                color: #9da5b3;
                text-align: center;
                margin: 0 0 18px 0;
                font-size: 15px;
                font-weight: 400;
            }}
            .chart-layout {{
                display: flex;
                justify-content: center;
                align-items: center;
                gap: 34px;
                flex-wrap: wrap;
            }}
            .pie-wrap {{
                display: flex;
                justify-content: center;
                align-items: center;
                min-width: min(500px, 92vw);
            }}
            svg {{
                width: min(500px, 92vw);
                height: auto;
                display: block;
                overflow: visible;
            }}
            .pie-slice {{
                stroke: #141820;
                stroke-width: 3;
                cursor: pointer;
                filter: drop-shadow(0px 5px 7px rgba(0,0,0,0.18));
                transition: transform 180ms ease, filter 180ms ease, opacity 180ms ease;
                transform-origin: 250px 250px;
            }}
            .pie-slice:hover, .pie-slice:focus {{
                transform: scale(1.025);
                filter: drop-shadow(0px 9px 12px rgba(0,0,0,0.30));
                opacity: 0.96;
                outline: none;
            }}
            .slice-label {{
                fill: #edf0f5;
                font-size: 18px;
                font-weight: 500;
                paint-order: stroke;
                stroke: rgba(20,24,32,0.72);
                stroke-width: 4px;
                stroke-linejoin: round;
            }}
            .legend {{
                width: min(360px, 92vw);
                display: flex;
                flex-direction: column;
                gap: 10px;
            }}
            .legend-row {{
                display: flex;
                gap: 11px;
                align-items: flex-start;
                padding: 10px 12px;
                background: #11161e;
                border: 1px solid #29313d;
                border-radius: 12px;
            }}
            .legend-color {{
                width: 14px;
                height: 14px;
                border-radius: 50%;
                flex: 0 0 14px;
                margin-top: 4px;
            }}
            .legend-text {{
                color: #dce1ea;
                line-height: 1.35;
                font-size: 14px;
                font-weight: 400;
            }}
            .legend-main {{
                display: flex;
                align-items: baseline;
                gap: 7px;
                flex-wrap: wrap;
            }}
            .legend-name {{ color: #e0e5ed; font-weight: 500; }}
            .legend-percentage {{ color: #9da5b3; font-weight: 400; }}
            .legend-value {{ color: #bfc6d1; margin-top: 2px; font-weight: 400; }}
            .legend-reason {{ color: #9da5b3; font-size: 13px; margin-top: 4px; font-weight: 400; }}
            .hover-note {{
                color: #9da5b3;
                text-align: center;
                font-size: 13px;
                margin-top: 14px;
                font-weight: 400;
            }}
            @media (max-width: 760px) {{
                .portfolio-chart-card {{ padding: 18px 14px 20px 14px; }}
                .chart-title {{ font-size: 24px; }}
                .chart-layout {{ gap: 18px; }}
            }}
        </style>
    </head>
    <body>
        <div class="portfolio-chart-shell">
            <div class="portfolio-chart-card">
                <div class="chart-title">{html_lib.escape(title)}</div>
                <div class="chart-description">{html_lib.escape(description)}</div>
                <div class="chart-layout">
                    <div class="pie-wrap">
                        <svg viewBox="0 0 500 500" role="img" aria-label="{html_lib.escape(title)} pie chart">
                            {''.join(slices_html)}
                            {''.join(labels_html)}
                            <circle cx="250" cy="250" r="72" fill="#151a22" stroke="#2a303a" stroke-width="3"></circle>
                            <text x="250" y="240" text-anchor="middle" fill="#dfe4eb" font-size="20" font-weight="500">{html_lib.escape(title)}</text>
                            <text x="250" y="268" text-anchor="middle" fill="#9da5b3" font-size="15" font-weight="400">{html_lib.escape(format_eur(portfolio_total_value()))}</text>
                        </svg>
                    </div>
                    <div class="legend">
                        {''.join(legend_html)}
                    </div>
                </div>
                <div class="hover-note">Hover over a slice to see the exact hover text.</div>
            </div>
        </div>
    </body>
    </html>
    '''
    components_html(html, height=660, scrolling=False)


def render_portfolio_overview() -> None:
    total = portfolio_total_value()

    st.title("📊 Portfolio")
    st.markdown(
        "A compact overview of your current products and market exposure. "
        "Products or categories with 0% are automatically hidden."
    )

    metric_cols = st.columns([1, 1, 2])
    metric_cols[0].metric("Current portfolio value", format_eur(total))
    metric_cols[1].metric("Products", str(len([item for item in PORTFOLIO_PRODUCTS if item["value"] > 0])))

    chart_choice = st.radio(
        "Chart type",
        ["Portfolio", "Companies"],
        horizontal=True,
        index=0,
        help="Portfolio = individual products. Companies = market/category split.",
    )

    if chart_choice == "Portfolio":
        render_svg_pie_chart(
            "Portfolio",
            build_product_pie_data(),
            "Each slice shows one product as part of the total portfolio.",
        )
        with st.expander("Data used for Portfolio chart", expanded=False):
            st.dataframe(
                [
                    {
                        "Product": f"{item['name']} ({item['abbr']})",
                        "Current value": format_eur(item["value"]),
                        "Portfolio share": format_pct(item["value"], total),
                    }
                    for item in PORTFOLIO_PRODUCTS
                    if item["value"] > 0
                ],
                use_container_width=True,
                hide_index=True,
            )
    else:
        render_svg_pie_chart(
            "Companies",
            build_market_pie_data(),
            "Market/category split of the total portfolio. 0% categories are hidden.",
        )
        with st.expander("Data used for Companies chart", expanded=False):
            st.dataframe(
                [
                    {
                        "Market category": item["label"],
                        "Current value": format_eur(item["value"]),
                        "Portfolio share": item["percentage"],
                        "Reason": item["reason"],
                    }
                    for item in build_market_pie_data()
                    if item["value"] > 0
                ],
                use_container_width=True,
                hide_index=True,
            )

    st.caption("Personal research dashboard only — not investment advice.")


def render_future_modules_placeholder() -> None:
    st.title("🧩 Future modules")
    st.info("This space is reserved for future app sections.")

# ============================================================
# News Finder screen: original app logic kept unchanged
# ============================================================
def render_news_finder() -> None:
    st.title("📰 Portfolio News Dashboard")

    st.markdown(
        """
        <div class="safe-note">
        This version uses RSS feeds instead of GDELT. It avoids the GDELT 429 rate-limit problem you saw on Streamlit Cloud.
        Choose settings, then press <b>Load Articles</b>.
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.sidebar:
        st.header("Controls")

        view_mode = st.radio("View mode", ["One selected company", "Full portfolio"], index=0)
        selected_company = st.selectbox("Company", list(COMPANIES.keys()))

        source_mode = st.selectbox("Source quality mode", list(SOURCE_MAPS.keys()), index=1)

        strict_sources = st.toggle(
            "Only show selected trusted sources",
            value=False,
            help="Recommended OFF. Trusted sources get higher score, but other relevant sources can still appear.",
        )

        top_n = st.slider("Articles per section", 3, 12, 5, 1)

        recency_label = st.selectbox("Recency window", list(RECENCY_OPTIONS.keys()), index=4)

        order_label = st.selectbox("Article order", list(ORDER_OPTIONS.keys()), index=0)

        include_yahoo_finance = st.toggle(
            "Use Yahoo Finance company feed",
            value=True,
            help="Adds ticker-based Yahoo Finance RSS for Company News.",
        )

        use_extra_queries = st.toggle(
            "Use extra RSS queries",
            value=True,
            help="ON gets more articles. OFF is faster but may show fewer results.",
        )

        show_debug = st.toggle("Show debug details", value=True)

        load_clicked = st.button("Load Articles", type="primary")

        if st.button("Clear saved results / cache"):
            st.cache_data.clear()
            st.session_state.pop("rss_news_results", None)
            st.session_state.pop("rss_news_settings", None)
            st.rerun()

    settings = {
        "view_mode": view_mode,
        "selected_company": selected_company,
        "source_mode": source_mode,
        "source_map": SOURCE_MAPS[source_mode],
        "strict_sources": strict_sources,
        "top_n": top_n,
        "recency": RECENCY_OPTIONS[recency_label],
        "recency_label": recency_label,
        "order": ORDER_OPTIONS[order_label],
        "order_label": order_label,
        "include_yahoo_finance": include_yahoo_finance,
        "use_extra_queries": use_extra_queries,
        "show_debug": show_debug,
    }

    with st.expander("What the controls mean", expanded=False):
        st.markdown(
            """
            - **View mode:** load one company or the whole portfolio.
            - **Source quality mode:** how broad the trusted-source list is.
            - **Only show selected trusted sources:** OFF is recommended. ON can hide too much.
            - **Articles per section:** how many articles are displayed in each section.
            - **Recency window:** how far back Google News RSS searches.
            - **Article order:** “Best match first” ranks by relevance score. “Newest first” prioritizes publication date.
            - **Use Yahoo Finance company feed:** adds ticker-based Yahoo Finance RSS for direct company news.
            - **Use extra RSS queries:** searches more keyword combinations for better coverage.
            - **Show debug details:** shows how many raw and filtered articles were found.
            """
        )

    if load_clicked:
        company_names = [selected_company] if view_mode == "One selected company" else list(COMPANIES.keys())

        results = {}
        progress = st.progress(0)
        status = st.empty()

        total_steps = len(company_names) * 2
        current_step = 0

        for company_name in company_names:
            company = COMPANIES[company_name]

            status.info(f"Loading Company News for {company_name}...")
            company_news = load_section(company, "company", settings)
            current_step += 1
            progress.progress(current_step / total_steps)

            status.info(f"Loading Sector News for {company_name}...")
            sector_news = load_section(company, "sector", settings)
            current_step += 1
            progress.progress(current_step / total_steps)

            results[company_name] = {"company_news": company_news, "sector_news": sector_news}

        status.success("Finished loading articles.")
        st.session_state["rss_news_results"] = results
        st.session_state["rss_news_settings"] = settings

    if "rss_news_results" in st.session_state:
        st.markdown("---")
        st.subheader("Results")
        render_loaded_results(st.session_state["rss_news_results"], st.session_state.get("rss_news_settings", settings))
    else:
        st.info("No articles loaded yet. Choose settings in the sidebar and press **Load Articles**.")

    st.markdown("---")
    st.caption("Personal research dashboard only — not investment advice. Always open and read the original article before making decisions.")


# ============================================================
# Main app navigation
# ============================================================
with st.sidebar:
    st.title("Menu")
    app_section = st.radio(
        "Choose section",
        ["News Finder", "Portfolio", "Future modules"],
        index=0,
    )
    st.markdown("---")

if app_section == "News Finder":
    render_news_finder()
elif app_section == "Portfolio":
    render_portfolio_overview()
else:
    render_future_modules_placeholder()
