"""BFG:XR Game State - Save/Load/Manage"""
import contextlib
import json
import os
import threading
import time
from dataclasses import dataclass, field, fields
from typing import List, Dict, Optional, Tuple
from .models import Ship, OrdnanceMarker, BlastMarker, Phenomenon

_SNAPSHOT_CHECK = os.environ.get("BFG_SNAPSHOT_CHECK") == "1"


from . import decoy as _decoy


def _perceived(ships):
    """get_ships() as the current viewer sees them (src/decoy.py)."""
    v = _decoy.viewer()
    if not any(sh.player != v and _decoy.hidden(sh) for sh in ships):
        return ships
    return [Ship.from_dict(_decoy.disguised(sh.to_dict())) if sh.player != v and _decoy.hidden(sh)
            else sh for sh in ships]


_COLLECTIONS = ("ships", "ordnance", "blast_markers", "phenomena", "log")


@dataclass
class GameState:
    # Game info
    game_name: str = "bfg_game"
    turn_number: int = 1
    current_phase: str = "setup"  # setup, movement, shooting, ordnance, end
    active_player: int = 1
    phase_step: str = ""  # sub-step within phase

    # Players
    player1_name: str = "Player 1"
    player2_name: str = "Player 2"
    player1_faction: str = "imperial_navy"
    player2_faction: str = "tau_kororvesh"
    player1_color: str = "red"
    player2_color: str = "blue"

    # Table
    table_width: float = 120.0   # cm
    table_height: float = 120.0  # cm
    sunward_edge: str = "north"  # north/south/east/west

    # Settings
    dice_mode: str = "mixed"  # "manual", "auto", "mixed"
    points_limit: int = 800
    allow_movement_pass: bool = False  # False = strict: must move all ships; True = can skip
    ai_player: Optional[int] = None    # player number controlled by AI (None = hotseat)
    ai_difficulty: str = "normal"      # "very_easy" | "easy" | "normal" | "hard" | "expert" | "master"
    ai_spectator: bool = False         # True = both players AI (spectator mode)
    spectator_auto: bool = True        # spectator: roll every die and answer every pop-up
    # Spectator mode: Player 1's AI difficulty when it differs from
    # ai_difficulty (Player 2's), for testing one AI against another
    ai_difficulty_p1: Optional[str] = None
    # Dark Eldar slave-taking VP (Xenos p.4), {"<player>": VP}; added to the
    # score by victory_points
    slave_vp: Dict = field(default_factory=dict)
    # Tyranid synaptic control / Instinctive Behaviour this turn, per player
    # (src/tyranids.py)
    tyranid_state: Dict = field(default_factory=dict)
    # A human Dark Eldar player's slave-taking choice: hook(player, target,
    # what, best) -> True / False / None (None: the expected-value choice, best)
    slave_hook = None
    impaler_hook = None        # Dark Eldar Impaler: two raids or a critical hit (human)
    bomber_reroll_hook = None  # Eldar bombers: re-roll the number of attacks? (human)
    foresight_hook = None      # Eldar Seer Council: use Foresight now? (human)
    hulk_crit_hook = None      # space hulk crit, weapons clusters: the attacker's pick (human)

    # Turn limit and scenario settings
    turn_limit: Optional[int] = None           # None = unlimited turns
    ftl_available_turn: Optional[int] = None   # None = FTL always available
    # "standard", the old generic modes (kill_admiral | destroy_ship |
    # protect_ship | capture_artefact, scenario.py) or a booklet scenario key
    # (scenarios.SCENARIOS: domination, cruiser_clash, pelucidar, ...)
    scenario_mode: str = "standard"
    scenario_attacker: int = 1                 # player who is "attacker" in asymmetric modes
    battlezone: int = 0        # s.39: 1 Flare .. 6 Deep Space (random terrain); 0 unknown
    orbital_mines_laid: Dict = field(default_factory=dict)   # {"player": bought mines laid}
    attacker_by_rating: bool = False           # booklet scenarios: roll attack ratings (p.78)
    objective_ship_id: Optional[str] = None    # target ship for destroy/protect modes
    artefact_submode: str = "race"             # race | carrier_escape
    artefact_token_pos: Optional[Tuple[float, float]] = None  # board pos when uncarried
    artefact_carrier_id: Optional[str] = None  # ship currently holding artefact
    artefact_owner: Optional[int] = None       # player who holds artefact

    # Optional rules (each independently togglable)
    rule_fighting_sunward: bool = False
    rule_solar_flares: bool = False
    rule_radiation_bursts: bool = False
    rule_boarding: bool = False
    rule_ramming: bool = False
    rule_teleport: bool = False  # note: Tau cannot teleport regardless
    rule_hit_and_run: bool = False
    rule_turret_suppression_remastered: bool = False  # False = XR mode, True = Remastered mode
    contact_margin_cm: float = 0.2  # wiggle room added to base contact distance checks
    blast_marker_rules: str = "standard"  # s.11: standard | modern | remastered (optional_rules)
    rule_remastered_spillover: bool = False  # s.11 Remastered: one round's markers touch <= 2 ships
    # Dark Eldar shadowfields (owner rulings 2026-12-03, docs/RULINGS.md):
    # tracking marks off by default (the XR rule, optional); Remastered's
    # save against teleport attacks, and its one save against a ram or
    # boarding attempt, on by default (off: XR, no protection)
    rule_tracking_marks: bool = False
    rule_shadowfield_teleport: bool = True
    rule_shadowfield_ram_board: bool = True    # replaces XR's +2D6 ram Leadership dice
    rule_shadowfield_nova: bool = True         # a save per nova cannon hit, replacing XR's +1D6 scatter
    # Remastered's other shadowfield points (owner 2026-12-03): a blast marker
    # in contact for each save, and saves against every strength-based weapon
    # (Tyranid claws / tendrils) and hit-and-run attack (Necron portals,
    # feeder tendril raids)
    rule_shadowfield_remastered: bool = True
    rule_dying_race: bool = False      # Eldar optional rule (MMS p.5), with the opponent's agreement
    rule_remastered_escort_vp: bool = False  # Remastered p.121 escort squadron VP (XR default)
    # s.40 celestial effects (src/celestial.py)
    solar_flare_dice: int = 1
    radiation_burst_dice: int = 1
    solar_flare_done: bool = False
    solar_flare_turn: Optional[List[int]] = None
    radiation_level: int = 0
    radiation_turn: Optional[List[int]] = None
    radiation_deltas: Dict = field(default_factory=dict)
    # Mark of Chaos Undivided (once per game per player): players who have used
    # it, and the boost in force {player: {"turn": n, "deltas": {ship id: +Ld}}}
    first_player: int = 1        # s.2: who moves first (the roll-off winner's choice)
    # Alternate activation (To do 13, optional, outside the booklet): "igougo" (the
    # booklet's turns) or "aa"; aa_settings holds the AARoundConfig fields
    # Necron Deadly Awakening: {player: alert level} (src/necrons.py)
    necron_alert: Dict = field(default_factory=dict)
    # Kill credit: [{"by": ship id, "target": ship id, "kind": "crippled" | "destroyed"}]
    # (combat.apply_damage; Fresh Captain's objective reads it)
    kill_credit: List = field(default_factory=list)
    turn_system: str = "igougo"
    aa_settings: Dict = field(default_factory=dict)
    aa_state: Dict = field(default_factory=dict)
    # Each ship's special order as its own AI last planned it ({ship id:
    # [order, gain in VP if it passes]}), written by AIPlayer._plan_orders at
    # that player's movement / AA command phase and carried over until the
    # next plan: what a Brace or a Leadership crit costs (s.7, To do 33 (d))
    planned_orders: Dict = field(default_factory=dict)
    # Team play (To do 22, owner design): {"<team 1|2>": {"seats": [{"id": "1a",
    # "name": ..., "ai": bool, "difficulty": ..., "fleet": path}, ...], "leader":
    # seat id or ""}}; empty = an ordinary two-player game (one seat a side)
    teams: Dict = field(default_factory=dict)
    # Booklet scenarios (src/scenarios.py): e.g. Domination's layout, objective
    # markers and points
    scenario_state: Dict = field(default_factory=dict)
    # Sub-plots (src/subplots.py, p.80-82): rule_subplots rolls one for each
    # player before deployment; subplots holds them {"1": {...}, "2": {...}}
    rule_subplots: bool = False
    subplots: Dict = field(default_factory=dict)
    undivided_used: List[int] = field(default_factory=list)
    undivided_boost: Dict = field(default_factory=dict)
    # Serial for marker / ordnance ids (unique for the game; ids used to end in
    # a random 0-9999 and could collide)
    id_serial: int = 0
    # Recording (To do 17): the game's seed (its dice, dice.start_game_dice) and
    # the counter of non-dice random draws (rng.game_random: AI choices,
    # cosmetic headings)
    game_seed: int = 0
    rng_counter: int = 0

    # Collections
    ships: List[Dict] = field(default_factory=list)
    ordnance: List[Dict] = field(default_factory=list)
    blast_markers: List[Dict] = field(default_factory=list)
    phenomena: List[Dict] = field(default_factory=list)

    # Turn log
    log: List[str] = field(default_factory=list)

    def difficulty_for(self, player: int) -> str:
        """The AI difficulty playing `player` (spectator mode may give Player 1
        its own, `ai_difficulty_p1`)."""
        if player == 1 and self.ai_spectator and self.ai_difficulty_p1:
            return self.ai_difficulty_p1
        return self.ai_difficulty

    def next_serial(self) -> int:
        self.id_serial += 1
        return self.id_serial

    def add_ship(self, ship: Ship):
        self.__dict__.pop("_ships_snapshot", None)
        self.__dict__.pop("_has_decoys", None)
        self.ships.append(ship.to_dict())

    def _decoys(self) -> bool:
        """Any decoy in the game (src/decoy.py; cached: decoys only join at
        set-up, through add_ship)."""
        f = self.__dict__.get("_has_decoys")
        if f is None or f[0] is not self.ships:
            f = (self.ships, any(_decoy.DECOY in (s.get("special_rules") or [])
                                 for s in self.ships))
            self.__dict__["_has_decoys"] = f
        return f[1]

    def get_ships(self) -> List[Ship]:
        ships = self._get_ships()
        if _decoy.viewer() is not None and self._decoys():
            return _perceived(ships)
        return ships

    def _get_ships(self) -> List[Ship]:
        snap = self.__dict__.get("_ships_snapshot")
        if snap is not None and snap[0] != threading.get_ident():
            snap = None                      # another thread's scope (the expert search's)
        if snap is not None and snap[1] is self.ships:
            return list(snap[2])
        ships = [Ship.from_dict(s) for s in self.ships]
        if snap is not None:                 # a scope is open: keep these copies
            self._ships_snapshot = (snap[0], self.ships, ships)
            return list(ships)
        return ships

    @contextlib.contextmanager
    def ships_snapshot(self):
        """Read-only scope (the AI's move scoring, To do 16): inside it
        get_ships() returns the same copies each time instead of rebuilding
        them, so callers must not change the ships it returns. update_ship /
        add_ship (or replacing `ships`) drop the snapshot; a direct write to
        a ship dict inside the scope would not be seen, so the scope is only
        for code that writes nothing. Nested scopes share the outer one.
        BFG_SNAPSHOT_CHECK=1 checks on exit that no copy was changed."""
        if "_ships_snapshot" in self.__dict__:
            yield                            # nested, or another thread's scope: plain get_ships
            return
        me = threading.get_ident()
        self._ships_snapshot = (me, None, None)
        try:
            yield
        finally:
            snap = self.__dict__.get("_ships_snapshot")
            if snap is not None and snap[0] == me:
                self.__dict__.pop("_ships_snapshot", None)
            else:
                snap = None
            if _SNAPSHOT_CHECK and snap and snap[1] is self.ships and snap[2]:
                for sh, d in zip(snap[2], self.ships):
                    if sh.to_dict() != d:
                        raise AssertionError(f"ship {sh.id} changed inside a ships_snapshot scope")

    def get_ship_by_id(self, ship_id: str) -> Optional[Ship]:
        for s in self.ships:
            if s["id"] == ship_id:
                v = _decoy.viewer()
                if v is not None and s.get("player") != v and self._decoys() and _decoy.hidden(s):
                    return Ship.from_dict(_decoy.disguised(s))
                return Ship.from_dict(s)
        return None

    def update_ship(self, ship: Ship):
        if _decoy.PERCEIVED in (ship.special_rules or []):
            raise RuntimeError(f"{ship.name}: a decoy's disguise written back as the ship "
                               f"(a rules step ran inside a player's view: decoy.true_viewed)")
        self.__dict__.pop("_ships_snapshot", None)
        for i, s in enumerate(self.ships):
            if s["id"] == ship.id:
                new = ship.to_dict()
                if (getattr(self, "aa_state", None) or {}).get("defer_damage"):
                    from .aa_turn import defer_write      # AA experiment: delayed damage
                    new = defer_write(self, s, new)
                self.ships[i] = new
                return
        raise ValueError(f"Ship {ship.id} not found")

    def add_ordnance(self, marker: OrdnanceMarker):
        self.ordnance.append(marker.to_dict())

    def get_ordnance(self) -> List[OrdnanceMarker]:
        return [OrdnanceMarker.from_dict(o) for o in self.ordnance]

    def add_blast_marker(self, bm: BlastMarker):
        self.blast_markers.append(bm.to_dict())

    def get_blast_markers(self) -> List[BlastMarker]:
        return [BlastMarker.from_dict(b) for b in self.blast_markers]

    def add_phenomenon(self, p: Phenomenon):
        self.phenomena.append(p.to_dict())

    def get_phenomena(self) -> List[Phenomenon]:
        return [Phenomenon.from_dict(p) for p in self.phenomena]

    def add_log(self, msg: str):
        self.log.append(f"[T{self.turn_number} {self.current_phase}] {msg}")

    def report(self, msg: str):
        """A line the players should see (a ship hit, crippled, destroyed or
        disengaging, owner request): kept in the game log and queued for the
        on-screen log, which shows it the next time it writes
        (GameContext.log). Safe off the Tk thread: nothing is drawn here."""
        self.add_log(msg)
        pending = self.__dict__.setdefault("_screen_pending", [])
        pending.append(msg)

    def take_screen_lines(self):
        """The reported lines not yet shown, oldest first (and forget them)."""
        pending = self.__dict__.get("_screen_pending") or []
        self.__dict__["_screen_pending"] = []
        return pending

    def player_ships(self, player: int) -> List[Ship]:
        ships = self._player_ships(player)
        return _perceived(ships) if _decoy.viewer() is not None and self._decoys() else ships

    def _player_ships(self, player: int) -> List[Ship]:
        # inside teams.seat_scope (pre-game steps run per team member) only
        # that seat's ships
        seat = self.__dict__.get("_seat_scope")
        if isinstance(seat, tuple):         # (player, seats): that side's acting members
            if seat[0] != player:
                seat = None
            else:
                return [Ship.from_dict(s) for s in self.ships if s["player"] == player
                        and s.get("controller", "") in seat[1]]
        return [Ship.from_dict(s) for s in self.ships if s["player"] == player
                and (not seat or s.get("controller", "") == seat)]

    # Save/Load
    def save(self, directory: str = None):
        if directory is None:
            directory = os.path.join("saves", self.game_name)
        os.makedirs(directory, exist_ok=True)

        # Main state (without large collections)
        # Every dataclass field but the large collections (a hand-written list
        # here could drift from the fields)
        meta = {}
        for f in fields(self):
            if f.name in _COLLECTIONS:
                continue
            v = getattr(self, f.name)
            if f.name == "artefact_token_pos" and v is not None:
                v = list(v)
            meta[f.name] = v
        meta["timestamp"] = time.time()

        with open(os.path.join(directory, "game_state.json"), "w") as f:
            json.dump(meta, f, indent=2)
        with open(os.path.join(directory, "ships.json"), "w") as f:
            json.dump(self.ships, f, indent=2)
        with open(os.path.join(directory, "ordnance.json"), "w") as f:
            json.dump(self.ordnance, f, indent=2)
        with open(os.path.join(directory, "blast_markers.json"), "w") as f:
            json.dump(self.blast_markers, f, indent=2)
        with open(os.path.join(directory, "phenomena.json"), "w") as f:
            json.dump(self.phenomena, f, indent=2)
        with open(os.path.join(directory, "turn_log.txt"), "w") as f:
            f.write("\n".join(self.log))
        # The game's dice (To do 17): seed, generator state and the roll record,
        # so a loaded game rolls on as it would have
        from .dice import current_source
        src = current_source()
        if src.seed is not None and src.seed == self.game_seed:
            with open(os.path.join(directory, "dice.json"), "w") as f:
                json.dump(src.state(), f)
        from .recorder import events          # the decision events (To do 17)
        evs = events()
        if evs is not None:
            with open(os.path.join(directory, "events.json"), "w") as f:
                json.dump(evs, f)

    @classmethod
    def load(cls, directory: str) -> "GameState":
        gs = cls()
        with open(os.path.join(directory, "game_state.json")) as f:
            meta = json.load(f)
        for k, v in meta.items():
            if k == "timestamp":
                continue
            if not hasattr(gs, k):
                continue
            if k == "artefact_token_pos" and v is not None:
                v = tuple(v)
            setattr(gs, k, v)

        with open(os.path.join(directory, "ships.json")) as f:
            gs.ships = json.load(f)
        with open(os.path.join(directory, "ordnance.json")) as f:
            gs.ordnance = json.load(f)
        with open(os.path.join(directory, "blast_markers.json")) as f:
            gs.blast_markers = json.load(f)
        with open(os.path.join(directory, "phenomena.json")) as f:
            gs.phenomena = json.load(f)

        log_path = os.path.join(directory, "turn_log.txt")
        if os.path.exists(log_path):
            with open(log_path) as f:
                content = f.read().strip()
                gs.log = content.split("\n") if content else []
        dice_path = os.path.join(directory, "dice.json")
        if os.path.exists(dice_path):          # the saved game's dice carry on
            from .dice import DiceSource, set_source
            with open(dice_path) as f:
                set_source(DiceSource.from_state(json.load(f)))
        events_path = os.path.join(directory, "events.json")
        if os.path.exists(events_path):        # and its decision events carry on
            from .recorder import start_recording
            with open(events_path) as f:
                start_recording(json.load(f))
        return gs

    def restore_from(self, other: "GameState") -> None:
        """Overwrite this state in place with another's.

        The turn controller, board and panels all hold a reference to the
        same GameState, so a load must mutate it rather than replace it.
        Transient engine scratch stashed as underscore attributes (zzapp
        blast markers once a turn, Demiurg collected markers, spill-over
        touches) is dropped so it can't leak across a load or undo; the UI's
        hooks (plain attributes) stay.
        """
        for f in fields(self):
            setattr(self, f.name, getattr(other, f.name))
        self.clear_transient()

    def to_snapshot(self) -> Dict:
        """Every field of the game (To do 17: complete snapshots), as JSON data
        (a deep copy: tuples become lists, as in a save)."""
        return json.loads(json.dumps({f.name: getattr(self, f.name) for f in fields(self)}))

    def restore_snapshot(self, snap: Dict) -> None:
        """Put back every field a snapshot holds (fields it lacks are left)."""
        for f in fields(self):
            if f.name in snap:
                v = json.loads(json.dumps(snap[f.name]))
                if f.name == "artefact_token_pos" and v is not None:
                    v = tuple(v)
                setattr(self, f.name, v)
        self.clear_transient()

    def clear_transient(self) -> None:
        """Drop engine scratch kept as underscore attributes (not dataclass
        fields, never saved): it describes the state being replaced."""
        names = {f.name for f in fields(self)}
        for k in [k for k in vars(self) if k.startswith("_") and k not in names]:
            del self.__dict__[k]
