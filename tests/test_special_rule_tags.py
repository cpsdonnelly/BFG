"""Every special-rule tag the engine checks is produced somewhere (To do 18):
a tag that is only ever tested for can never fire, usually a typo or a rule
whose source was lost in a refactor."""
import glob
import os
import re
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHECK = r'"([a-z_0-9]+)" (?:not )?in (?:getattr\()?[\w.]*special_rules'

# Checked by craftworld.gate_reserves, set through scenario_state["gate_reserves"]
# until a ship rule produces it (docs/CODE_REVIEW_PLAN.md).
KNOWN_UNPRODUCED = {"gate_reserve"}


def _source():
    out = []
    for f in sorted(glob.glob(os.path.join(ROOT, "src", "*.py"))):
        with open(f, encoding="utf-8") as fh:
            out.append(fh.read())
    return "\n".join(out)


def _in_data(tag):
    dirs = [d for d in ("data", "bfgxr", "catalog") if os.path.isdir(os.path.join(ROOT, d))]
    r = subprocess.run(["grep", "-rlw", tag] + dirs, cwd=ROOT, capture_output=True, text=True)
    return bool(r.stdout.strip())


def test_every_checked_special_rule_tag_is_produced():
    text = _source()
    checked = set(re.findall(CHECK, text))
    assert len(checked) > 50            # the scan itself still finds the checks
    orphans = set()
    for tag in checked:
        uses = len(re.findall(r'"%s"' % tag, text))
        tests = len(re.findall(r'"%s" (?:not )?in (?:getattr\()?[\w.]*special_rules' % tag, text))
        if uses - tests <= 0 and not _in_data(tag):
            orphans.add(tag)
    assert orphans == KNOWN_UNPRODUCED
