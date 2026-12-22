"""Turn cached posts into analysis features. Everything uses only title, URL and time."""
import json
import re
from urllib.parse import urlsplit

import numpy as np
import pandas as pd

from .collect import BOUNDARY, RAW

PREFIX = re.compile(r"^\s*show\s+hn\s*[:\-–—]?\s*", re.I)
OPEN_SOURCE = re.compile(r"\bopen[\s\-]?sourc(?:e|ed|ing)\b", re.I)
# Short tokens are case-sensitive so that e.g. "rag" or "ai" inside ordinary words cannot match.
# The page reuses these pattern strings, so keep them valid in both Python and JavaScript.
AI_CASED = r"\b(?:AI|A\.I\.|Ai|LLMs?|GPTs?|GPT-?\d[\w.]*|RAG|MCP|AGI)\b"
AI_ANY = (r"\b(?:chatgpt|openai|claude|anthropic|gemini|copilot|llama|ollama|mistral|deepseek|"
          r"artificial intelligence|machine learning|deep learning|neural net(?:work)?s?|language models?|"
          r"stable diffusion|agentic|ai[\s\-]powered|vibe[\s\-]?cod(?:ed|ing|e))\b")
AI = re.compile(f"{AI_CASED}|(?i:{AI_ANY})")
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def body(title):
    return PREFIX.sub("", title or "").strip()


def link_type(url):
    if not url:
        return "none"
    host = (urlsplit(url).hostname or "").lower()
    return "github" if host in ("github.com", "www.github.com", "gist.github.com") else "website"


def featurize(df):
    """df needs title, url, t (unix seconds UTC), points."""
    d = df.copy()
    ts = pd.to_datetime(d["t"], unit="s", utc=True)
    d["body"] = d["title"].map(body)
    d["chars"] = d["body"].str.len()
    d["words"] = d["body"].str.split().str.len()
    d["link"] = d["url"].map(link_type)
    d["open_source"] = d["body"].str.contains(OPEN_SOURCE)
    d["ai"] = d["body"].str.contains(AI)
    d["digit"] = d["body"].str.contains(r"\d", regex=True)
    d["dow"] = ts.dt.day_of_week
    d["hour"] = ts.dt.hour
    d["day"] = ts.dt.strftime("%Y-%m-%d")
    d["month"] = ts.dt.strftime("%Y-%m")
    d["year"] = ts.dt.year
    for k in (10, 50):
        d[f"y{k}"] = (d["points"] >= k).astype(int)
    return d


def load(phase):
    rows = []
    for f in sorted((RAW / phase).glob("[0-9]*_*.json")):
        rows += json.loads(f.read_text(encoding="utf-8"))
    df = pd.DataFrame(rows).drop_duplicates("id").dropna(subset=["points"]).sort_values("t")
    late = df["t"] >= BOUNDARY
    assert (not late.any()) if phase == "dev" else late.all(), "phase boundary violated"
    return featurize(df.reset_index(drop=True))
