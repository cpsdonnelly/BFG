"""The AI list builder (To do 24) and its log of random choices (To do 31).

Builds a fleet from a fleet list for a points limit with a personality
(owner design): carrier heavy, cruiser heavy, light cruiser heavy, escort
heavy, battlecruiser / heavy cruiser heavy, grand cruiser heavy, battleship
heavy, or one picked at random. A personality the list can't do (carriers in
Bakka) is detected and another chosen.

  1. Personalities with a standout ship (carrier, battleship, grand cruiser
     heavy) take the biggest such ship the list allows first.
  2. A second personality roll for the rest, the first one likelier than
     chance (SECOND_SAME 0.4, owner's example).
  3. Escorts: 2D3 or as many as the points allow, whichever is smaller, of at
     most two classes, squadroned by class (escort heavy: as many as fit).
  4. The rest of the points on ships, weighted to the personality ("<class>
     heavy": as many of that class as possible).
  5. Required options (Kabal Variants, Eldar / Tyranid weapon choices) chosen
     as each ship is added; the fleet commander the list requires (on the
     dearest capital ship); spare points on random options.
  6. Every fleet-list rule checked (`fleet_model.validate_fleet`); a fleet
     that breaks one is repaired (ships added or dropped, a local search on
     the number of problems) or started again.

Every random decision goes into the log (`choices`), with what it chose from,
so a learned AI (To do 12, kept separate) can study them later. Reserves
(s.4: one ship of the matching type per three of the list's battleships, cruisers
or escorts, from the list's allowed reserve lists, half the builds) are taken after
the escorts and again after the fill. Half the builds take a joining fleet detachment (To do 24;
its Inquisitor or Rogue Trader commander and Warrant are added); deployment (squadron formations)
is To do 28."""
import random
from typing import Callable, Dict, List, Optional, Tuple

from .fleet_model import (make_fleet_row, fleet_total, validate_fleet, fleet_data,
                          list_catalog, reprice_row)

# The chance the second personality roll repeats the first (owner: "e.g. 40%")
SECOND_SAME = 0.4
# Weight of a ship matching the personality in the fill (others 1; judgement)
PERSONALITY_WEIGHT = 4.0
HEAVY_WEIGHT = 8.0
ATTEMPTS = 6
# The chance a build takes reserves at all (judgement; the rest build from the list alone)
RESERVE_CHANCE = 0.5
# The chance a build takes a fleet detachment (To do 24): the rules give no chance,
# so this is the builder's own choice, like RESERVE_CHANCE. Only one is taken.
DETACHMENT_CHANCE = 0.5
# A valid build with this many points unspent stops the attempts; otherwise the
# attempts go on and the valid one with the fewest points unspent is kept (To do 24).
NEARLY_FULL = 50
REPAIR_STEPS = 40


def ship_size(entry) -> str:
    """battleship, grand_cruiser, heavy_cruiser (battlecruisers and heavy
    cruisers), light_cruiser, cruiser, escort or defense."""
    name = entry.ship_class.lower()
    t = entry.ship_type
    if t == "defense":
        return "defense"
    if t == "escort":
        return "escort"
    if t == "battleship":
        return "battleship"
    if "grand cruiser" in name:
        return "grand_cruiser"
    if "battlecruiser" in name or "battle cruiser" in name or "heavy cruiser" in name:
        return "heavy_cruiser"
    if "light cruiser" in name:
        return "light_cruiser"
    return "cruiser"


def ship_roles(entry) -> set:
    """What the ship is armed with (owner: ships categorised by armament):
    carrier, torpedoes, nova_cannon, lances, batteries, long_guns (45cm+)."""
    roles = set()
    for w in entry.weapons:
        wt = w.get("weapon_type")
        if wt == "launch_bay":
            roles.add("carrier")
        elif wt == "torpedo":
            roles.add("torpedoes")
        elif wt == "nova_cannon":
            roles.add("nova_cannon")
        elif wt in ("lance", "battery"):
            roles.add("lances" if wt == "lance" else "batteries")
            if (w.get("range_cm") or 0) >= 45:
                roles.add("long_guns")
    return roles


def _is(size: str) -> Callable:
    return lambda e: ship_size(e) == size


PERSONALITIES: Dict[str, Callable] = {
    "carrier": lambda e: "carrier" in ship_roles(e) and ship_size(e) != "escort",
    "cruiser": _is("cruiser"),
    "light_cruiser": _is("light_cruiser"),
    "escort": _is("escort"),
    "heavy_cruiser": _is("heavy_cruiser"),
    "grand_cruiser": _is("grand_cruiser"),
    "battleship": _is("battleship"),
}
# Personalities built round one big ship first
STANDOUT = ("carrier", "battleship", "grand_cruiser")
# "<class> heavy": as many of that class as possible
HEAVY = ("cruiser", "light_cruiser", "escort", "heavy_cruiser")


class ListBuilder:
    def __init__(self, list_key: str, points: int, personality: Optional[str] = None,
                 seed: Optional[int] = None, rng: Optional[random.Random] = None):
        from .fleet_lists import LISTS
        self.fl = LISTS[list_key]
        self.list_key = list_key
        self.points = points
        self.wanted = personality
        self.rng = rng or random.Random(seed)
        self.choices: List[dict] = []
        self.detachment = ""
        self._no_detachment = False
        self._set_detachment("")
        self.personality = ""
        self.second = ""
        self.use_reserves = False

    def _set_detachment(self, key: str) -> None:
        """The ships on offer for this list and a detachment (or none): the
        detachment's options are allowed too (To do 24)."""
        from .fleet_lists import option_allowed
        self.detachment = key
        keys = [k for k in (self.list_key, key) if k]
        self._allowed = lambda name: option_allowed(name, keys)
        cat = list_catalog(self.list_key, key)
        self.catalog = [(e, k, cost) for e, k, cost, _sec in cat
                        if e is not None and not k.startswith("reserve:")
                        and not k.startswith("webway:")      # needs a Tormentor
                        and e.playable and e.ship_type != "defense"
                        and "immobile" not in e.special_rules]
        self.reserve_catalog = [(e, k, cost) for e, k, cost, _sec in cat
                                if e is not None and k.startswith("reserve:")
                                and e.playable and e.ship_type != "defense"
                                and "immobile" not in e.special_rules]

    def _pick_detachment(self) -> str:
        """Half the builds take one of the detachments that join this list (logged),
        none when the list has none."""
        from .fleet_lists import LISTS, detachments_for
        cands = [d["key"] for d in detachments_for(self.list_key)]
        if not cands or self._no_detachment:
            return ""
        if self.rng.random() >= DETACHMENT_CHANCE:
            self.choices.append({"what": "detachment", "taken": False})
            return ""
        return self._choose("detachment", cands,
                            label=lambda k: LISTS[k]["name"].split(" (")[0]) or ""

    # ── the log (To do 31) ──────────────────────────────────────────────
    def _choose(self, what: str, options: list, weights: Optional[list] = None,
                label=lambda o: o):
        """A random choice, logged with what it was chosen from."""
        if not options:
            return None
        pick = (self.rng.choices(options, weights=weights, k=1)[0] if weights
                else self.rng.choice(options))
        self.choices.append({"what": what, "options": [label(o) for o in options],
                             **({"weights": [round(w, 3) for w in weights]} if weights else {}),
                             "chose": label(pick)})
        return pick

    def _roll(self, what: str, dice: int) -> int:
        v = sum(self.rng.randint(1, 3) for _ in range(dice))
        self.choices.append({"what": what, "roll": f"{dice}D3", "result": v})
        return v

    # ── ships ───────────────────────────────────────────────────────────
    def _options(self, entry) -> list:
        from .ship_catalog import get_upgrades_for_ship
        return [u for u in get_upgrades_for_ship(entry) if self._allowed(u.name)]

    def _required(self, entry):
        """What a ship must choose: one option of each required group (Kabal
        Variants, Eldar weapon choices) and, for Tyranids, a number of weapons
        per location (`tyranids.slot_limits`, each option's `tyranid_slot:`
        count). Returns (groups {name: [options]}, slots {loc: (lo, hi,
        [(option, count)])})."""
        opts = self._options(entry)
        groups: Dict[str, list] = {}
        slots: Dict[str, tuple] = {}
        limits = {}
        if entry.faction == "tyranids":
            from .tyranids import slot_limits
            limits = slot_limits(entry.ship_class)
        for u in opts:
            for r in u.restrictions:
                if r.startswith("required_group:"):
                    groups.setdefault(r.split(":", 1)[1], []).append(u)
                elif r.startswith("tyranid_slot:"):
                    parts = r.split(":")
                    loc = parts[1]
                    if loc in limits:
                        lo, hi = limits[loc]
                        n = int(parts[2]) if len(parts) > 2 else 1
                        slots.setdefault(loc, (lo, hi, []))[2].append((u, n))
        return groups, slots

    def _row(self, entry, key: str, cost: int, log: bool = True) -> dict:
        """A row with its required choices made at random (redrawn until the
        ship's own option checks pass, up to 30 draws); logged once, as the
        options taken."""
        from .booklet_options import ship_option_errors
        groups, slots = self._required(entry)
        ups: List[str] = []
        for _try in range(30):
            ups = [self.rng.choice(us).name for _g, us in sorted(groups.items())]
            from .man_o_war import CLASS as _MOW
            if entry.ship_class == _MOW:
                # a Man O' War needs a port / starboard set: one a brig may take
                ups.append(self.rng.choice([u.name for u in entry.upgrades_available
                                            if u.name.startswith("MoW P/S set:")
                                            and not u.name.endswith(")")
                                            and not any(r.startswith("requires_any:")
                                                        for r in u.restrictions)]))
            for loc, (lo, hi, options) in sorted(slots.items()):
                want = self.rng.randint(lo, hi) if hi > lo else lo
                got, tries = 0, 0
                while got < want and tries < 20:
                    tries += 1
                    u, n = self.rng.choice(options)
                    if got + n <= want and u.name not in ups:
                        ups.append(u.name)
                        got += n
            if not ship_option_errors(entry, ups):
                break
        if (groups or slots) and log:
            self.choices.append({"what": f"{entry.ship_class}: required choices",
                                 "chose": list(ups)})
        return make_fleet_row(entry, upgrades=ups, list_key=key, base_cost=cost)

    def _total(self, rows) -> int:
        return fleet_total(rows)

    def _errors(self, rows) -> List[str]:
        return validate_fleet(rows, self.list_key, self.detachment, self.points)

    def _fits(self, rows, row) -> bool:
        return self._total(rows + [row]) <= self.points - self._reserve(rows + [row])

    def _reserve(self, rows) -> int:
        """Points kept for the fleet commander the list will require, and for the
        Inquisitor an Inquisitorial Fleet Detachment still needs (To do 24)."""
        from .inquisition import INQUISITORS
        extra = 0
        if self.detachment == "inq_detachment" and not any(
                u in INQUISITORS for r in rows for u in r["upgrades"]):
            costs = [u.points_cost for e, _k, _c in self.catalog for u in self._options(e)
                     if u.name in INQUISITORS]
            extra = min(costs) if costs else 0
        cmd = self.fl.get("commander") or {}
        names = self._commander_names()
        if not names or self._has_commander(rows):
            return extra
        if (cmd.get("required_at") or 0) > self.points:
            return extra
        costs = [u.points_cost for e, _k, _c in self.catalog for u in self._options(e)
                 if u.name in names]
        return extra + (min(costs) if costs else 0)

    def _commander_names(self) -> set:
        """The fleet commander options that serve as the required commander. A
        Rogue Trader detachment's Rogue Trader may serve as the joined fleet's
        commander (05_rogue-traders.md), so with that detachment only they count."""
        from .fleet_lists import RT_COMMANDERS
        if self.detachment == "rt_detachment":
            return set(RT_COMMANDERS)
        return set((self.fl.get("commander") or {}).get("options", []))

    def _has_commander(self, rows) -> bool:
        names = self._commander_names()
        return any(names & set(r["upgrades"]) for r in rows)

    # ── personality ─────────────────────────────────────────────────────
    def _possible(self, p: str) -> bool:
        return any(PERSONALITIES[p](e) and c <= self.points for e, _k, c in self.catalog)

    def _pick_personality(self) -> str:
        names = list(PERSONALITIES)
        if self.wanted and self.wanted != "random":
            if self._possible(self.wanted):
                return self.wanted
            self.choices.append({"what": "personality", "unavailable": self.wanted})
        names = [n for n in names if self._possible(n)]
        return self._choose("personality", names) or "cruiser"

    # ── building ────────────────────────────────────────────────────────
    def _add_standout(self, rows):
        p = self.personality
        if p not in STANDOUT:
            return
        fits = [(e, k, c) for e, k, c in self.catalog if PERSONALITIES[p](e)]
        fits = [t for t in fits if self._fits(rows, self._row_quiet(*t))]
        if fits:
            top = max(c for _e, _k, c in fits)
            biggest = [t for t in fits if t[2] == top]
            e, k, c = self._choose(f"standout {p}", biggest, label=lambda t: t[0].ship_class)
            rows.append(self._row(e, k, c))

    def _row_quiet(self, e, k, c) -> dict:
        """A row priced with its cheapest required choices, for fit checks
        (no choice logged)."""
        groups, slots = self._required(e)
        row = make_fleet_row(e, list_key=k, base_cost=c)
        row["points"] += sum(min(u.points_cost for u in us) for us in groups.values())
        row["points"] += sum(lo * min(u.points_cost / max(1, n) for u, n in opts)
                             for lo, _hi, opts in slots.values() if opts)
        return row

    def _satisfy(self, rows):
        """The standout ship's requirements (owner: an Emperor needs three
        cruisers): capital ships added one at a time while one leaves fewer
        fleet-list problems (then a smaller shortfall), those matching the
        personality first; a carrier heavy fleet's supports are carriers when
        they do as well."""
        def score(trial):
            e = self._errors(trial)
            return (len(e), sum(_shortfall(x) for x in e))
        cur = score(rows)
        for _ in range(8):
            if cur[0] == 0:
                return
            best = None
            for t in self.catalog:
                if ship_size(t[0]) == "escort":
                    continue
                for k in (1, 2, 3):           # "one per 3 cruisers": one alone shows nothing
                    if self._total(rows) + k * self._row_quiet(*t)["points"] > \
                            self.points - self._reserve(rows):
                        break
                    trial = rows + [self._row(*t, log=False) for _ in range(k)]
                    sc = score(trial) + (k, -self._weight(t[0]))
                    if best is None or sc < best[0]:
                        best = (sc, t, k)
            if best is None or best[0][:2] >= cur:
                return
            for _ in range(best[2]):
                rows.append(self._row(*best[1]))
            self.choices.append({"what": "requirement", "chose": best[1][0].ship_class,
                                 "count": best[2]})
            cur = best[0][:2]

    def _add_escorts(self, rows):
        escorts = [t for t in self.catalog if ship_size(t[0]) == "escort"]
        if not escorts:
            return
        classes = self._choose("escort classes (count)", [1, 2] if len(escorts) > 1 else [1])
        picked = []
        pool = list(escorts)
        for i in range(classes):
            t = self._choose("escort class", pool, label=lambda t: t[0].ship_class)
            picked.append(t)
            pool.remove(t)
        heavy = self.personality == "escort" or self.second == "escort"
        n = 99 if heavy else self._roll("escorts", 2)
        added = 0
        while added < n:
            t = picked[added % len(picked)]
            row = self._row(*t)
            if not self._fits(rows, row):
                alt = [p for p in picked if self._fits(rows, self._row_quiet(*p))]
                if not alt:
                    break
                row = self._row(*alt[0])
            rows.append(row)
            added += 1

    def _reserve_slots(self, rows) -> Dict[str, int]:
        """The reserves still allowed per hull type (s.4): one per `reserve_ratio`
        (3, or the list's) ships of the type from the list itself. Not for the
        Dominion's own ratios (`reserve_rule`), which the fleet checks catch."""
        from .fleet_lists import _hull
        if not self.use_reserves or self.fl.get("reserve_rule") or not self.reserve_catalog:
            return {}
        ratio = self.fl.get("reserve_ratio", 3)
        slots = {}
        for hull in ("battleship", "cruiser", "escort"):
            own = sum(1 for r in rows if not r["list"].startswith("reserve:")
                      and _hull(r["entry"]) == hull)
            taken = sum(1 for r in rows if r["list"].startswith("reserve:")
                        and _hull(r["entry"]) == hull)
            if own // ratio > taken:
                slots[hull] = own // ratio - taken
        return slots

    def _add_reserves(self, rows):
        """Reserve ships (s.4) while a slot of their type is open and one fits,
        weighted to the personality like the fill; escorts only as the
        escort-heavy build or a slot of their own allows (squadroned after)."""
        from .fleet_lists import _hull
        while True:
            slots = self._reserve_slots(rows)
            fits = [t for t in self.reserve_catalog if _hull(t[0]) in slots
                    and self._fits(rows, self._row_quiet(*t))]
            if not fits:
                return
            weights = [self._weight(t[0]) for t in fits]
            t = self._choose("reserve ship", fits, weights,
                             label=lambda t: f"{t[0].ship_class} ({t[1].split(':', 1)[1]})")
            rows.append(self._row(*t))

    def _weight(self, e) -> float:
        w = 1.0
        for p, mult in ((self.personality, PERSONALITY_WEIGHT), (self.second, PERSONALITY_WEIGHT)):
            if p and PERSONALITIES[p](e):
                w *= HEAVY_WEIGHT if p in HEAVY else mult
        return w

    def _fill(self, rows, quiet: bool = False, exclude: str = ""):
        """Ships at random, weighted to the personality, while any fits.
        quiet: a repair trial (nothing logged); exclude: a class not to add."""
        # escorts come from _add_escorts (2D3 of at most two classes, owner),
        # unless the fleet is escort heavy
        heavy = "escort" in (self.personality, self.second)
        while True:
            fits = [t for t in self.catalog if t[0].ship_class != exclude
                    and (heavy or ship_size(t[0]) != "escort")
                    and self._fits(rows, self._row_quiet(*t))]
            if not fits:
                return
            weights = [self._weight(t[0]) for t in fits]
            if quiet:
                t = self.rng.choices(fits, weights=weights, k=1)[0]
            else:
                t = self._choose("ship", fits, weights, label=lambda t: t[0].ship_class)
            rows.append(self._row(*t, log=not quiet))

    def _add_inquisitors(self, rows):
        """An Inquisitorial Fleet Detachment needs 1-3 Inquisitors (inquisition.py):
        one, a non-Lord, on the dearest capital ship that has the points for it
        (each Inquisitor "may be assigned to any capital ship", the detachment's
        rules, 04_inquisition-grey-knights.md)."""
        from .inquisition import INQUISITORS
        if self.detachment != "inq_detachment":
            return
        if any(u in INQUISITORS for r in rows for u in r["upgrades"]):
            return
        spare = self.points - self._total(rows)
        caps = sorted([r for r in rows if r["entry"].ship_type != "escort"],
                      key=lambda r: -r["points"])
        from .booklet_options import ship_option_errors
        for r in caps:
            opts = [u for u in self._options(r["entry"]) if u.name in INQUISITORS
                    and u.points_cost <= spare
                    and not ship_option_errors(r["entry"], list(r["upgrades"]) + [u.name])]
            if opts:
                u = self._choose("inquisitor", opts, label=lambda u: u.name)
                r["upgrades"].append(u.name)
                reprice_row(r)
                return

    def _add_commander(self, rows, log: bool = True):
        cmd = self.fl.get("commander") or {}
        if self.detachment == "rt_detachment":
            cmd = {"options": sorted(self._commander_names())}
        if not cmd or self._has_commander(rows) or (cmd.get("required_at") or 0) > self.points:
            return
        names = set(cmd.get("options", []))
        spare = self.points - self._total(rows)
        caps = sorted([r for r in rows if r["entry"].ship_type != "escort"],
                      key=lambda r: -r["points"])
        from .fleet_lists import commander_placement_errors

        def placed_ok(r, name):
            trial = [dict(x, upgrades=list(x["upgrades"]) + ([name] if x is r else []))
                     for x in rows]
            return not commander_placement_errors(self.list_key, trial)
        from .booklet_options import ship_option_errors
        for r in caps:               # the dearest capital ship the list allows (To do 29)
            opts = [u for u in self._options(r["entry"]) if u.name in names
                    and u.points_cost <= spare and placed_ok(r, u.name)
                    and not ship_option_errors(r["entry"], list(r["upgrades"]) + [u.name])]
            if opts:
                if log:
                    u = self._choose("fleet commander", opts, label=lambda u: u.name)
                    self.choices.append({"what": "commander's ship",
                                         "chose": r["entry"].ship_class,
                                         "rule": "dearest capital ship"})
                else:
                    u = self.rng.choice(opts)
                r["upgrades"].append(u.name)
                self._add_warrant(r, log)
                r["is_flagship"] = True
                reprice_row(r)
                return

    def _add_warrant(self, r, log: bool):
        """A Rogue Trader force's Warrant of Trade origin (free) goes on the
        commander's own ship: it sets the Fortune rating. One is picked at
        random among the ones the ship's option checks accept."""
        from .booklet_options import ship_option_errors
        from .fortune import WARRANT
        opts = [u for u in self._options(r["entry"]) if u.name.startswith(WARRANT)
                and not ship_option_errors(r["entry"], list(r["upgrades"]) + [u.name])]
        if not opts:
            return
        if log:
            u = self._choose("warrant of trade", opts, label=lambda u: u.name)
        else:
            u = self.rng.choice(opts)
        r["upgrades"].append(u.name)

    def _spend_spare(self, rows):
        """Random options with the points left, kept only if the fleet is no
        worse for them."""
        base = len(self._errors(rows))
        for _ in range(12):
            spare = self.points - self._total(rows)
            cands = [(r, u) for r in rows for u in self._options(r["entry"])
                     if u.name not in r["upgrades"] and 0 < u.points_cost <= spare
                     and not any(x.startswith("required_group:") for x in u.restrictions)
                     and not any(x == "group:fleet_commander" for x in u.restrictions)]
            if not cands:
                return
            r, u = self._choose("option", cands, label=lambda t: f"{t[0]['entry'].ship_class}: {t[1].name}")
            r["upgrades"].append(u.name)
            reprice_row(r)
            if len(self._errors(rows)) > base or self._total(rows) > self.points:
                r["upgrades"].remove(u.name)
                reprice_row(r)
                self.choices[-1]["kept"] = False

    def _squadrons(self, rows):
        """Escorts squadroned within the list's rules (`squadrons.
        organize_escorts`: one class and set-up to a squadron, owner, 2D3
        a squadron, Tyranid weapons matching; mixed where the list allows it
        or a repair needs it). The sizes come from one draw per build, so
        every trial in the repair is squadroned alike."""
        from .squadrons import organize_escorts
        if not hasattr(self, "_sq_seed"):
            self._sq_seed = self.rng.randrange(1 << 30)
            self.choices.append({"what": "escort squadron sizes (2D3, seed)",
                                 "result": self._sq_seed})
        organize_escorts(rows, self.list_key, random.Random(self._sq_seed),
                         mix=getattr(self, "mix_escorts", False))

    def _repair(self, rows) -> List[str]:
        """Local search on the fleet's problems. Each step tries every move of
        a few kinds: drop one ship of a class, add one of a class, add several
        escorts of a class (2-6), trade a capital ship for as many escorts of
        a class as its points buy (lists with escorts per capital ship). The
        move leaving the fewest problems, then the smallest shortfall in them
        (`_shortfall`: "9 needed, 5 taken"), then the fewest unused points, is
        kept while it improves; otherwise this attempt gives up."""
        def score(trial):
            e = self._errors(trial)
            return (len(e), sum(_shortfall(x) for x in e), self.points - self._total(trial)), e
        cur, errs = score(rows)
        escorts = [t for t in self.catalog if ship_size(t[0]) == "escort"]
        for _ in range(REPAIR_STEPS):
            if not errs:
                return errs
            best = None
            was_mixed = getattr(self, "mix_escorts", False)
            for name, trial in self._moves(rows, escorts):
                # the core rules allow mixed escort squadrons (one class each is
                # the owner's preference): mixed when a list's squadron limit needs it
                self.mix_escorts = was_mixed or name == "mix escort classes"
                self._add_commander(trial, log=False)
                self._squadrons(trial)
                sc, e = score(trial)
                if best is None or sc < best[0]:
                    best = (sc, trial, e, name)
            self.mix_escorts = was_mixed or (best is not None and best[3] == "mix escort classes"
                                             and best[0][:2] < cur[:2])
            if best is None or best[0][:2] >= cur[:2]:
                break                     # nothing helps: start again
            rows[:] = best[1]
            cur, errs = best[0], best[2]
            self.choices.append({"what": "repair", "move": best[3], "problems_left": len(errs)})
        return errs

    def _moves(self, rows, escorts):
        """(description, trial fleet) for every repair move."""
        def copy(rs):
            return [dict(r, upgrades=list(r["upgrades"])) for r in rs]

        if not getattr(self, "mix_escorts", False):
            yield "mix escort classes", copy(rows)

        def fits(trial, t, k=1):
            return self._total(trial) + k * self._row_quiet(*t)["points"] <= self.points
        seen = set()
        for i, r in enumerate(rows):                       # drop one of a class
            cls = r["entry"].ship_class
            if cls in seen:
                continue
            seen.add(cls)
            trial = copy(rows[:i] + rows[i + 1:])      # a dropped flagship's commander moves
            yield f"drop {cls}", trial
            if r["entry"].ship_type != "escort":          # trade it for escorts
                for t in escorts:
                    tr = copy(trial)
                    k = 0
                    while k < 6 and fits(tr, t):
                        tr.append(self._row(*t, log=False))
                        k += 1
                    if k:
                        yield f"trade {cls} for {k} {t[0].ship_class}", tr
        for t in self.catalog:                             # add one of a class
            if fits(rows, t):
                yield f"add {t[0].ship_class}", copy(rows) + [self._row(*t, log=False)]
        for t in self.catalog:                             # add several of a class
            for k in ((2, 3, 4, 6) if ship_size(t[0]) == "escort" else (2, 3)):
                if fits(rows, t, k):
                    yield (f"add {k} {t[0].ship_class}",
                           copy(rows) + [self._row(*t, log=False) for _ in range(k)])
        seen = set()
        for i, r in enumerate(rows):                       # drop one and refill
            cls = r["entry"].ship_class
            if cls in seen or r["entry"].ship_type == "escort":
                continue
            seen.add(cls)
            trial = copy(rows[:i] + rows[i + 1:])
            self._fill(trial, quiet=True, exclude=cls)
            yield f"drop {cls} and refill", trial

    def build(self) -> Tuple[List[dict], List[str]]:
        """(rows, problems): the best fleet over ATTEMPTS tries ([] problems
        when it keeps every rule). A build that stays invalid with a detachment
        is tried again without one (To do 24)."""
        best, best_det = self._attempts()
        if best[1] and best_det:
            self._no_detachment = True
            alt, alt_det = self._attempts()
            self._no_detachment = False
            if len(alt[1]) < len(best[1]):
                best, best_det = alt, alt_det
        self._set_detachment(best_det)     # the returned fleet's own detachment
        return best

    def _attempts(self) -> Tuple[Tuple[List[dict], List[str]], str]:
        """((rows, problems), its detachment): the best of ATTEMPTS tries."""
        best = None
        best_detachment = ""
        best_unspent = 0
        for attempt in range(ATTEMPTS):
            self.mix_escorts = False
            self.choices.append({"what": "attempt", "n": attempt + 1})
            self._set_detachment(self._pick_detachment())
            rows: List[dict] = []
            self.personality = self._pick_personality()
            same = self.rng.random() < SECOND_SAME
            self.second = (self.personality if same else
                           self._choose("second personality",
                                        [p for p in PERSONALITIES if self._possible(p)]))
            self.choices.append({"what": "second personality", "same_roll": same,
                                 "chose": self.second})
            self._add_standout(rows)
            self._satisfy(rows)
            self._add_inquisitors(rows)      # before the fill spends the points
            self._add_escorts(rows)
            self.use_reserves = self.rng.random() < RESERVE_CHANCE
            self.choices.append({"what": "reserves", "taken": self.use_reserves})
            self._add_reserves(rows)
            self._fill(rows)
            self._add_reserves(rows)
            self._add_inquisitors(rows)
            self._add_commander(rows)
            self._squadrons(rows)
            errs = self._repair(rows)
            if not errs:
                # repair may have dropped ships to meet a rule: refill the points
                # it freed, kept only if the fleet is still valid
                trial = [dict(r, upgrades=list(r["upgrades"])) for r in rows]
                self._fill(trial)
                self._squadrons(trial)
                if not self._errors(trial):
                    rows[:] = trial
                self._spend_spare(rows)
                self._squadrons(rows)
                errs = self._errors(rows)
            unspent = self.points - self._total(rows)
            if best is None or (len(errs), unspent) < (len(best[1]), best_unspent):
                best = (rows, errs)
                best_detachment = self.detachment
                best_unspent = unspent
            if not errs and unspent <= NEARLY_FULL:
                break           # valid and (nearly) full: no need to try again
        return best, best_detachment


def _shortfall(err: str) -> int:
    """How far a fleet-list problem is from being met, read from its text:
    "need at least 9 escorts (5 taken)" 4, "3 taken, at most 1" 2, "8, at most ...
    (3)" 5, "5 towed ... hooks for only 0" 5; 1 otherwise.
    A tie-breaker for the repair search only."""
    import re
    text = re.sub(r"p\.\d+", "", err)
    nums = [int(n) for n in re.findall(r"\d+", text)]
    if not nums:
        return 1
    m = re.search(r"(\d+) taken", text)
    if m:
        taken = int(m.group(1))
        rest = [n for n in nums if n != taken] or [taken]
        if "at most" in text:
            return max(1, taken - min(rest))          # too many
        return max(1, max(rest) - taken)              # too few
    if len(nums) >= 2:
        return max(1, abs(nums[0] - nums[-1]))        # "8, at most (3)", "5 ... only 0"
    return 1


def build_random_fleet(list_key: str, points: int, personality: Optional[str] = None,
                       seed: Optional[int] = None, name: str = "") -> dict:
    """A random fleet's file contents (`fleet_loader` reads it like any saved
    fleet), with "personality", "problems" (empty when valid) and
    "random_choices" (the log, To do 31)."""
    from .fleet_lists import LISTS
    b = ListBuilder(list_key, points, personality, seed)
    rows, problems = b.build()
    fl = LISTS[list_key]
    data = fleet_data(rows, fl["faction"], list_key, b.detachment,
                      name or f"Random {b.personality.replace('_', ' ')} {points}", points,
                      f"Built by the AI list builder: {b.personality} heavy "
                      f"(then {b.second}), seed {seed}.")
    data["personality"] = b.personality
    data["problems"] = problems
    data["random_choices"] = b.choices
    return data
