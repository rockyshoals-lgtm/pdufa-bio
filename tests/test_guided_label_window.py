"""Guard (2026-11-29): a company-guided readout tied to a named meeting prints the meeting's dates on /readouts
("Dec 6–9, 2026"), not just its month, and never a single invented day; month, quarter and year rows are unchanged."""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def main():
    from build_guided_readouts import label
    W = {"guided_precision": "window"}
    cases = [
        # the organizer's dates are on the row: print them
        (("2026-12-09", "month", dict(W, guided_window="2026-12-06..2026-12-09",
            meeting_dates="whinnovations.com states the meeting is December 6-9, 2026")), "Dec 6\u20139, 2026"),
        (("2026-12-15", "month", dict(W, guided_window="2026-12-12..2026-12-15",
            date_quote="taking place December 12\u201315, 2026, in New Orleans")), "Dec 12\u201315, 2026"),
        # a window we derived from looser words: the company's words, never a day range it did not state
        (("2026-12-15", "month", dict(W, guided_window="2026-12-01..2026-12-15",
            guidance_text="in the first half of December 2026.", guided_label="first half of December 2026")),
         "Dec 2026"),
        # sources state another range (AES December 4 - 8) than the stored one: month only
        (("2026-12-07", "month", dict(W, guided_window="2026-12-05..2026-12-07",
            guidance_text="taking place December 4 \u2013 8, 2026")), "Dec 2026"),
        # malformed or inconsistent windows fall through, never crash or print an impossible day
        (("2026-02-28", "month", dict(W, guided_window="2026-02-30..2026-02-31", guidance_text="February 30-31")),
         "Feb 2026"),
        (("2026-12-09", "month", dict(W, guided_window="2026-13-01..2026-13-02")), "Dec 2026"),
        (("2026-12-31", "month", dict(W, guided_window="2026-12-06..2026-12-09",
            meeting_dates="December 6-9, 2026")), "Dec 2026"),
        # cross-month window, month, quarter: unchanged
        (("2027-01-31", "year", dict(W, guided_window="2026-11-25..2027-01-31",
            guided_label="by the end of January 2027")), "By the end of January 2027"),
        (("2026-12-31", "month", {"guided_precision": "month", "guided_window": "2026-12"}), "Dec 2026"),
        (("2027-03-31", "quarter", {"guided_precision": "quarter", "guided_window": "2027-Q1"}), "Q1 2027"),
    ]
    bad = [f"{args} -> {label(*args)!r}, want {want!r}" for args, want in cases if label(*args) != want]
    if bad:
        print("FAIL --", "; ".join(bad)); sys.exit(1)
    print("OK -- meeting windows print their dates; month, quarter and cross-month windows unchanged.")


if __name__ == "__main__":
    main()
