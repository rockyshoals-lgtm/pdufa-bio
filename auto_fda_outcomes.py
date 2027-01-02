# -*- coding: utf-8 -*-
"""auto_fda_outcomes.py -- FDA approvals posted from the FDA's own Novel Drug Approvals list, exact matches only.

WHY (David, 2026-12-18: "automate as much as possible ... so we can use less Claude credits and still maintain our
moat"). Every approval on pdufa.bio was posted by hand: a person read the record, edited the dataset row, built the
decision page and acked the watcher leads. For one kind of approval the FDA publishes everything the post needs in a
table of its own: CDER's "Novel Drug Approvals for 2026" (No., Drug Name, Active Ingredient, Approval Date,
FDA-approved use), cached daily by sync_novel_approvals.py into _fda_novel_approvals.json. A novel drug is a new
active ingredient, so its ingredient names one application, and the table's date is the FDA's own approval date.

WHAT THIS DOES (no network; reads the cache and the dataset):

  A. POST. A pending PDUFA row (Upcoming or Under review) is marked Approved, with a decision page, only when ALL of
     these hold, and otherwise it is listed for a person and nothing is written:
       * the table's active ingredient equals an ingredient the row names (its inn, or a generic in parentheses in its
         name), compared whole after dropping salt words and the four-letter biologic suffix ("-bdux");
       * the row is an original application (app_type NDA or BLA; a supplement is never posted from this table);
       * the table's date is on or before today (Eastern) and inside the same review cycle as the row's goal date
         (goal - 180 days .. goal + 45 days; a month goal counts from the month's first and last day);
       * every pending row in that window with this ingredient has the SAME goal date (two goal dates mean two
         applications and the table does not say which one it is: Roche's giredestrant had two);
       * no decided row already records a different FDA approval day for this ingredient;
       * the row's market-cap tier is known and no decision page exists yet at its address.
     Co-listed rows (one application under two tickers, e.g. Incyte and Mirum's Atebrioz) are all posted.
  B. FILL. A decided Approved row that has no FDA record of its action day yet (or is excluded because its day was
     only an announcement) gets the table's date as its FDA action date when that date is on or before the day the
     row was announced and no more than 10 days earlier (sync_fda_action_dates.py's rule for Drugs@FDA), and no other
     decided row of the ingredient already holds that date.
  C. CONFLICT. A decided row whose FDA action day differs from the table's date by 45 days or less, for an original
     application, when no other row of the ingredient holds the table's date: listed for a person, nothing changed.
     A row whose _d.fda_list_date_reviewed equals the table's date was already re-read by a person and is not listed.

Every post and every listed item is printed with a marker the review-issue step greps for:
"FDA OUTCOME AUTO-POSTED" (posted; a person glances at it, per the Nov 27 red-team SOP) and
"FDA OUTCOME NEEDS A HUMAN" (not posted). CRLs, supplements and CBER products are never posted here.

    python auto_fda_outcomes.py [--dry-run] [--today YYYY-MM-DD]
Facts only; not investment advice. Dates are Eastern calendar days (RULE 1).
"""
import argparse
import datetime as dt
import html
import io
import json
import os
import re
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:  # noqa: BLE001
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
DATASET = os.path.join(SITE, "api", "v1", "dataset.mjs")
NOVEL = os.path.join(HERE, "_fda_novel_approvals.json")
CONFIRMED = os.path.join(HERE, "_drug_approvals_confirmed.json")
MARK_POST = "FDA OUTCOME AUTO-POSTED"
MARK_HUMAN = "FDA OUTCOME NEEDS A HUMAN"
WIN_BEFORE, WIN_AFTER = 180, 45     # same review cycle as watch_fda_approvals.py: a match here is at least LISTED
POST_BEFORE = 60                    # ... but only an approval no more than 60 days before the goal is POSTED (red team
                                    # 2026-12-18: an earlier approval of the same ingredient that the dataset never
                                    # tracked must not land on a later application's row)
MAX_LAG = 10                        # sync_fda_action_dates.py: an announcement trails the FDA action by <= 10 days
CONFLICT_DAYS = 45
CAPS = {"Large", "Mid", "Small", "Micro", "Nano"}
A = 'rel="noopener" style="color:#e3ba5e"'
SALT = {"hydrochloride", "dihydrochloride", "hydrobromide", "sodium", "disodium", "potassium", "calcium", "magnesium",
        "acetate", "mesylate", "dimesylate", "tartrate", "bitartrate", "citrate", "maleate", "succinate", "sulfate",
        "phosphate", "besylate", "fumarate", "tosylate", "monohydrate", "anhydrous", "hemifumarate", "decanoate"}
FORM = {"injection", "inhalation", "tablet", "tablets", "capsule", "capsules", "oral", "solution", "subcutaneous",
        "intravenous", "topical", "ophthalmic", "suspension", "cream", "gel", "patch", "for"}
SUPPL = re.compile(r"\bS-\d|\bSUPPL|supplement", re.I)


def norm_ing(s):
    """'ianalumab-bdux' -> {'ianalumab'}; 'cefepime and zidebactam' -> {'cefepime', 'zidebactam'};
    'enlicitide decanoate' -> {'enlicitide'}. A frozenset, compared whole."""
    s = str(s or "").lower().strip()
    s = re.sub(r"-[a-z]{4}\b", "", s)                      # FDA biologic suffix
    out = set()
    for part in re.split(r"\s*(?:,|;|/|\+|\band\b|\bwith\b)\s*", s):
        words = [w for w in re.findall(r"[a-z0-9]+(?:-[a-z0-9]+)*", part) if w not in SALT and w not in FORM]
        if words:
            out.add(" ".join(words))
    return frozenset(out)


def row_ings(r):
    d = r.get("_d") or {}
    out = set()
    if d.get("inn"):
        out.add(norm_ing(d["inn"]))
    name = str(r.get("name") or "")
    drug = re.split(r"\s+-\s+", name)[0]               # "Brand (generic) - (TRIAL)": the drug part
    outside = re.sub(r"\([^)]*\)", " ", drug)
    if re.search(r"\s(\+|plus|with|and|vs\.?|versus)\s|,", outside, re.I):
        return out - {frozenset()}       # a combination row: only its own stated ingredient counts
    for par in re.findall(r"\(([^)]+)\)", drug):
        if not re.match(r"\s*(\+|plus\b|with\b|and\b|in combination\b|combined\b)", par, re.I):
            out.add(norm_ing(par))
    out.add(norm_ing(outside))                          # "Lorundrostat", "Tebipenem HBr"
    out.discard(frozenset())
    return out


def iso(s):
    try:
        return dt.date.fromisoformat(str(s)[:10])
    except ValueError:
        return None


def window(r):
    """(lo, hi) action days that belong to this row's review cycle, or None for a coarse goal date."""
    g = iso(r.get("d"))
    if not g:
        return None
    p = period(r)
    if not p or r.get("dp") not in ("day", "month"):
        return None
    return p[0] - dt.timedelta(days=WIN_BEFORE), p[1] + dt.timedelta(days=WIN_AFTER)


def period(r):
    """(first, last) day of the row's goal period: the day, the month, the quarter or the year."""
    g = iso(r.get("d"))
    dp = r.get("dp")
    if not g:
        return None
    if dp == "day":
        return g, g
    if dp == "month":
        first = g.replace(day=1)
    elif dp == "quarter":
        first = g.replace(month=(g.month - 1) // 3 * 3 + 1, day=1)
    elif dp == "year":
        first = g.replace(month=1, day=1)
    else:
        return None
    months = {"month": 1, "quarter": 3, "year": 12}[dp]
    y, m = divmod(first.month - 1 + months, 12)
    return first, dt.date(first.year + y, m + 1, 1) - dt.timedelta(days=1)


MONTHS = {m: i for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july", "august",
                                       "september", "october", "november", "december"], 1)}


def disclosed_on(r):
    """The day the row's goal-date source is dated, when its label names one ('... press release 2026-10-21',
    '8-K filed November 3, 2026'). A goal disclosed AFTER an approval belongs to a later application."""
    s = str((r.get("_d") or {}).get("source") or "")
    found = [iso(m.group(0)) for m in re.finditer(r"\b20\d\d-\d\d-\d\d\b", s)]
    for m in re.finditer(r"\b(" + "|".join(MONTHS) + r")\s+(\d{1,2}),\s*(20\d\d)\b", s, re.I):
        try:
            found.append(dt.date(int(m.group(3)), MONTHS[m.group(1).lower()], int(m.group(2))))
        except ValueError:
            pass
    goal = iso(r.get("d"))
    found = [d for d in found if d and d != goal]      # "PDUFA 2026-12-20 per 10-Q filed 2026-08-01": the 10-Q day
    return min(found) if found else None


def action_day(r):
    d = r.get("_d") or {}
    return iso(d.get("fda_action_date")) or iso(r.get("dcd"))


def is_pending(r):
    return r.get("type") == "PDUFA" and str(r.get("st")) in ("Upcoming", "Under review")


def is_approved(r):
    return r.get("type") == "PDUFA" and str(r.get("st")) == "Decided" and r.get("oc") == "Approved"


def mdy(d):
    return f"{d.strftime('%B')} {d.day}, {d.year}"


def short(d):
    return f"{d.strftime('%b')} {d.day}, {d.year}"


def plan(rows, novel_rows, today, page_exists=lambda slug: False):
    """Pure. Returns (posts, fills, review): posts = [(entry, [row, ...])], fills = [(entry, row)],
    review = [line, ...]. Nothing is written here."""
    posts, fills, review = [], [], []
    pdufa = [r for r in rows if r.get("type") == "PDUFA"]
    for e in novel_rows:
        ad = iso(e.get("date"))
        ing = norm_ing(e.get("ingredient"))
        if not ad or not ing or ad > today:
            continue
        mine = [r for r in pdufa if ing in row_ings(r)]
        if not mine:
            continue
        tag = f"{e.get('brand')} ({e.get('ingredient')}), FDA novel approval no. {e.get('n')} dated {ad.isoformat()}"
        if not (str(e.get("brand") or "").strip() and str(e.get("use") or "").strip()
                and re.fullmatch(r"\d+", str(e.get("n") or "").strip())):
            review.append(f"*** {MARK_HUMAN}: the cached FDA list row for {tag} is missing its brand, use or "
                          f"number; rows {', '.join(r['id'] for r in mine)} were not checked against it. ***")
            continue
        other = [r for r in mine if r.get("st") == "Decided" and r.get("oc") != "Approved"
                 and window(r) and window(r)[0] <= ad <= window(r)[1]]
        for r in other:
            review.append(f"*** {MARK_HUMAN}: {r['id']} is recorded as {r.get('oc') or 'decided'}, but the FDA's "
                          f"Novel Drug Approvals list holds {tag} in the same review cycle. Re-read both; nothing "
                          f"was changed.")
        decided = [r for r in mine if is_approved(r)]
        same_day = [r for r in decided if action_day(r) == ad]

        # B / C: decided rows
        for r in decided:
            if r in same_day:
                continue
            d = r.get("_d") or {}
            held, dcd = iso(d.get("fda_action_date")), iso(r.get("dcd"))
            original = not SUPPL.search(str(d.get("fda_action_record") or "")) and \
                str(d.get("app_type") or "") not in ("sNDA", "sBLA")
            if (not held or d.get("decision_date_unsourced")) and dcd and not d.get("fda_action_source_url") \
                    and dcd - dt.timedelta(days=MAX_LAG) <= ad <= dcd and not same_day and original:
                fills.append((e, r))
            elif (not same_day and original and (held or dcd)
                  and abs(((held or dcd) - ad).days) <= CONFLICT_DAYS
                  and str(d.get("fda_list_date_reviewed") or "") != ad.isoformat()):
                # fda_list_date_reviewed (2026-12-19): a person re-read both and kept the row's day; the row's
                # decision_note says why. Only that exact list date is quieted; a new list date is listed again.
                review.append(f"*** {MARK_HUMAN}: {r['id']} records the FDA action on {(held or dcd).isoformat()} "
                              f"({d.get('fda_action_record') or d.get('decision_source') or 'its source'}), but the "
                              f"FDA's Novel Drug Approvals list dates {tag}. Re-read both; nothing was changed.")

        # A: pending rows
        pend = [r for r in mine if is_pending(r)]
        inwin = [r for r in pend if window(r) and window(r)[0] <= ad <= window(r)[1]]
        coarse = [r for r in pend if not window(r) and period(r)
                  and period(r)[0] - dt.timedelta(days=POST_BEFORE) <= ad <= period(r)[1] + dt.timedelta(days=WIN_AFTER)]
        for r in coarse:
            review.append(f"*** {MARK_HUMAN}: {r['id']} (goal {r.get('d')}, precision {r.get('dp')}) names the "
                          f"ingredient of {tag}; its goal date is too coarse to tie the approval to it. Not posted.")
        if not inwin:
            continue
        if other:
            continue
        if decided and not same_day:
            review.append(f"*** {MARK_HUMAN}: {tag} matches pending row(s) {', '.join(r['id'] for r in inwin)}, but "
                          f"{', '.join(r['id'] for r in decided)} already records a different approval day for this "
                          f"ingredient. Not posted.")
            continue
        if same_day:
            goals = {str(r.get("d")) for r in same_day}
            inwin = [r for r in inwin if str(r.get("d")) in goals]   # a co-listing of the posted application
            if not inwin:
                continue
        goals = sorted({(str(r.get("d")), r.get("dp")) for r in inwin})
        if len(goals) > 1:
            review.append(f"*** {MARK_HUMAN}: {tag} could be any of {len(inwin)} pending rows with different goal "
                          f"dates ({', '.join(r['id'] for r in inwin)}); the FDA's list does not say which. Not posted.")
            continue
        bad = []
        tks = [str(r.get("t") or "").upper() for r in inwin]
        if len(set(tks)) < len(tks):
            bad.append("two of these rows have the same ticker, so they are two applications, not co-listed partners")
        first = period(inwin[0])[0]
        if ad < first - dt.timedelta(days=POST_BEFORE):
            bad.append(f"the approval is {(first - ad).days} days before the goal date, earlier than an automatic post "
                       f"allows ({POST_BEFORE} days), so it may be an earlier application")
        for r in inwin:
            at = (r.get("_d") or {}).get("app_type")
            if at not in ("NDA", "BLA"):
                bad.append(f"{r['id']} is a {at or 'filing of unstated type'}, not an original NDA or BLA")
            dsc = disclosed_on(r)
            if dsc and dsc > ad:
                bad.append(f"{r['id']}'s goal date was disclosed on {dsc.isoformat()}, after this approval, so it "
                           f"belongs to a later application")
            if r.get("cap") not in CAPS:
                bad.append(f"{r['id']} has no market-cap tier")
            slug = f"{str(r.get('t') or '').upper()}-{ad.isoformat()}"
            if page_exists(slug):
                bad.append(f"/fda-decision/{slug} already exists")
        if bad:
            review.append(f"*** {MARK_HUMAN}: {tag} matches {', '.join(r['id'] for r in inwin)}, but "
                          f"{'; '.join(bad)}. Not posted.")
            continue
        posts.append((e, inwin))
    return posts, fills, review


def margin(r, ad):
    """'4 days before its November 27, 2026 PDUFA goal date' / None for an approval inside a month goal."""
    g = iso(r.get("d"))
    if r.get("dp") == "month" and g:
        first, last = period(r)
        mon = first.strftime("%B %Y")
        if ad < first:
            n = (first - ad).days
            return f"{n} day{'s' if n != 1 else ''} before the start of its {mon} PDUFA goal month"
        if ad > last:
            n = (ad - last).days
            return f"{n} day{'s' if n != 1 else ''} after the end of its {mon} PDUFA goal month"
        return None
    if r.get("dp") != "day" or not g:
        return None
    gap = (g - ad).days
    import goal_wording as _gw
    _eb = _gw.expected_by_day(r)
    if _eb:
        # 2027-01-02 (OMW): the company only said it expected a decision by this day
        ph = f"the {mdy(g)} date {_eb['who']} expected a decision by"
        if gap == 0:
            return f"on {ph}"
        n = abs(gap)
        return f"{n} day{'s' if n != 1 else ''} {'before' if gap > 0 else 'after'} {ph}"
    if gap == 0:
        return f"on its {mdy(g)} PDUFA goal date"
    n = abs(gap)
    return f"{n} day{'s' if n != 1 else ''} {'before' if gap > 0 else 'after'} its {mdy(g)} PDUFA goal date"


def post_row(r, e, now):
    """Mutate the dataset row and return the decision-page spec. Every new fact is a cell of the FDA's table."""
    ad = iso(e["date"])
    brand, ing, use, n = str(e["brand"]).strip(), str(e["ingredient"]).strip(), str(e.get("use") or "").strip(), e["n"]
    tk = str(r["t"]).upper()
    slug = f"{tk}-{ad.isoformat()}"
    src = (json.load(io.open(NOVEL, encoding="utf-8")).get("source") if os.path.exists(NOVEL) else None) or \
        "https://www.fda.gov/drugs/novel-drug-approvals-fda/novel-drug-approvals-2026"
    label = f"FDA, Novel Drug Approvals for {ad.year} (no. {n}, {brand})"
    d = r.setdefault("_d", {})
    company = str(r.get("company") or "").strip()
    goal_src, goal_url = d.get("source"), d.get("source_url")
    m = margin(r, ad)
    if m or r.get("dp") != "month":
        timing = m
    else:
        timing = (f"within its {iso(r['d']).strftime('%B %Y')} PDUFA goal month; the goal date was disclosed as a "
                  f"month, so no early or late margin is published")
    quote = f"{n}. {brand} | {ing} | {ad.month}/{ad.day}/{ad.year} | {use}"
    r.update({"st": "Decided", "oc": "Approved", "dcd": ad.isoformat(), "url": f"/fda-decision/{slug}", "ua": now})
    d.setdefault("brand", brand)
    d.setdefault("inn", ing)
    d.update({
        "approved_use": use,
        "decision_source": label, "decision_source_url": src, "decision_quote": quote,
        "decision_note": (f"The FDA's Novel Drug Approvals for {ad.year} list records {brand} ({ing}) as approved on "
                          f"{mdy(ad)}, {timing}. This row was updated from that list; the sponsor's own announcement "
                          f"had not been read when it was."),
        "fda_action_date": ad.isoformat(), "fda_action_source_url": src, "fda_action_record": label,
        "seo_desc": (f"The FDA approved {brand} ({ing}) on {short(ad)}, per the FDA's Novel Drug Approvals list. "
                     f"FDA-approved use: {use[:1].lower() + use[1:] if re.match(r'(To|For) ', use) else use}"
                     f"{'' if use.endswith('.') else '.'}"),
        "auto_posted": {"by": "auto_fda_outcomes.py", "at": now, "from": "FDA Novel Drug Approvals list"},
    })
    d.pop("decision_date_unsourced", None)
    d.pop("days_to_decision", None)
    goal_cite = (f' (goal date source: <a href="{html.escape(goal_url)}" {A}>'
                 f'{html.escape(str(goal_src or "source"))}</a>)' if goal_url else "")
    spec = {
        "ticker": tk, "date": ad.isoformat(), "outcome": "Approved", "no_prices": True,
        "drug": html.escape(f"{brand} ({ing})"),
        "indication": html.escape(use or str(d.get("indication") or "")),
        "company": html.escape(company), "cap": r["cap"],
        "headline": html.escape(f"The FDA approved {brand} ({ing}) on {mdy(ad)}, per the FDA's Novel Drug Approvals "
                                f"for {ad.year} list, which gives its approved use as: {use}"),
        "h1": (f'{html.escape(brand)} ({html.escape(ing)}) <span class="g">FDA approval</span>: {short(ad)}'),
        "pdufa_note": (f'The FDA\'s <a href="{src}" {A}>Novel Drug Approvals for {ad.year}</a> list records '
                       f'{html.escape(brand)} ({html.escape(ing)}) as novel drug approval no. {n}, approved on '
                       f'{mdy(ad)}, with the FDA-approved use "{html.escape(use)}". The approval came '
                       f'{html.escape(timing)}{goal_cite}. This page '
                       f'was posted from the FDA\'s list; the sponsor\'s own announcement had not been read '
                       f'when it was published.'),
        "source": src, "source_label": html.escape(label),
    }
    return slug, spec


def fill_row(r, e):
    sys.path.insert(0, HERE)
    import sync_fda_action_dates as S  # noqa: E402
    ad = iso(e["date"])
    label = f"FDA, Novel Drug Approvals for {ad.year} (no. {e['n']}, {e['brand']})"
    src = "https://www.fda.gov/drugs/novel-drug-approvals-fda/novel-drug-approvals-2026"
    if os.path.exists(NOVEL):
        src = json.load(io.open(NOVEL, encoding="utf-8")).get("source") or src
    return S.apply_found(r, ad.isoformat(), src, label, "the FDA's Novel Drug Approvals list")


def drug_slug(r, e):
    # 2026-12-19 (Glemway = semaglutide and cagrilintide): a combination's single ingredient has its own drug page
    # (/drug/cagrilintide is the monotherapy), so a combination never confirms a one-ingredient page; it returns None
    # and the approval is confirmed by hand on the combination's own page.
    if len(norm_ing(e.get("ingredient"))) > 1:
        return None
    for s in [e.get("ingredient"), (r.get("_d") or {}).get("inn")]:
        for part in norm_ing(s):
            slug = re.sub(r"[^a-z0-9]+", "-", part).strip("-")
            if slug and os.path.isdir(os.path.join(SITE, "drug", slug)):
                return slug
    return None


def eastern_today():
    try:
        from zoneinfo import ZoneInfo
        return dt.datetime.now(ZoneInfo("America/New_York")).date()
    except Exception:  # noqa: BLE001
        return (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=5)).date()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--today")
    a = ap.parse_args()
    today = iso(a.today) if a.today else eastern_today()
    if not os.path.exists(NOVEL):
        print(f"*** {MARK_HUMAN}: _fda_novel_approvals.json is missing; nothing checked ***")
        return 0
    novel = json.load(io.open(NOVEL, encoding="utf-8"))
    src = io.open(DATASET, encoding="utf-8").read()
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    asc = src[i:j] == json.dumps(rows, indent=1, ensure_ascii=True)
    exists = lambda slug: os.path.exists(os.path.join(SITE, "fda-decision", slug, "index.html"))  # noqa: E731
    posts, fills, review = plan(rows, novel.get("rows") or [], today, exists)
    now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    print(f"FDA novel approvals list: {len(novel.get('rows') or [])} rows, read {novel.get('read_at')} "
          f"(FDA page current as of {novel.get('fda_content_current_as_of')}); today {today} ET")

    read = iso(novel.get("read_at"))
    if str(novel.get("year")) != str(today.year):
        review.append(f"*** {MARK_HUMAN}: the cached FDA list is the {novel.get('year')} list and it is now "
                      f"{today.year}; set YEAR in sync_novel_approvals.py so new approvals are read again. ***")
    elif not read or (today - read).days > 3:
        review.append(f"*** {MARK_HUMAN}: the FDA's Novel Drug Approvals list was last read {novel.get('read_at')}; "
                      f"approvals since then are not being checked. ***")
    built = []
    if posts:
        sys.path.insert(0, HERE)
        import build_decision_page as bdp  # noqa: E402
        px = {}
        for e, rs in posts:
            for r in rs:
                before = json.dumps(r)
                slug, spec = post_row(r, e, now)
                try:
                    bdp.build(spec, px, write=False)          # render first: a failed build writes nothing
                except Exception as ex:  # noqa: BLE001
                    r.clear(); r.update(json.loads(before))
                    review.append(f"*** {MARK_HUMAN}: {r['id']} matched {e['brand']} but its page did not build "
                                  f"({ex}). Not posted.")
                    continue
                built.append((r, e, slug, spec))
    for e, r in fills:
        ch = fill_row(r, e) if not a.dry_run else ["(dry run)"]
        print(f"  {r['id']}: FDA action date {e['date']} from the FDA's Novel Drug Approvals list "
              f"(no. {e['n']}, {e['brand']}) {'-> ' + ','.join(ch) if ch else '(no change)'}")
    for r, e, slug, spec in built:
        print(f"*** {MARK_POST}: {r['id']} -> /fda-decision/{slug}: {e['brand']} ({e['ingredient']}) approved "
              f"{e['date']} per the FDA's Novel Drug Approvals list (no. {e['n']}). Glance at the page. ***")
    for line in review:
        print(line)

    if a.dry_run or not (built or fills):
        print(f"auto FDA outcomes: {len(built)} posted, {len(fills)} action date(s) filled, "
              f"{len(review)} for a person{' (dry run: nothing written)' if a.dry_run else ''}")
        return 0
    if built:
        import build_decision_page as bdp  # noqa: E402
        for r, e, slug, spec in built:
            bdp.build(spec, {})
        conf = json.load(io.open(CONFIRMED, encoding="utf-8"))
        for r, e, slug, spec in built:
            ds = drug_slug(r, e)
            if ds and not any(x.get("slug") == ds and x.get("date") == e["date"] for x in conf["approvals"]):
                conf["approvals"].append({"slug": ds, "date": e["date"], "brand": e["brand"],
                                          "source": r["_d"]["decision_source_url"], "by": "auto_fda_outcomes.py"})
        io.open(CONFIRMED, "w", encoding="utf-8").write(json.dumps(conf, indent=1, ensure_ascii=False) + "\n")
    io.open(DATASET, "w", encoding="utf-8").write(src[:i] + json.dumps(rows, indent=1, ensure_ascii=asc) + src[j:])
    print(f"auto FDA outcomes: {len(built)} posted, {len(fills)} action date(s) filled, {len(review)} for a person")
    return 0


if __name__ == "__main__":
    sys.exit(main())
