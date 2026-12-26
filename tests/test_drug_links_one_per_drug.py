# -*- coding: utf-8 -*-
"""A "Drug pages for the N drugs listed here" block links each drug once.

2026-12-25 (outside audit, Day 20): the home page footer read "Drug pages for the 11 drugs listed here" and linked
Enspryng and satralizumab, Joenja and leniolisib, Yeztugo and lenacapavir: brand and generic pages of three drugs. A
brand page and its generic page are one drug when one names the other and both list the same decisions; different
products that share an ingredient stay separate.
"""
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import link_drug_pages as L  # noqa: E402


def test_brand_and_generic_pages_collapse_to_the_brand():
    L.SAME.clear()
    L.SAME.update({"enspryng": {"/a"}, "satralizumab": {"/a"}, "yeztugo": {"/b", "/c"}, "lenacapavir": {"/b", "/c"},
                   "joenja": {"/d"}, "leniolisib": {"/d"}, "mitapivat": {"/e"}})
    got = L.one_per_drug([("enspryng", "Enspryng (satralizumab-mwge)"), ("satralizumab", "satralizumab (Enspryng)"),
                          ("lenacapavir", "lenacapavir"), ("yeztugo", "Yeztugo (lenacapavir)"),
                          ("joenja", "Joenja (leniolisib)"), ("leniolisib", "leniolisib (Joenja)"),
                          ("mitapivat", "Mitapivat")])
    assert [s for s, _ in got] == ["enspryng", "yeztugo", "joenja", "mitapivat"], got


def test_different_products_sharing_an_ingredient_stay():
    L.SAME.clear()
    L.SAME.update({"wegovy": {"/w"}, "rybelsus": {"/r"}, "semaglutide": {"/w", "/r", "/o"},
                   "yeztugo": {"/b"}, "islatravir-lenacapavir": {"/i"}, "vyvgart": {"/v"}, "vyvgart-hytrulo": {"/h"}})
    pairs = [("wegovy", "Wegovy (semaglutide)"), ("rybelsus", "Rybelsus (oral semaglutide)"),
             ("semaglutide", "Semaglutide"), ("yeztugo", "Yeztugo (lenacapavir)"),
             ("islatravir-lenacapavir", "Islatravir/lenacapavir"), ("vyvgart", "VYVGART"),
             ("vyvgart-hytrulo", "VYVGART Hytrulo (efgartigimod)")]
    assert L.one_per_drug(pairs) == pairs


if __name__ == "__main__":
    test_brand_and_generic_pages_collapse_to_the_brand()
    test_different_products_sharing_an_ingredient_stay()
    print("PASS")
