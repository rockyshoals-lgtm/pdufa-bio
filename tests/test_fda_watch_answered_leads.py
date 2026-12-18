# -*- coding: utf-8 -*-
"""CI guard: the FDA watcher drops a Drugs@FDA lead only when the site already publishes that exact approval (2026-12-18).

watch_fda_approvals.py raised a lead for COGT's SUMMIT row on NDA 221283 ORIG-1 (Nov 24), which the site already
published as the GIST row's FDA action, read from that submission's own letter. Such a lead is dropped now, and
only such a lead. Pinned here offline on synthetic rows: every near case stays a lead (a co-listed partner with the
same goal, another ticker, another day, another submission, a record not sourced to that submission's letter, a row
not Decided/Approved, a malformed record). A second rule on FDA press releases was rejected by the red team (it
could hide a row's own approval under a new brand) and must not come back without one.

    python tests/test_fda_watch_answered_leads.py
"""
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import watch_fda_approvals as W  # noqa: E402

LTR = "https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2026/221283Orig1s000ltr.pdf"


def row(rid, d, t="COGT", st="Upcoming", oc=None, **dd):
    return {"id": rid, "t": t, "type": "PDUFA", "d": d, "st": st, "oc": oc, "name": "Bezuclastinib", "_d": dd}


def dec(rid, d="2026-11-30", t="COGT", rec="NDA 221283 ORIG-1", url=LTR, day="2026-11-24", oc="Approved"):
    return row(rid, d, t=t, st="Decided", oc=oc, fda_action_record=rec, fda_action_source_url=url,
               fda_action_date=day)


def main():
    fails = []
    orig = {"submission_type": "ORIG", "submission_number": "1"}
    summit = row("summit", "2026-12-30")

    def chk(name, recorded_rows, r, app="NDA221283", sub=orig, ad="2026-11-24", want=False):
        got = W.recorded_elsewhere(r, app, sub, ad, W.recorded_actions(recorded_rows))
        if bool(got) != want:
            fails.append(f"{name}: wanted {'dropped' if want else 'kept'}, got {'dropped' if got else 'kept'}")

    chk("COGT SUMMIT (the GIST row publishes this approval)", [dec("gist")], summit, want=True)
    chk("zero-padded openFDA number", [dec("gist")], summit, app="NDA0221283", want=True)
    chk("co-listed partner, same goal date", [dec("gist")], row("partner", "2026-11-30"))
    chk("another ticker", [dec("gist", t="SPRO")], summit)
    chk("another approval day", [dec("gist")], summit, ad="2026-12-20")
    chk("another submission", [dec("gist")], summit, sub={"submission_type": "SUPPL", "submission_number": "3"})
    chk("record sourced to another letter", [dec("gist", url=LTR.replace("s000", "s001"))], summit)
    chk("record with no source", [dec("gist", url="")], summit)
    chk("recorded row not Approved", [dec("gist", oc="CRL")], summit)
    chk("recorded row not Decided", [dict(dec("gist"), st="Upcoming")], summit)
    chk("malformed record", [dec("gist", rec="NDA 221283")], summit)
    chk("the row's own record", [dec("gist")], dec("gist"))
    chk("sibling goal only 6 days after the recorded row's (Type 9 NDA beside the original)", [dec("gist")],
        row("near", "2026-12-06"))
    chk("approval nearer this row's goal than the recorded row's", [dec("gist", d="2026-12-30")],
        row("pend", "2026-11-25"))
    chk("bad submission number", [dec("gist")], summit, sub={"submission_type": "ORIG", "submission_number": "x"})
    sup = dec("sup", rec="BLA 125486 SUPPL-43",
              url="https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2026/125486Orig1s043ltr.pdf")
    chk("supplement record read from its own letter", [sup], summit, app="BLA125486",
        sub={"submission_type": "SUPPL", "submission_number": "43"}, want=True)
    if W.recorded_actions([None, {"st": "Decided", "oc": "Approved", "_d": "x"}]) != {}:
        fails.append("malformed rows must be skipped, not trusted")
    if hasattr(W, "press_other_drug"):
        fails.append("the rejected press-release suppression is back")
    if fails:
        print("FAIL FDA watch answered leads:")
        for f in fails:
            print("  " + f)
        return 1
    print("OK FDA watch answered leads: 18 checks")
    return 0


if __name__ == "__main__":
    sys.exit(main())
