"""The preregistered claims, as code. PREREG.md describes the same ten in words."""
import numpy as np

THRESHOLDS = ("y10", "y50")
_all = lambda d: np.ones(len(d), bool)


def _c(id, text, expected, group, among=_all):
    return dict(id=id, text=text, expected=expected, among=among,
                group=lambda d, g=group: np.asarray(g(d), bool))


CLAIMS = [
    _c("mon00", "Posting in the Monday 00:00 UTC hour does better", "higher", lambda d: (d.dow == 0) & (d.hour == 0)),
    _c("short", "Titles under 60 characters do better than longer ones", "higher", lambda d: d.chars < 60),
    _c("github", "A GitHub link does better than a website link", "higher", lambda d: d.link == "github",
       lambda d: (d.link != "none").to_numpy()),
    _c("opensource", "Saying \"open source\" in the title does better", "higher", lambda d: d.open_source),
    _c("ai", "Mentioning AI in the title does worse", "lower", lambda d: d.ai),
    _c("us_morning", "Posting 12:00 to 16:59 UTC (US morning) does better", "higher", lambda d: d.hour.between(12, 16)),
    _c("weekend", "Posting on a weekend (UTC) does better", "higher", lambda d: d.dow >= 5),
    _c("digit", "A number in the title does better", "higher", lambda d: d.digit),
    _c("i_built", "\"I built\" or \"I made\" in the title does better", "higher",
       lambda d: d.body.str.contains(r"\bI(?:'ve|’ve| have)? (?:built|made|wrote|created)\b")),
    _c("no_link", "Text posts with no link do worse", "lower", lambda d: d.link == "none"),
]
