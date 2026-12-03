"""Tech news sources configuration."""

SOURCES = {
    "hackernews": {
        "name": "Hacker News",
        "url": "https://news.ycombinator.com",
        "feed_url": "https://hnrss.org/frontpage",
        "type": "rss",
        "description": "Top stories from Y Combinator's Hacker News"
    },
    "techcrunch": {
        "name": "TechCrunch",
        "url": "https://techcrunch.com",
        "feed_url": "https://techcrunch.com/feed/",
        "type": "rss",
        "description": "Startup and technology news"
    },
    "theverge": {
        "name": "The Verge",
        "url": "https://www.theverge.com",
        "feed_url": "https://www.theverge.com/rss/index.xml",
        "type": "rss",
        "description": "Technology, science, art, and culture"
    },
    "arstechnica": {
        "name": "Ars Technica",
        "url": "https://arstechnica.com",
        "feed_url": "https://feeds.arstechnica.com/arstechnica/index",
        "type": "rss",
        "description": "Technology news and analysis"
    },
    "wired": {
        "name": "Wired",
        "url": "https://www.wired.com",
        "feed_url": "https://www.wired.com/feed/rss",
        "type": "rss",
        "description": "Ideas, science, technology, and culture"
    },
    "thenewstack": {
        "name": "The New Stack",
        "url": "https://thenewstack.io",
        "feed_url": "https://thenewstack.io/feed/",
        "type": "rss",
        "description": "Dev tools, infrastructure, and cloud native"
    },
    "bleepingcomputer": {
        "name": "BleepingComputer",
        "url": "https://www.bleepingcomputer.com",
        "feed_url": "https://www.bleepingcomputer.com/feed/",
        "type": "rss",
        "description": "Cybersecurity and technology news"
    },
    "mittech": {
        "name": "MIT Technology Review",
        "url": "https://www.technologyreview.com",
        "feed_url": "https://www.technologyreview.com/feed/",
        "type": "rss",
        "description": "Emerging technology insights from MIT"
    },
    "venturebeat": {
        "name": "VentureBeat",
        "url": "https://venturebeat.com",
        "feed_url": "https://venturebeat.com/feed/",
        "type": "rss",
        "description": "AI, gaming, and transformative tech"
    },
    "darkread": {
        "name": "Dark Reading",
        "url": "https://www.darkreading.com",
        "feed_url": "https://www.darkreading.com/rss.xml",
        "type": "rss",
        "description": "Cybersecurity news and threat intelligence"
    }
}


# ── EXPERIMENT: "Hot Takes" — opinionated / controversial voices ──
# group: which section of the picker the source appears in ("news" | "hot_takes")
# kind:  how its stories are treated by the writer ("news" = reported, "opinion" = one author's argument)
HOT_TAKES = {
    "garymarcus": {
        "name": "Gary Marcus",
        "url": "https://garymarcus.substack.com",
        "feed_url": "https://garymarcus.substack.com/feed",
        "type": "rss",
        "description": "The AI-hype skeptic who picks fights with the labs",
        "kind": "opinion",
    },
    "zitron": {
        "name": "Ed Zitron",
        "url": "https://www.wheresyoured.at",
        "feed_url": "https://www.wheresyoured.at/rss/",
        "type": "rss",
        "description": "Where's Your Ed At — the AI bubble and company financials",
        "kind": "opinion",
    },
    "pivotai": {
        "name": "Pivot to AI",
        "url": "https://pivot-to-ai.com",
        "feed_url": "https://pivot-to-ai.com/feed/",
        "type": "rss",
        "description": "Blunt, anti-hype takes on the AI boom",
        "kind": "opinion",
    },
    "pluralistic": {
        "name": "Pluralistic",
        "url": "https://pluralistic.net",
        "feed_url": "https://pluralistic.net/feed/",
        "type": "rss",
        "description": "Cory Doctorow against Big Tech and enshittification",
        "kind": "opinion",
    },
    "theregister": {
        "name": "The Register",
        "url": "https://www.theregister.com",
        "feed_url": "https://www.theregister.com/headlines.atom",
        "type": "rss",
        "description": "Irreverent, sarcastic enterprise-tech reporting",
        "kind": "news",
    },
    "hnbest": {
        "name": "Hacker News Best",
        "url": "https://news.ycombinator.com/best",
        "feed_url": "https://hnrss.org/best",
        "type": "rss",
        "description": "Highest-voted stories — the ones people argue about",
        "kind": "news",
    },
}
for _v in SOURCES.values():
    _v.setdefault("group", "news")
    _v.setdefault("kind", "news")
for _k, _v in HOT_TAKES.items():
    _v["group"] = "hot_takes"
    SOURCES[_k] = _v


def get_all_sources():
    return [
        {
            "id": key,
            "name": val["name"],
            "description": val["description"],
            "group": val["group"],
            "kind": val["kind"],
        }
        for key, val in SOURCES.items()
    ]


def edition_mode(source_ids: list[str]) -> str:
    """"hot" when any selected source is from the Hot Takes group, otherwise "standard"."""
    return "hot" if any(SOURCES.get(i, {}).get("group") == "hot_takes" for i in source_ids) else "standard"


def get_source(source_id: str):
    return SOURCES.get(source_id)
