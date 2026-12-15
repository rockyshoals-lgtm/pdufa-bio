"""A generic disease-class word in an FDA press release must not tie it to an unrelated row
(2026-12-15: "a chronic autoimmune condition" in the Khondaya/ianalumab Sjogren's release froze
Savara's aPAP row, whose indication starts "Autoimmune"). Specific matches still make leads."""
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import watch_fda_approvals as W  # noqa: E402

KHONDAYA = ("fda approves first treatment for severe sjogren's disease, a chronic autoimmune condition "
            "the fda approved khondaya (ianalumab-bdux) injection for adults with severe sjogren's disease")
assert W.press_match("Savara", "Autoimmune pulmonary alveolar proteinosis (aPAP)", KHONDAYA) is None, \
    "a generic class word alone must not make a lead"
assert W.press_match("INSMED Inc", "MAC lung disease, as part of a combination antibacterial drug regimen",
                     "fda approves combination regimen for an inflammatory condition") is None, \
    "generic words together must not make a lead"
# real leads still fire
assert W.press_match("Novartis", "severe Sjogren's disease", "novartis receives approval") is not None
assert W.press_match("Ultragenyx", "Sanfilippo syndrome type A (MPS IIIA)",
                     "fda approves first treatment for sanfilippo syndrome") is not None
assert W.press_match("Acme", "idiopathic pulmonary fibrosis (IPF)",
                     "fda approves new drug for idiopathic pulmonary fibrosis") is not None, \
    "a generic word may back a specific word in the two-word match"
assert W.press_match("Acme", "Duchenne muscular dystrophy",
                     "fda approves treatment for limb-girdle muscular dystrophy") is not None
print("OK: generic disease-class words make no FDA press leads on their own")
