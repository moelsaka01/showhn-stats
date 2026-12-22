"""The page must classify posts exactly as the analysis does, and must not leak titles."""
import json
import re
import shutil
import subprocess

import pandas as pd
import pytest

from showhn.build_page import LEN_EDGES
from showhn.collect import ROOT
from showhn.features import featurize

PAGE = ROOT / "site" / "index.html"
pytestmark = pytest.mark.skipif(not PAGE.exists() or not shutil.which("node"), reason="needs site/index.html and node")

TITLES = ["Show HN: An open source LLM router", "Show HN: Dragging tiles, a maid said", "Show HN – GPT-4 for email",
          "Show HN: " + "x" * 30, "Show HN: " + "x" * 31, "Show HN: " + "y" * 45, "Show HN: " + "y" * 46,
          "Show HN: " + "z" * 60, "Show HN: " + "z" * 61, "Show HN: Vibe-coded chess", "Show HN: Ollama GUI, opensource",
          "Show HN: MCP server for 3D printers", "Show HN: Café finder 🙂 for Zürich", "show hn: ragtime player"]


def test_js_matches_python():
    html = PAGE.read_text(encoding="utf-8")
    js = html[html.index("const D = "):html.index("// Loosen the match")]
    ts = [int(pd.Timestamp("2026-01-02 03:30", tz="UTC").timestamp()) + i * 37 * 3600 for i in range(len(TITLES))]
    js += (f"\nconst T={json.dumps(TITLES)},S={json.dumps(ts)};"
           "console.log(JSON.stringify(T.map((t,i)=>features(t,new Date(S[i]*1000),'website'))))")
    got = json.loads(subprocess.run(["node", "-"], input=js, capture_output=True, text=True, encoding="utf-8", check=True).stdout)
    d = featurize(pd.DataFrame(dict(title=TITLES, url="https://x.com", t=ts, points=1)))
    for g, r in zip(got, d.itertuples()):
        want = dict(link="website", len=sum(r.chars > e for e in LEN_EDGES), ai=int(r.ai), os=int(r.open_source),
                    time=(6 if r.dow >= 5 else 0) + r.hour // 4)
        assert g == want, r.title


def test_page_holds_only_aggregates():
    html = PAGE.read_text(encoding="utf-8")
    data = json.loads(re.search(r"const D = (\{.*\});\n", html).group(1))
    assert all(re.fullmatch(r"(website|github|none)\|\d\|\d\|\d\|\d+", k) for k in data["cells"])
    assert "Show HN: " not in json.dumps(data) and "news.ycombinator.com/item" not in html
    assert sum(n for h in data["cells"].values() for _, n in h) == data["n"]
