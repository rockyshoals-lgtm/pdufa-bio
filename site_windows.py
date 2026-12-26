# -*- coding: utf-8 -*-
"""ONE OWNER for how a non-day PDUFA date is written, everywhere on the site.

Audit 2026-09-14 item 5: "Every value that appears on more than one surface needs a single owner
and a cross-surface equality check in CI." This is that owner for the goal-date window.

WHY IT WAS NEEDED. On 09-10 twelve year-end rows lost a manufactured day. The calendar learned;
the event pages did not, and kept "Dec 31 2026" in their <title>, meta description, FAQ answer
and Event schema. Worse, the calendar disagreed with ITSELF: the same four events rendered as
"Dec 2026" on /calendar/2026/december and "Q4 2026 (est.)" on /calendar. One event, two labels,
both live, because two renderers each formatted the date their own way.

THE RULE. A window label is a function of the dataset row and nothing else:
    month   -> "Dec 2026"          (we know the month; say the month)
    quarter -> "Q3 2026"
    year    -> "2026"
    day     -> the ISO day, unchanged
An UNBACKED page -- one with no dataset row behind it at all -- has no window to derive, and
that absence is the finding, not something to paper over with a prettier string. Those get
UNSOURCED_LABEL and are expected to say so in words.

Every renderer imports from here. A renderer that formats its own is the defect.
"""
import datetime as dt

MON = ["", "Jan", "Feb", "Mar", "Apr", "May", "Jun",
       "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
MON_FULL = ["", "January", "February", "March", "April", "May", "June", "July",
            "August", "September", "October", "November", "December"]

#: what a page says when NO dataset row backs it and no source states a date
UNSOURCED_LABEL = "Date not sourced"
NOT_ANNOUNCED_LABEL = "Not announced"   # 2026-11-10: _d.goal_date == "not announced" (sponsor states none; David's ruling on NVO)


def _not_announced(row):
    return str((row.get("_d") or {}).get("goal_date") or "").lower() == "not announced"


def _ym(row):
    dm = str(row.get("dm") or "")
    if len(dm) >= 7:
        return int(dm[:4]), int(dm[5:7])
    d = str(row.get("d") or "")
    if len(d) >= 7:
        return int(d[:4]), int(d[5:7])
    return None, None


def window_label(row):
    """Short label, e.g. 'Dec 2026' / 'Q4 2026' / '2026' / '2026-11-30'."""
    if _not_announced(row):
        return NOT_ANNOUNCED_LABEL
    dp = str(row.get("dp") or "day")
    y, m = _ym(row)
    if dp == "day":
        return str(row.get("d") or "")
    if y is None:
        return UNSOURCED_LABEL
    if dp == "quarter":
        return f"Q{(m - 1) // 3 + 1} {y}"
    if dp == "year":
        return str(y)
    return f"{MON[m]} {y}"


def readout_window_words(row):
    """2026-12-26 (red team, PR 985): a readout the company guided across two years ("late Q4 2027/early Q1 2028",
    Sabre; "late 2027 or early 2028", Spyre) is keyed to its window's end at year precision, so window_label prints
    the later year alone ("2028") and drops the company's earlier year. Its own words, when the row stores a
    two-year window and a label; else None."""
    dd = row.get("_d") or {}
    gw = str(dd.get("guided_window") or "")
    gl = str(dd.get("guided_label") or "").strip()
    if (row.get("type") == "Readout" and str(row.get("dp") or "") == "year" and dd.get("guided_precision") == "window"
            and gl and len(gw) == 22 and gw[10:12] == ".." and gw[:4] != gw[12:16]):
        return gl[:1].upper() + gl[1:]
    return None


def window_label_long(row):
    """Prose form for body copy, e.g. 'December 2026' / 'the fourth quarter of 2026'."""
    if _not_announced(row):
        return "not announced"
    dp = str(row.get("dp") or "day")
    y, m = _ym(row)
    if dp == "day":
        d = str(row.get("d") or "")
        if len(d) == 10:
            return f"{MON_FULL[int(d[5:7])]} {int(d[8:10])}, {y}"
        return d
    if y is None:
        return UNSOURCED_LABEL.lower()
    if dp == "quarter":
        nth = {1: "first", 2: "second", 3: "third", 4: "fourth"}[(m - 1) // 3 + 1]
        return f"the {nth} quarter of {y}"
    if dp == "year":
        return str(y)
    return f"{MON_FULL[m]} {y}"


def window_span(row):
    """(startDate, endDate) for Event schema. A window is a span, not a point."""
    dp = str(row.get("dp") or "day")
    y, m = _ym(row)
    if dp == "day":
        d = str(row.get("d") or "")
        return d, d
    if y is None:
        return None, None
    if dp == "year":
        # 2026-12-25 (OMW readout check): a readout guided for the first half ("first half of 2027", "1H27", "H1
        # 2027", "mid-year 2027") is stored as year precision keyed on June 30, its last day, as every half and year
        # readout is keyed; all 114 such rows on that day carry first-half wording. Its Event span ends there, not
        # on December 31. (PDUFA rows keyed June 30 with year precision are unannounced resubmission windows: unchanged.)
        if row.get("type") == "Readout" and str(row.get("d") or "")[5:10] == "06-30":
            return f"{y}-01-01", f"{y}-06-30"
        # 2026-12-25: a readout guided across two years ("late 2027 or early 2028") keeps its stated window, which
        # holds the keyed day; 2028 alone would drop late 2027 (Spyre SKYLIGHT, BridgeBio FORTIFY).
        dd = row.get("_d") or {}
        # 2026-12-26 (red team, PR 982): a PDUFA goal the sponsor stated as a half ("first half of 2027"; AstraZeneca
        # efzimfotase) carries _d.goal_date "H1 2027 ..." and is keyed June 30 with year precision; its span is that
        # half. Unannounced resubmission windows keyed June 30 carry goal_date "not announced" and keep the year.
        gd = str(dd.get("goal_date") or "")[:2].upper()
        if row.get("type") == "PDUFA" and gd == "H1" and str(row.get("d") or "")[5:10] == "06-30":
            return f"{y}-01-01", f"{y}-06-30"
        if row.get("type") == "PDUFA" and gd == "H2" and str(row.get("d") or "")[5:10] == "12-31":
            return f"{y}-07-01", f"{y}-12-31"
        gw = str(dd.get("guided_window") or "")
        if (row.get("type") == "Readout" and dd.get("guided_precision") == "window" and len(gw) == 22
                and gw[10:12] == ".." and gw[:10] <= str(row.get("d") or "") <= gw[12:]):
            return gw[:10], gw[12:]
        return f"{y}-01-01", f"{y}-12-31"
    if dp == "quarter":
        q = (m - 1) // 3 + 1
        s = (q - 1) * 3 + 1
        e = s + 2
    else:
        s = e = m
    last = (dt.date(y + (e == 12), (e % 12) + 1, 1) - dt.timedelta(days=1)).day
    return f"{y}-{s:02d}-01", f"{y}-{e:02d}-{last:02d}"


def is_day(row):
    return str(row.get("dp") or "day") == "day"


def earliness_allowed(row):
    """May a page say "N days early" for this row?

    Audit 2026-09-14 P0-C. We published "82 Days Early" in the <title> of
    /fda-decision/BAYRY-2026-09-09, measured against a November 30 goal date that the SAME PAGE
    said was never sourced. The page contradicted itself, and 82 days would have been the
    second-largest early margin on the site.

    The rule already governs the timing statistic (build_early_decisions gates on dp == "day"
    after the 09-10 pass). It has to govern the renderers too, or the number simply reappears one
    layer up -- which is precisely what happened. An unsourced goal rounded to a late day
    produces, by construction, the largest possible earliness in the most flattering direction.

    THE TEST IS PRECISION, AND ONLY PRECISION. My first version also demanded `_d.source_url`,
    which sounds stricter and better and is neither: 25 of the 30 day-precision decided rows have
    no source_url merely because that field has not been back-filled, so the rule would have
    stripped the earliness figure from almost the whole archive -- REGN, RARE, BMY, MRK and the
    rest -- while /research/fda-decision-timing went on counting all 30. That is a NEW
    cross-surface contradiction introduced while fixing one, which is the opposite of the job.

    Precision already carries the meaning. The 09-10 pass did not annotate unsourceable days, it
    DOWNGRADED them: a goal we cannot trace to a filing stops being `dp: "day"` and becomes a
    month, quarter or year. So `dp == "day"` is exactly the statement "we stand behind this day",
    and it is the same gate build_early_decisions.collect() uses. One rule, one meaning.

    TWO MORE GATES, BOTH PROVENANCE (2026-09-18 and 2026-09-20). A margin is a difference of
    two dates, and either side can be the one we do not actually hold:
      _d.goal_unsourced            the goal date was never sponsor-stated (MRK Lipfendra, OTSKY
                                   centanafadine: the action date had been copied into the goal
                                   field). Excluded from the statistic on 09-18; now excluded
                                   from every renderer by the same function.
      _d.decision_date_unsourced   the DECISION date is the sponsor's announcement day and the
                                   document does not state when the FDA acted (TLX Pixclara,
                                   audit 09-20 P0-A: goal Friday 09-11, announcement Monday
                                   09-14 -- the most common approval pattern there is, and a
                                   "+3 days late" measured against it is not a measurement).
    build_early_decisions.collect() had grown its own goal_unsourced check while this function
    did not have one; that is two owners. This is the only one now.
    """
    d = row.get("_d") or {}
    return is_day(row) and not d.get("goal_unsourced") and not d.get("decision_date_unsourced")


def earliness_refusal(row):
    """The sentence a page uses instead of a number, saying why."""
    d = row.get("_d") or {}
    if not is_day(row):
        return ("We do not state how early this decision was: the goal date we hold for it is "
                "a window, not a day, so there is no day to measure against.")
    if d.get("decision_date_unsourced"):
        return ("We do not state how early or late this decision was: the date we hold is the "
                "day the sponsor announced the approval, and its announcement does not state "
                "the day the FDA acted. A margin needs both days from a document that states "
                "them; it will be published if the FDA's letter or Drugs@FDA supplies the action "
                "date.")
    return ("We do not state how early this decision was: the goal date we had carried for it "
            "was never sourced to a filing or company release, and an unsourced goal cannot "
            "measure earliness.")


# 2026-10-09 (audit P0, MRK I-DXd): a PDUFA row leaves every "pending / next / still ahead" surface
# when the FDA has decided it OR the sponsor has withdrawn the application. Withdrawn is not a
# decision: it has no outcome, no decision date, and never enters the timing statistic.
CLOSED_STATES = ("decided", "withdrawn")


def is_withdrawn(row):
    return str((row or {}).get("st") or "").lower() == "withdrawn"


def is_closed(row):
    """True when the row is no longer pending: decided by the FDA or withdrawn by the sponsor."""
    return str((row or {}).get("st") or "").lower() in CLOSED_STATES
