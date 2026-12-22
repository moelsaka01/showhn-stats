# showhn-stats

**The "best time" to post a Show HN, Monday 00:00 UTC, didn't hold up on later posts.** In the year to
23 April 2026, 10.7% of posts made in that hour reached 50+ points, against 3.4% of the rest. From 24 April to
7 December 2026 it was 3.1% against 2.9%. That rests on only 96 posts, so a smaller advantage is still possible.

More broadly, **title, posting time and link type barely predict how a Show HN post does.** This project fixed
ten pieces of common advice in advance, then tested them once on 28,361 posts it had never seen.

![The local page: a warning that title, time and link type barely predict results, a form for a title and time, and ranges for similar past posts](docs/screenshots/page-desktop.png)

## Which advice held up

Success rate for posts that fit the claim, against the posts they're compared with.

| Claim | Reached 10+ points | Reached 50+ points | Result |
|---|---|---|---|
| "Open source" in the title does better | 12.3% vs 8.0% | 4.7% vs 2.8% | Held up |
| A number in the title does better | 10.9% vs 7.7% | 4.1% vs 2.7% | Held up |
| Mentioning AI in the title does worse | 6.6% vs 8.9% | 1.9% vs 3.3% | Held up |
| Titles under 60 characters do better | 8.7% vs 7.7% | 3.3% vs 2.6% | Held up |
| A GitHub link does better than a website link | 8.9% vs 7.9% | 3.3% vs 2.8% | Held up at 10+ only, barely |
| Posting 12:00 to 16:59 UTC does better | 8.8% vs 7.9% | 3.4% vs 2.7% | Held up at 50+ only, barely |
| "I built" or "I made" in the title does better | 10.6% vs 8.2% | 3.9% vs 2.9% | Didn't hold up |
| Posting on a weekend does better | 9.1% vs 8.0% | 3.4% vs 2.8% | Didn't hold up |
| Text posts with no link do worse | 8.3% vs 8.2% | 2.0% vs 3.0% | Didn't hold up |
| Posting Monday 00:00 to 00:59 UTC does better | 6.3% vs 8.3% | 3.1% vs 2.9% | Didn't hold up, based on only 96 posts |

These are patterns across many posts, not advice about one. Changing a title may do nothing. "Didn't hold up"
means the claim missed the bar set in advance, not that there is no effect.

## How much it helps to know all of it

Not much. A model using title, time and link type removed 1.4% of the squared error of always guessing the
average rate for 10+ points, and 0.9% for 50+. There is a weak signal: the 10% of posts it rated highest reached
10+ points 14.6% of the time, against 8.3% overall. Most of those posts still stayed under 10.

## How it was tested

The claims, analysis code and success rules were committed and tagged in [PREREG.md](PREREG.md) (`prereg-v1`)
before any post after 23 April 2026 was fetched. The test ran once. Posts under 14 days old were left out.

## Limits

- **These are correlations.** Adding "open source" to a title may do nothing. Open source projects may simply be liked more.
- **Killed and deleted posts may be missing** from the API, so real success rates may be lower than shown.
- **Product quality isn't measured**, nor the demo, the author's following or luck.
- Usernames aren't collected, so several posts by one person count as independent.
- Titles can be edited after posting, so a few may differ from what voters saw.
- "AI" and "open source" are keyword matches. They miss some posts and catch some wrongly.
- Success rates have fallen for years (22% reached 10+ in 2022, 7% in early 2026), so these numbers will age.
- The plan was not fully blind: search summaries had shown some later timing results. See PREREG.md.

## Prior work

No earlier project I found tested Show HN advice on later, unseen posts. Three pages would not load
(asof.app, myriade.ai, and a Medium post), so one could have been missed.

- [Daniel King, Show HN by the Numbers](https://danfking.github.io/blog/2026/04/23/show-hn-by-the-numbers/): 188,085 posts,
  the starting point here and the source of the Monday 00:00 claim. Descriptive, with no intervals or holdout.
- [antionmil/swbc-showhn](https://github.com/antionmil/swbc-showhn): the closest project. It already offers a page showing how
  similarly shaped titles did. Descriptive.
- [Philipp Dubach](https://philippdubach.com/posts/social-media-success-prediction-bert-models-for-post-titles/): a title model for all of
  Hacker News with a proper later-in-time test (AUC 0.685 for 100+ points).
- [CodeTrendy](https://codetrendy.com/blog/show-hn-data-study), [LaunchRepo](https://launchrepo.dev/guides/show-hn-launch/),
  [showhn-traction-24mo](https://github.com/m0nk111-qwen-agent/showhn-traction-24mo) and
  [Ege Demir](https://demegire.com/blog/show-hn-front-page): descriptive Show HN studies.
- [Kraishan, Launch-Day Diffusion](https://arxiv.org/abs/2511.04453): GitHub stars after 138 Hacker News launches.
- [hackernews-simulator](https://github.com/malakhov-dmitrii/hackernews-simulator): a score predictor for all of Hacker News.

## Run it

```
pip install -r requirements.txt
python -m pytest -q
python -m showhn.collect dev      # about 10 minutes, rate limited, cached in data/
python -m showhn.collect test     # needs the prereg-v1 tag
python -m showhn.confirm          # refuses to run if results/ already holds a result
python -m showhn.build_page       # writes site/index.html, which opens directly in a browser
```

## Full results

Differences are in percentage points with 95% intervals, clustered by day. "Before" is the same difference in the
12 months to 23 April 2026. Verdicts use Holm-corrected p-values across all 20 tests, so an interval can exclude
zero and the claim still be "not supported".

| Claim | Points | Posts in group | Success rate, group vs rest | Difference | Ratio | Before | Holm p | Verdict |
|---|---|---|---|---|---|---|---|---|
| Posting in the Monday 00:00 UTC hour does better | 10+ | 96 | 6.3% vs 8.3% | −2.0 (−7.4 to +4.7) | 0.76 | +7.9 | 1.000 | not supported |
| Posting in the Monday 00:00 UTC hour does better | 50+ | 96 | 3.1% vs 2.9% | +0.2 (−4.5 to +5.8) | 1.06 | +7.3 | 1.000 | not supported |
| Titles under 60 characters do better than longer ones | 10+ | 14,945 | 8.7% vs 7.7% | +1.0 (+0.3 to +1.6) | 1.12 | +1.2 | 0.030 | supported |
| Titles under 60 characters do better than longer ones | 50+ | 14,945 | 3.3% vs 2.6% | +0.7 (+0.3 to +1.0) | 1.26 | +0.9 | 0.008 | supported |
| A GitHub link does better than a website link | 10+ | 9,881 | 8.9% vs 7.9% | +1.1 (+0.3 to +1.8) | 1.14 | +2.5 | 0.047 | supported |
| A GitHub link does better than a website link | 50+ | 9,881 | 3.3% vs 2.8% | +0.6 (+0.1 to +1.0) | 1.20 | +1.7 | 0.150 | not supported |
| Saying "open source" in the title does better | 10+ | 1,495 | 12.3% vs 8.0% | +4.3 (+2.6 to +5.9) | 1.53 | +2.8 | <0.001 | supported |
| Saying "open source" in the title does better | 50+ | 1,495 | 4.7% vs 2.8% | +1.8 (+0.8 to +2.9) | 1.64 | +0.9 | 0.009 | supported |
| Mentioning AI in the title does worse | 10+ | 7,463 | 6.6% vs 8.9% | −2.3 (−3.0 to −1.6) | 0.74 | −3.0 | <0.001 | supported |
| Mentioning AI in the title does worse | 50+ | 7,463 | 1.9% vs 3.3% | −1.5 (−1.9 to −1.0) | 0.56 | −1.9 | <0.001 | supported |
| Posting 12:00 to 16:59 UTC (US morning) does better | 10+ | 11,046 | 8.8% vs 7.9% | +0.8 (+0.0 to +1.7) | 1.11 | +0.9 | 0.391 | not supported |
| Posting 12:00 to 16:59 UTC (US morning) does better | 50+ | 11,046 | 3.4% vs 2.7% | +0.7 (+0.2 to +1.2) | 1.26 | +0.5 | 0.044 | supported |
| Posting on a weekend (UTC) does better | 10+ | 5,682 | 9.1% vs 8.0% | +1.0 (−0.1 to +2.1) | 1.13 | −0.0 | 0.446 | not supported |
| Posting on a weekend (UTC) does better | 50+ | 5,682 | 3.4% vs 2.8% | +0.5 (−0.0 to +1.1) | 1.19 | +0.2 | 0.446 | not supported |
| A number in the title does better | 10+ | 4,788 | 10.9% vs 7.7% | +3.2 (+2.2 to +4.2) | 1.42 | +1.5 | <0.001 | supported |
| A number in the title does better | 50+ | 4,788 | 4.1% vs 2.7% | +1.4 (+0.9 to +2.0) | 1.53 | +1.0 | <0.001 | supported |
| "I built" or "I made" in the title does better | 10+ | 1,081 | 10.6% vs 8.2% | +2.5 (+0.7 to +4.3) | 1.30 | +0.3 | 0.071 | not supported |
| "I built" or "I made" in the title does better | 50+ | 1,081 | 3.9% vs 2.9% | +1.0 (−0.2 to +2.1) | 1.34 | +0.4 | 0.446 | not supported |
| Text posts with no link do worse | 10+ | 782 | 8.3% vs 8.2% | +0.1 (−2.0 to +2.1) | 1.01 | −2.3 | 1.000 | not supported |
| Text posts with no link do worse | 50+ | 782 | 2.0% vs 3.0% | −0.9 (−1.9 to +0.1) | 0.69 | −2.0 | 0.446 | not supported |

- **Borderline:** GitHub at 10+ (p = 0.047) and US morning at 50+ (p = 0.044) only just pass, and each fails at
  the other threshold. In an exploratory split, the GitHub advantage was mostly gone after mid-August.
- Putting all ten claims and calendar month in one regression changed little (`adjusted` in
  [the results](results/test_results.json)).

### Model against the base rate

| | 10+ points | 50+ points |
|---|---|---|
| Squared error removed vs baseline (primary), % | 1.4 (1.1 to 1.7) | 0.9 (0.6 to 1.2) |
| Log loss removed vs baseline, % | 2.3 (1.8 to 2.8) | 3.1 (2.3 to 3.9) |
| Plain accuracy, model / baseline | 91.7% / 91.7% | 97.1% / 97.1% |
| AUC (0.5 is chance) | 0.62 (0.61 to 0.63) | 0.65 (0.63 to 0.67) |
| Success rate in the model's top 10%, vs all | 14.6% vs 8.3% | 6.3% vs 2.9% |

Accuracy is the same because success is rare: the model never rated a post above 50%, so it always guessed "no" too.
The preregistered rule was "barely helps" below 2% of squared error removed. That line was a judgement call made
after seeing 0.3% and 0.5% in validation. The gain is small but real, since the intervals exclude zero.

## Licence and data

The code is under the [MIT licence](LICENSE). The licence covers the code only.

Post data comes from the [HN Algolia API](https://hn.algolia.com/api). Queries are split until each returns under
900 rows, and API totals are never trusted. Titles and links are cached locally and stay out of git. Usernames and
post text are never requested, and the page and results hold counts and rates only. Not affiliated with Hacker News,
Y Combinator or Algolia.
