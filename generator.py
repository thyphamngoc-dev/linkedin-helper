"""
Post generation logic.
- Fetches industry news (RSS) and Momos blog content
- Calls Claude API to generate 3-5 LinkedIn post options
- Handles iterative refinement from Slack thread feedback
"""

import os
import re
import feedparser
import anthropic
import requests
from bs4 import BeautifulSoup
from personas import PERSONAS

client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

# Industry RSS feeds — restaurant / F&B tech news
RSS_FEEDS = [
    "https://www.restaurantbusinessonline.com/rss.xml",
    "https://www.nrn.com/rss.xml",
    "https://www.qsrmagazine.com/rss.xml",
    "https://www.fsrmagazine.com/rss.xml",
]

MOMOS_BLOG_URL = "https://www.momos.com/blog"


def fetch_industry_news(max_items: int = 10) -> str:
    """Pull recent headlines + summaries from restaurant industry RSS feeds."""
    items = []
    for url in RSS_FEEDS:
        try:
            feed = feedparser.parse(url)
            for entry in feed.entries[:3]:
                title = entry.get("title", "").strip()
                summary = entry.get("summary", "")
                # Strip HTML tags from summary
                summary = re.sub(r"<[^>]+>", "", summary).strip()[:300]
                if title:
                    items.append(f"- {title}: {summary}")
            if len(items) >= max_items:
                break
        except Exception:
            continue  # Skip feeds that fail

    if not items:
        return "No industry news fetched."
    return "\n".join(items[:max_items])


def fetch_momos_blog(max_posts: int = 5) -> str:
    """Scrape recent Momos blog post titles and excerpts."""
    try:
        resp = requests.get(MOMOS_BLOG_URL, timeout=10)
        soup = BeautifulSoup(resp.text, "html.parser")

        # Generic scrape — grab h2/h3 headings and nearby paragraph text
        posts = []
        for heading in soup.find_all(["h2", "h3"])[:max_posts]:
            title = heading.get_text(strip=True)
            # Try to get following paragraph as excerpt
            sibling = heading.find_next_sibling("p")
            excerpt = sibling.get_text(strip=True)[:200] if sibling else ""
            if title and len(title) > 10:
                posts.append(f"- {title}: {excerpt}")

        return "\n".join(posts) if posts else "No blog content fetched."
    except Exception:
        return "Could not fetch Momos blog."


def generate_posts(person: str, brief: str = "") -> str:
    """
    Generate 3-5 LinkedIn post options for the given person.
    Returns formatted string with numbered options.
    """
    persona = PERSONAS.get(person.lower())
    if not persona:
        return f"Unknown person '{person}'. Use 'andrew' or 'sai'."

    news = fetch_industry_news()
    blog = fetch_momos_blog()

    brief_section = f"\n\n## Brief from the team\n{brief}" if brief.strip() else ""

    system_prompt = persona

    user_prompt = f"""Generate 3-5 LinkedIn post options for this week. Mix short-form (punchy, ~150-300 chars) and long-form (data-driven or story-driven, 300-600 words).

## Recent industry news (use as inspiration, not as the main topic unless it's highly relevant)
{news}

## Recent Momos blog content (draw on these themes and data points where relevant)
{blog}{brief_section}

## Output format
Number each option clearly:

**Option 1 — Short-form**
[post text]

**Option 2 — Long-form**
[post text]

...and so on up to 5 options.

Each post should be ready to copy-paste into LinkedIn. No explanatory notes around the posts — just the posts themselves. After the last option, add one line: "Reply with a number + your feedback to refine any of these."
"""

    response = client.messages.create(
        model="claude-opus-4-6",
        max_tokens=4096,
        system=system_prompt,
        messages=[{"role": "user", "content": user_prompt}],
    )

    return response.content[0].text


def refine_post(person: str, thread_history: list[dict]) -> str:
    """
    Refine a post based on a Slack thread conversation.
    thread_history: list of {"role": "user"|"assistant", "content": str}
    """
    persona = PERSONAS.get(person.lower())
    if not persona:
        return f"Unknown person '{person}'. Use 'andrew' or 'sai'."

    system_prompt = (
        persona
        + "\n\nYou are now in refinement mode. The user has chosen one of your post options and is giving feedback. "
        "Produce a revised version of the post incorporating their feedback. "
        "Output ONLY the revised post — no preamble, no explanation. "
        "After the post, add one short line: 'Happy with this? Or reply with more feedback.'"
    )

    response = client.messages.create(
        model="claude-opus-4-6",
        max_tokens=2048,
        system=system_prompt,
        messages=thread_history,
    )

    return response.content[0].text
