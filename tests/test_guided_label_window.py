"""Guard (2026-11-29): a company-guided readout tied to a named meeting prints the meeting's dates on /readouts
("Dec 6–9, 2026"), not just its month, and never a single invented day; month, quarter and year rows are unchanged."""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def main():
    from build_guided_readouts import label
    cases = [
        (("2026-12-09", "month", {"guided_precision": "window", "guided_window": "2026-12-06..2026-12-09"}), "Dec 6–9, 2026"),
        (("2026-12-14", "month", {"guided_precision": "window", "guided_window": "2026-12-14..2026-12-14"}), "Dec 14, 2026"),
        (("2027-01-31", "year", {"guided_precision": "window", "guided_window": "2026-11-25..2027-01-31",
                                 "guided_label": "by the end of January 2027"}), "By the end of January 2027"),
        (("2026-12-31", "month", {"guided_precision": "month", "guided_window": "2026-12"}), "Dec 2026"),
        (("2027-03-31", "quarter", {"guided_precision": "quarter", "guided_window": "2027-Q1"}), "Q1 2027"),
    ]
    bad = [f"{args} -> {label(*args)!r}, want {want!r}" for args, want in cases if label(*args) != want]
    if bad:
        print("FAIL --", "; ".join(bad)); sys.exit(1)
    print("OK -- meeting windows print their dates; month, quarter and cross-month windows unchanged.")


if __name__ == "__main__":
    main()
