"""Guard (2026-11-30, live check of /ticker/SLGL): a readout reported today keeps today's date, and the ticker FAQ named it
as "the next catalyst ... a confirmed date" hours after the company released the results. A Reported (or Ended) row is a
result, never the next catalyst; a Reported row on the hub always carries a Reported mark. Red team the same day: a
year or half-year date printed as "Q4 2027 ... That date is ." on 130 hubs; it is printed at the precision given."""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def main():
    import build_ticker_faq as f
    from site_dates import eastern_today
    today = eastern_today().isoformat()
    row = {"t": "ZZZQ", "d": today, "dp": "day", "type": "Readout", "st": "Reported", "name": "Test Phase 3 top-line"}
    out = f.faqs("ZZZQ", "Test Co", [row], [], None, None)
    q, a = out[0]
    bad = []
    if "Test Phase 3 top-line" in a or "confirmed date" in a:
        bad.append("ticker FAQ names a reported readout as the next catalyst")
    yr = {"t": "ZZZQ", "d": "2099-12-31", "dp": "year", "type": "Readout", "st": "Guided", "name": "Test readout",
          "_d": {"guided_window": "2099"}}
    a2 = f.faqs("ZZZQ", "Test Co", [yr], [], None, None)[0][1]
    if "Q4 2099" in a2 or "That date is ." in a2 or "known to the year only" not in a2:
        bad.append("a year-only date is printed as a quarter or with no precision phrase")
    h2 = dict(yr, _d={"guided_window": "2099-H2"})
    if "second half of 2099" not in f.faqs("ZZZQ", "Test Co", [h2], [], None, None)[0][1]:
        bad.append("a half-year window is not printed as the half the company named")
    src = open(os.path.join(ROOT, "build_ticker_hubs.py"), encoding="utf-8").read()
    if "r.get('status') == 'Reported':" not in src or "badge past\">Reported" not in src:
        bad.append("ticker hub lost the Reported mark for readouts whose outcome is not worded positive/negative")
    if bad:
        print("FAIL --", "; ".join(bad)); sys.exit(1)
    print("OK -- a reported readout is never the ticker FAQ's next catalyst, and the hub row says Reported.")


if __name__ == "__main__":
    main()
