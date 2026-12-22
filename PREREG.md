# Preregistration: does common Show HN advice hold on unseen posts?

Written 22 December 2026 and tagged `prereg-v1` before any Show HN post created after
23 April 2026 was fetched. `showhn/collect.py` refuses to fetch later posts until this tag exists,
and `showhn/confirm.py` refuses to run if any locked file differs from the tag, or to run twice.

## Data

- Source: HN Algolia API, items tagged `story` and `show_hn`.
- Development: 1 January 2012 to 23 April 2026 inclusive, UTC (188,172 posts).
- Test: 24 April 2026 up to 14 days before the first test fetch, rounded down to midnight UTC.
- Exclusions: posts under 14 days old and posts with no score. Nothing else is removed.
- Scores are whatever the API returns on the fetch date.

## Outcomes

A post "succeeds" at **10 or more points**, and separately at **50 or more points**.

## Claims (10 claims x 2 outcomes = 20 tests)

Titles are measured after removing "Show HN:". Times are UTC. Exact definitions: `showhn/claims.py`.

| # | Claim | Compared with | Expected |
|---|---|---|---|
| 1 | Posted Monday 00:00 to 00:59 | every other hour | higher |
| 2 | Title under 60 characters | 60 or more | higher |
| 3 | Link to GitHub | link to any other site (text posts left out) | higher |
| 4 | "Open source" in the title | not | higher |
| 5 | AI mentioned in the title | not | lower |
| 6 | Posted 12:00 to 16:59 (US morning) | every other hour | higher |
| 7 | Posted on Saturday or Sunday | weekdays | higher |
| 8 | A digit in the title | none | higher |
| 9 | "I built", "I made" or similar in the title | not | higher |
| 10 | Text post with no link | any link | lower |

Claim 1 comes from Daniel King's article. The others are common advice, or guidance that Show HN posts
should link to something people can try. Directions for 2, 3, 5 and 8 were set after looking at
development data. Claims 7 and 9 show no clear effect in recent development data and are kept
because people give the advice.

## Analysis

- Effect: difference in success rate, in percentage points, plus the rate ratio.
- 95% intervals: standard errors clustered by UTC day, because posts on one day share a front page.
- Few events (observed or expected successes under 10 in either group): use the larger of the clustered and
  Fisher exact p-values, and the wider of the clustered and Newcombe intervals.
- Multiple comparisons: Holm correction across all 20 tests at 5%. Intervals are not adjusted.
- Verdicts: **supported** (Holm p < 0.05, expected direction), **contradicted** (Holm p < 0.05, opposite
  direction), otherwise **not supported**. "Not supported" does not mean "no effect"; the interval shows
  what remains possible.
- Secondary, never changes a verdict: one linear probability model with all ten claims and calendar month.

**Power.** Monday 00:00 has about 3 posts a week, so roughly 100 to 200 test posts. At recent base rates
(7.5% at 10+, 2.8% at 50+) only a difference of about 7 points (10+) or 5 points (50+) would reliably
pass the correction. A null result there will be weak evidence. The other claims can detect
differences of about 1 to 2 points.

## Model

Logistic regression on title length, title words and word pairs, "open source", AI, digit, link type, hour,
and weekday by 4-hour block. Settings were chosen on the last 6 months of development data
(`model_choice.json`) and are refitted once on development data only. Predictions are shifted so their
mean matches the last 6 months of development posts.

- Baseline: always guess the success rate of the last 6 months of development posts.
- Primary measure: Brier skill score, the share of the baseline's squared error removed.
- **"Barely helps"** if skill is below 2%, or if its 95% interval (resampling days) includes zero.
  In that case it is the headline.
- Also reported: log loss, AUC, plain accuracy, success rate in the model's top 10%, and calibration.
- Expectation: validation skill was 0.3% (10+) and 0.5% (50+), with AUC 0.63 and 0.67, so I expect
  "barely helps". I set the 2% line knowing this. It is a judgement call, so the raw numbers are reported.

## What I had already seen

- While searching for prior work, search summaries showed me findings from studies whose data runs past
  23 April 2026: afternoon hours UTC (about 15:00 to 20:00) did better than early morning hours in two of
  them, and the typical post ends on 2 points. This bears on claim 6. Its window was set from the common "US morning"
  advice, not moved to match, but it is not fully blind.
- The author of this plan is an AI model (Claude) whose training data runs to October 2026, so it may have
  absorbed general discussion of later posts. It did not knowingly use any.
- Nothing about later posts was seen for title length, link type, "open source" or AI.

## Known limits

These are correlations. Killed and deleted posts may be missing. Product quality is not measured.
Usernames are not collected, so repeat posts by one author are treated as independent. Titles and scores can change after posting.
