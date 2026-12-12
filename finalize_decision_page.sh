#!/bin/sh
# finalize_decision_page.sh -- run the decision-page fixers in CI order (pdufa-rebuild.yml) after an apply_* script
# builds a new /fda-decision page, so the committed page matches what the nightly rebuild will produce.
set -e
for s in upgrade_verified_decisions rewrite_decision_snippets inject_verified_against label_announcement_only_dates \
         inject_first_recorded build_decision_lede dedupe_decision_summary fix_decision_h1_action_date \
         fix_decision_kv_action_date build_decision_faq inject_decision_article_schema inject_site_links link_decision_event_page \
         badge_decision_provenance whole_decision_names fix_meta_lengths fix_plural_decision_subjects; do
  if [ -f "$s.py" ]; then python3 "$s.py" > "/tmp/fin_$s.log" 2>&1 || { echo "FAILED $s"; tail -5 "/tmp/fin_$s.log"; exit 1; }; echo "ok $s"; fi
done
