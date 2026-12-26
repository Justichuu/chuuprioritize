# How to set priorities between the people who ask

Lead paper. Provenance: Justichuu set the question on 3 October 2026 and the three words it rests on on 10 September
2026; Claude read the sources, wrote the code and this page, and ran the checks named here. Tags: [W] witnessed, [R]
reasoned, [A] asserted, U unsettled with what would settle it. Surface half-life: until a weight below is changed.
Structural half-life: as long as people have more asks than hours. Corrections append.

## The rule

"Priorities, figure them out. Proximity, connection. Listening." Justichuu, 10 September 2026. [W]

## The method, in six lines

- **1. Listen first.** An ask you have not yet heard in the asker's own words is not ranked; it gets ten minutes of asking. [W] Being listened to improves relationship quality (Kluger et al. 2023, 664 effect sizes).
- **2. Obligations first.** Sleep, health, food and money for the family come before the queue. [A]
- **3. People outside the queue.** A block of hours each week with the people closest to you, never traded for a task. [W] Stronger social relationships: 50% higher likelihood of survival (Holt-Lunstad et al. 2010, PLoS Medicine). [W] Hours together go with closer friendship (Hall 2019). The size of the block, 7 hours, is [A].
- **4. Then weight per minute, largest first.** Weight = what waiting costs (1 to 3) + how close the asker is (self, partner and family 3, friend 2, work, world or anything else 1, a bot's ask you adopted 0) + 1 for a promise already made + 1 for being there in person. Order by weight divided by minutes. [W] Within its model this is optimal: it minimizes the total weighted waiting of everyone asking (Smith 1956). The weights themselves are [A]. [W] Planning time at all is "moderately related to job performance, academic achievement, and wellbeing" (Aeon, Faber and Panaccio 2021).
- **5. A deadline never moves an ask up.** It is checked, and a miss is shown for you to decide. [W] People behave "as if pursuing an urgent task has its own appeal, independent of its objective consequence" (Zhu, Yang and Hsee 2018; read in the search excerpt of the journal's abstract page, which gives scripts no text).
- **6. The top three become if-then lines** you finish yourself ("If ___, then I will ..."). [A] Gollwitzer and Sheeran (2006) meta-analysed such plans; no effect size was read here, so this line asserts rather than measures.

A bot's ask is not placed until you adopt it: the machine is a witness, not a claimant (the Lead Paper). [A]
An ask with no estimate is not guessed: it is named as U, with what would place it. The person decides; this proposes.

## Checks

- [W] iDoMath, exact algebra: swapping two neighbouring asks i and j changes the total weighted waiting by exactly w_j p_i - w_i p_j, for every value (true); the same claim with the sign reversed is false. The checker can fail.
- U by iDoMath's logic checker, [R] by hand: from that identity and w_i/p_i >= w_j/p_j with positive minutes, the swap never helps (multiply the ratio inequality by p_i p_j > 0). The checker found no form that discharges it.
- [W] `tests/`: on 300 random sets of 2 to 6 asks, the order is never beaten by any of the other orders; a control ("biggest weight first") is caught losing, so the test can fail.
- [W] Trying to break it (CHAU, 3 October): a 10-minute bot question outranked helping family move. Fixed; a test now holds it. Proximity, one of the three words, was missing; added. Both new tests were run against the old plan() in a scratch copy and failed there; they pass on this one.

## What it does not know

- U: whether following it makes a life better. Settle: use it for four weeks, log what was done and with whom, and compare promises kept and hours with close people against the four weeks before.
- U: the right weights for you. They are judgements in one settings block; change them and rerun.
- Not modelled: asks that depend on each other, asks that grow while they wait, and time that cannot be split. Smith's rule is proven for one person doing one thing at a time, all asks known at the start.

## Falsifier

If, over four weeks, the proposed order keeps fewer promises or fewer hours with close people than your own order, the
weights are wrong; if no weights do better, the method is.

## Sources, read on 3 October 2026 (at their own pages unless said)

Zhu, Yang and Hsee, The Mere Urgency Effect, Journal of Consumer Research 45(3) 2018 (search excerpt of the abstract page). Holt-Lunstad, Smith
and Layton, Social Relationships and Mortality Risk, PLoS Medicine 2010. Hall, How many hours does it take to make a
friend?, Journal of Social and Personal Relationships 36(4) 2019 (abstract). Kluger et al., A meta-analytic systematic
review and theory of the effects of perceived listening on work outcomes, Journal of Business and Psychology 2023.
Aeon, Faber and Panaccio, Does time management work? A meta-analysis, PLOS ONE 2021. Gollwitzer and Sheeran,
Implementation intentions and goal achievement, Advances in Experimental Social Psychology 38, 2006 (title page only). Smith, Various optimizers for
single-stage production, Naval Research Logistics Quarterly 1956 (via a secondary page; the identity above was checked
here).

## Correction, 8 October 2026: unknown time stays unknown

[W] An obligation with no duration was counted as zero minutes, so later asks received unsupported finish times
and deadline checks. Missing, nonpositive or nonfinite durations now leave that obligation and later finish times
unknown (`done_by_min=None`); a dated ask then has `late=None`. Undated asks still have `late=False`.
The CLI names the missing obligation estimates. Known durations still count without a stake, and the priority
rule is unchanged. Ordinary asks with unusable durations stay unmeasured.

[W] Eight regression cases failed before the fix; all 22 cases pass afterward on Windows Python, including the
existing ordering checks. U: whether following this method improves someone's life remains unmeasured.
