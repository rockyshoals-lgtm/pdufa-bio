# Note for the pdufa builder, 2026-12-14: where Google stands, and a plan to close the gap

From a separate session David asked to "figure out our rankings, give a plan and start to implement it".
This is a note, not a code change: nothing in the pipeline or the site was edited. Facts and counts only; not investment advice.

## 1. What was measured today (US Google, third-party index, not Search Console)

Source: OpenSEO project "pdufa.bio" (created today), read 2026-12-14 about 1:35 pm Pacific.

- pdufa.bio ranks for 20 Google searches, all at position 55 or deeper. Estimated search visits: about 3 a month.
- 19 of the 20 rank the home page. One inner page ranks: `/condition/cancer` for "relacorilant pdufa" (84).
- Positions: pdufa calendar 2026 (55), pdufa calendar (56, 480 searches a month), fda pdufa calendar (59, 260), upcoming pdufa dates (60), fda calendar (63, 720),
  fda approval calendar (64, 260), fda pdufa schedule (68), pdufa date (76, 1,600), what is a pdufa date (81, 390), pdufa date meaning (83, 320).
- Google does index the site: `site:pdufa.bio` returns the earnings page, the change history, the CRL pages, device approvals, the home page and others.
- Page 1 for "pdufa calendar": fdatracker.com, rttnews.com, assyro.com, biopharmcatalyst.com, app.bpiq.com, checkrare.com, biopharmawatch.com, fda.gov, marketbeat.com, en.wikipedia.org.
- Page 1 for "pdufa date" is mostly explainers: Wikipedia, fdatracker, fda.gov, ataxia.org, pharmacytimes.com, fool.com, rttnews, jjccgroup.org, bpiq, assyro.
  Google's "People also ask" there: What are the upcoming FDA approvals for 2026? How long does it take to get FDA approval? What is a complete response letter? Does PDUFA date mean approval?
- Links: 102 backlinks from 73 referring domains. The tool scores the linking domains low (most at rank 0) and the link set's spam score at 49 of 100. The site's own spam score is 2.
  Named linkers seen: llmodds.com (16 links), talkmarkets.com, bioreview.com, newdrugwatch.com, rallies.ai, theclosingprint.net.

## 2. What that says

- On-page work is already strong: `/learn/what-is-a-pdufa-date` has the question as its title and H1 and carries FAQ markup; `/calendar` has its title, H1, FAQ markup and is dated today.
  So the Google gap is not mainly a wording problem.
- The clearest gap against page 1 is links from sites Google trusts. Bing has rewarded the pages; Google is waiting for outside sites to vouch for them.
- One wording gap is real: no page has the exact words "PDUFA Calendar" at the front of its title. The home title starts "PDUFA Dates 2026-2027", `/calendar` starts "FDA Calendar 2026".
  Three of the page-1 results for "pdufa calendar" have those exact words in the title.
- Google picks the home page for the explainer searches, not the explainer page. That usually means the explainer page has too few links pointing at it with the question as the link text.

## 3. Plan, in order of expected effect for the effort

1. **Read Google's own numbers first.** David connects Google Search Console to the OpenSEO project (Search performance page of the project). Then positions, impressions and which page Google picks are free to read, and the estimates above can be replaced.
2. **Title test on the home page only** (leave `/calendar` alone, it holds the Bing position): start the home title with "PDUFA Calendar 2026-2027" and keep the rest. Check positions for "pdufa calendar" and "pdufa calendar 2026" after 14 days. Revert if either drops.
3. **Point the site's own links at the right page for each search.**
   - Every "what is a PDUFA date" mention on the home page and in the footer links to `/learn/what-is-a-pdufa-date` with those words as the link text.
   - Links that say "PDUFA calendar" go to `/calendar`; links that say "PDUFA calendar 2026" go to `/calendar/2026`.
4. **Answer the four "People also ask" questions on the explainer page**, each as its own H2 with a two-sentence sourced answer and a link to the page that holds the data
   (`/fda-approvals` or `/calendar` for upcoming approvals, `/crl/review-clock` and `/research/fda-decision-timing` for how long, `/learn/what-is-a-crl`, and the approval-rate page for "does a PDUFA date mean approval").
   Plain-language spec applies. No odds, no predictions.
5. **Earn links with the data nobody else has.** The CRL database (453 letters), the days-from-receipt-to-CRL table, the approvals-by-NDA-type counts and the dataset change history are citable.
   - A "Cite this page" line with the plain URL and the as-of date on each of those pages, and a small copy-and-paste table embed that links back.
   - A short list of 15 sites that already explain PDUFA dates or list catalysts and link out (patient groups such as the one ranking on page 1, pharmacy and trade press, biotech newsletters), with the one page each would want. David sends or approves each message; nothing is sent by an agent without his yes.
   - No paid links, no link exchanges, no comment or forum drops: those are what the spam score measures.
6. **Track 10 searches weekly** (the ten in section 1). A weekly read costs about 40 credits in OpenSEO; 363 remain.

## 4. What was done today

- OpenSEO project created for pdufa.bio (US, English). Credits used: 137 of 500 (363 remain).
- This note. No site, pipeline or data file was changed, and nothing was pushed to `main`.

## 5. Not known

- Google's real impressions and positions (Search Console is not connected to the tool yet).
- Whether the home-title change helps: it is a test, with a revert rule.
- How many of the 73 linking domains Google counts at all.
