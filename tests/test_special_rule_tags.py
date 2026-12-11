"""Every special-rule tag the engine checks is produced somewhere (To do 18):
a tag that is only ever tested for can never fire, usually a typo or a rule
whose source was lost in a refactor."""
import ast
import glob
import os
import re
import subprocess

from src.ship_catalog import get_faction_ships, list_factions

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHECK = r'"([a-z_0-9]+)" (?:not )?in (?:getattr\()?[\w.]*special_rules'

# Checked by craftworld.gate_reserves, set through scenario_state["gate_reserves"]
# until a ship rule produces it (docs/CODE_REVIEW_PLAN.md).
KNOWN_UNPRODUCED = {"gate_reserve"}

# Option tags with no engine reader yet; see docs/CODE_REVIEW_PLAN.md.
KNOWN_UNREFERENCED = {
    "clan_member:bad_moons",
    "clan_member:blood_axes",
    "clan_member:deathskulls",
    "clan_member:evil_sunz",
    "clan_member:goffs",
    "dominus_astra",
    "eldar_hero",
    "evil_sunz",
    "searle_omesme",
    "space_marine_captain",
}


def _source():
    out = []
    for f in sorted(glob.glob(os.path.join(ROOT, "src", "*.py"))):
        with open(f, encoding="utf-8") as fh:
            out.append(fh.read())
    return "\n".join(out)


def _engine_strings():
    strings = set()
    startswith_prefixes = set()
    for path in sorted(glob.glob(os.path.join(ROOT, "src", "*.py"))):
        if os.path.basename(path) in {"booklet_options.py", "booklet_ships.py",
                                      "ship_catalog.py"}:
            continue
        with open(path, encoding="utf-8") as source:
            tree = ast.parse(source.read(), filename=path)
        docstrings = set()
        for node in ast.walk(tree):
            if (isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef,
                                  ast.AsyncFunctionDef))
                    and node.body and isinstance(node.body[0], ast.Expr)
                    and isinstance(node.body[0].value, ast.Constant)
                    and isinstance(node.body[0].value.value, str)):
                docstrings.add(id(node.body[0].value))
        for node in ast.walk(tree):
            if (isinstance(node, ast.Constant) and isinstance(node.value, str)
                    and id(node) not in docstrings):
                strings.add(node.value)
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                    and node.func.attr == "startswith" and node.args
                    and isinstance(node.args[0], ast.Constant)
                    and isinstance(node.args[0].value, str)):
                startswith_prefixes.add(node.args[0].value)
    prefixes = startswith_prefixes | {
        value for value in strings if value.endswith((":", "_"))
    }
    return strings, prefixes


def _catalog_tags():
    tags = set()
    for faction in list_factions():
        for entry in get_faction_ships(faction, include_unsupported=True):
            tags.update(entry.special_rules)
            for upgrade in entry.upgrades_available:
                effect = upgrade.effect
                if isinstance(effect.get("add_special_rule"), str):
                    tags.add(effect["add_special_rule"])
                tags.update(rule for rule in effect.get("add_special_rules", [])
                            if isinstance(rule, str))
    return tags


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


def test_every_catalog_special_rule_tag_is_referenced_by_engine_code():
    strings, prefixes = _engine_strings()
    unreferenced = {
        tag for tag in _catalog_tags()
        if tag not in strings
        and not any(tag.startswith(prefix) for prefix in prefixes)
        and not (":" in tag and tag.split(":", 1)[0] in strings)
    }
    assert unreferenced == KNOWN_UNREFERENCED
