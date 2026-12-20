# -*- coding: utf-8 -*-
"""fda_url.py -- an FDA document address that opens when clicked (2026-12-20, red team on PR 755).

Drugs@FDA files a letter that covers several applications under one name with a comma or semicolon and a space in it
("appletter/2026/210259Orig1s012, 216387Orig1s006ltr.pdf"); openFDA returns it that way, and 26 pages linked it with
the raw space. The FDA serves the same file at the address with the space written %20 (checked 2026-12-20 on that
letter and on 761195Orig1s016;%20761304Orig1s018ltr.pdf). clean() writes every space as %20 and makes
accessdata.fda.gov addresses https. Nothing else in the address changes.
"""
import re


def clean(u):
    u = str(u or "").strip()
    u = re.sub(r"^http://(www\.)?accessdata\.fda\.gov/", r"https://\1accessdata.fda.gov/", u)
    return u.replace(" ", "%20")
