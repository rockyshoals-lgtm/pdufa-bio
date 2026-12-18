# pdufa.bio builder: start-up brief for the search, Bing and AI-citation push

Written 2026-12-14 (Pacific) for the pdufa.bio builder session. Paste this in, or point the builder at this file.
It does not replace `START_HERE.md`, `CLAUDE.md` or `odin_cowork_dropbox/OPEN_ITEMS_FOR_BUILDER.md`. Read those first; where they disagree with this file, they win.

## 1. The job

David's targets for pdufa.bio:

- 100,000 search impressions a month.
- Number 1 on Bing for the calendar and PDUFA searches, and the same on Google.
- To be the source AI answers cite for PDUFA dates, FDA decisions and CRLs (he has said about 90% of citations).

You now have a search tool connected (the OpenSEO connector) that the earlier passes did not have. Use it to measure before and after every change, so each change is kept or reverted on numbers, not on feel.

## 2. Rules that do not bend

- **Facts only.** No odds, predictions, scores or buy and sell language anywhere on the site or in outreach. Sourced counts and as-of-dated facts are fine. Nothing that reads as investment advice.
- **Every claim carries its primary source.**
- **David's last name stays off the public site.**
- **`/calendar` holds the Bing position.** Do not change its title or H1 unless it is a measured test with a revert rule written down first.
- **`main` deploys the live site.** Follow the repository's own rule for how changes reach `main` (red team first; pipeline changes through the builder, not side commits).
- **Timestamps:** say which zone before analysing any time. This machine is Pacific.
- **Nothing is sent to an outside person or site without David's yes**, message by message. That covers outreach email, directory submissions and posts.
- **No paid links, link swaps, comment drops or forum drops.**

## 3. Where things stand (read 2026-12-14, about 1:35 pm Pacific)

These are the tool's estimates for US Google, not Google's own numbers. The full note is `odin_cowork_dropbox/2026-12-14_note_google_gap_plan_from_seo_read.md` (pull request 683).

| Search | Google position | Searches a month |
|---|---|---|
| pdufa calendar 2026 | 55 | 50 |
| pdufa calendar | 56 | 480 |
| fda pdufa calendar | 59 | 260 |
| upcoming pdufa dates | 60 | 50 |
| fda calendar | 63 | 720 |
| fda approval calendar | 64 | 260 |
| fda pdufa schedule | 68 | 110 |
| pdufa date | 76 | 1,600 |
| what is a pdufa date | 81 | 390 |
| pdufa date meaning | 83 | 320 |

- 20 ranked searches in all, every one at position 55 or deeper. 19 of the 20 land on the home page.
- Google does index the site (a `site:pdufa.bio` search returns the earnings, change-history, CRL, device and home pages).
- Links in: 102 from 73 sites. Most of those sites score at the bottom of the tool's scale, and the link set's spam score is 49 of 100. The site's own spam score is 2.
- Page 1 for "pdufa calendar": fdatracker.com, rttnews.com, assyro.com, biopharmcatalyst.com, app.bpiq.com, checkrare.com, biopharmawatch.com, fda.gov, marketbeat.com, wikipedia.
- Page 1 for "pdufa date" is mostly explainers. Google's "People also ask" there: What are the upcoming FDA approvals for 2026? How long does it take to get FDA approval? What is a complete response letter? Does PDUFA date mean approval?

**Reading of it:** the pages are already written well for these searches, and Bing rewards them. On Google the gap is trust from other sites, plus two smaller things: no title starts with the exact words "PDUFA Calendar", and Google picks the home page for explainer searches instead of the explainer page.

## 4. The tool: what is set up and what each call costs

- Connector: OpenSEO. Account: David's Gmail. Project: **pdufa.bio**, project id `6a119285-fd63-4933-aea7-e0a542ce2c6f`, market United States, English.
- **Credits: 363 left of 500.** The tool cannot buy more; that is David's call. Ask him before any batch over 2,000 credits, and with 363 left, say what you plan to spend before each paid call.
- **Not connected yet: Google Search Console and Google Analytics.** David connects them on the project's Search performance page in the tool's dashboard. Until then the Google numbers are estimates.

Free calls (use freely):

- `get_project_context` first, every session. It is the project's shared notebook and says what is connected. Write what you learn back with `update_project_context`, so the next session does not buy the same research twice.
- `get_search_console_performance`, `inspect_urls`, `list_search_console_sites`: Google's own clicks, impressions, positions and index status. Only once Search Console is connected.
- `get_google_analytics_*`: only once Analytics is connected.
- `whoami`: the credit balance.

Paid calls (measured costs from today):

- `get_ranked_keywords`: about 30 credits for the full list of ranked searches.
- `get_serp_results`: about 4 credits a search for page 1; repeating the same call within 12 hours is free.
- `get_backlinks_overview`: about 50 credits. `get_backlinks_profile` lists the individual links.
- `get_domain_overview`: 100 to 300 credits; cached 12 hours.
- Rank tracking and AI-visibility tracking: call `estimate_rank_tracker_cost` or `estimate_ai_visibility_cost` first and tell David the number before saving a schedule.
- `submit_indexnow_urls`: tells Bing a page changed. Check its cost in the tool description before the first use; the repository may already do this in its own pipeline, so do not double up.

## 5. The plan, in order

### A. Measure with Google's own numbers (first session, free once connected)

1. Ask David to connect Search Console and Analytics to the project. Until he does, carry on with B to E.
2. Once connected: pull 28 days and 3 months by query, by page, and by query plus page. Write down, for each of the ten searches in section 3, the position, impressions and which page Google picks.
3. Run `inspect_urls` on `/`, `/calendar`, `/calendar/2026`, `/learn/what-is-a-pdufa-date`, `/learn/what-is-a-crl` and the CRL pages. Note any that Google has not indexed or has pointed at another page.
4. Pull the "striking distance" list: position 5 to 20 with at least 50 impressions. Those are the cheapest wins and may not be the searches above.

### B. Google wording tests (small, each with a revert rule)

1. **Home title only:** start it with "PDUFA Calendar 2026-2027" and keep the rest. Leave `/calendar` alone. Measure "pdufa calendar" and "pdufa calendar 2026" after 14 days; revert if either drops.
2. **Send each search to its own page** with the site's own links: "what is a PDUFA date" links (home, footer, related boxes) go to `/learn/what-is-a-pdufa-date` with those words as the link text; "PDUFA calendar" links go to `/calendar`; "PDUFA calendar 2026" links go to `/calendar/2026`.
3. **Answer the four "People also ask" questions** on the explainer page: each as its own heading, a two-sentence sourced answer first, then a link to the page that holds the data. Follow the plain-language spec.

### C. Bing: hold number 1 and widen it

1. Run the repository's existing Bing rank report first and compare with the last run. Do not change what is winning.
2. Every page that changes gets submitted to Bing the same day, through the pipeline's own IndexNow step or the tool's, not both.
3. Ask David to check Bing Webmaster Tools for crawl errors and the search-performance list; add the top Bing searches that are not yet number 1 to the tracked list.

### D. AI citations

1. Build a fixed set of about 15 questions people ask an assistant, for example: what is a PDUFA date; upcoming PDUFA dates this month; which drugs received a complete response letter in 2026; how long does an FDA review take; where can I find an FDA decision calendar. `research_ai_visibility_prompts` can suggest more.
2. Get the cost with `estimate_ai_visibility_cost`, tell David, then run the check and record for each question: is pdufa.bio cited, and which sites are cited instead (`get_ai_visibility_sources`).
3. For every question where another site is cited, look at what that cited page does that ours does not: a direct answer in the first two sentences, a dated count, a table, a named primary source. Close that gap on the matching page.
4. Keep `llms.txt`, the sitemap and the "as of" dates current, and keep each key page's first paragraph a plain, complete, sourced answer. Assistants quote the first clear answer they find.
5. Re-run the same questions every two weeks and report the share of answers that cite pdufa.bio.

### E. Earn links with the data nobody else has

1. Pick the three most citable assets: the CRL database, the days-from-receipt-to-CRL table, and the approvals-by-application-type counts.
2. On each: a "Cite this page" line with the plain address and the as-of date, and a small copy-and-paste table that links back.
3. With `get_backlinks_profile` on two page-one competitors, list the sites that link to them and would plausibly link to a sourced data page: patient groups that explain PDUFA dates, pharmacy and trade press, biotech newsletters. Aim for 15 names, each with the one page it would want.
4. Draft one short, factual message for each. **David sends or approves every one.**

### F. Keep score

- Every week: the ten searches in section 3 (about 40 credits), plus Search Console once connected (free).
- Every two weeks: the AI-citation check.
- After each change: date, what changed, what was expected, the revert rule, and the number two weeks later.

## 6. First session checklist

1. Read `START_HERE.md`, `CLAUDE.md` and the open items.
2. `get_project_context`, then `whoami` for the credit balance.
3. Read the note in pull request 683 and take it into `main` the way the repository's rules say.
4. Ask David for the two connections (Search Console, Analytics) and for a look at Bing Webmaster Tools.
5. Start B1 (home title test) and B2 (link text), red teamed, with the revert rule written into the change note.
6. Get the cost estimate for the AI-citation check and put the number in front of David.
7. Write what you did and what you learned into the project context and into the handoff.

## 7. What to tell David each time

Lead with what changed and what you need from him. Then the numbers: the ten positions, impressions if connected, the AI-citation share, credits left. Say what was tested, what was not, and what is an estimate.
