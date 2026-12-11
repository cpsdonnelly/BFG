"""Generate one short IGOUGO golden record with a scripted human seat.

The human controls player 2, moves one ship and confirms an unfinished
movement phase; player 2 is the normal AI. This exercises the same action and
prompt recording paths as the desktop window without requiring a display.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def generate(output_dir):
    from src import game_record, recorder
    from src.dice import DiceRoller, DiceSource, set_source
    from src.game_state import GameState
    from src.headless_game import HeadlessGame
    from src.models import Ship
    from src.prompts import Prompter
    from src.ship_catalog import find_ship_class
    from src.turn_controller import TurnController

    seed = 41
    set_source(DiceSource(seed, record=True))
    recorder.start_recording()
    gs = GameState(game_name="human_golden", game_seed=seed)
    gs.table_width, gs.table_height = 180.0, 120.0
    gs.dice_mode, gs.turn_limit = "auto", 1
    gs.ai_spectator, gs.ai_player = False, 1
    gs.ai_difficulty = "very_easy"
    gs.allow_movement_pass = True
    for player, x, heading in ((1, 35.0, 0.0), (2, 125.0, 180.0)):
        for i in range(2):
            name = "Lunar Class Cruiser"
            data = find_ship_class(name).to_ship_dict(name, player, ship_id=f"p{player}_{i}")
            data.update(x=x, y=40.0 + 30.0 * i, heading=heading, leadership=8)
            data["is_flagship"] = i == 0
            gs.add_ship(Ship.from_dict(data))

    class ScriptedPrompter(Prompter):
        def _yes_no(self, title, text, best):
            return True if title == "Ships Haven't Moved" else super()._yes_no(title, text, best)

    class ScriptedHumanGame(HeadlessGame):
        def __init__(self, tc):
            super().__init__(tc)
            self.ctx.gs.ai_spectator = False
            self.ctx.prompt = ScriptedPrompter()
            self._scripted_phases = set()

        def _update_phase_display(self):
            gs = self.ctx.gs
            if self._game_over or gs.active_player != 2 or self.ctx.is_ai_controlled(2):
                return
            key = (gs.turn_number, gs.current_phase, gs.active_player)
            if key not in self._scripted_phases:
                self._scripted_phases.add(key)
                self.root.after(0, self._play_human_phase, key)

        def _play_human_phase(self, key):
            from src import actions
            from src.movement import MoveCommand, validate_movement
            gs, tc = self.ctx.gs, self.ctx.tc
            turn, phase, player = key
            if (self._game_over or (gs.turn_number, gs.current_phase, gs.active_player)
                    != key):
                return
            if turn == 1 and phase == "movement":
                ship = gs.get_ship_by_id("p2_0")
                commands = [MoveCommand("forward", 10.0)]
                result = validate_movement(
                    ship, commands, ship.special_order or "",
                    blast_markers=gs.get_blast_markers(),
                    table_width=gs.table_width, table_height=gs.table_height)
                if not result.valid:
                    raise RuntimeError(f"scripted human move is invalid: {result.errors}")
                actions.apply_move(gs, tc.dice, ship, result, commands, False,
                                   contacts=self.ordnance._resolve_moving_ship_contacts,
                                   log=self.ctx.log)
            self._end_phase()

    tc = TurnController(gs, DiceRoller(mode="auto"))
    game = ScriptedHumanGame(tc)
    game._roll_subplots()
    rec = game_record.begin(gs, {"source": "scripted-human", "system": "igougo",
                                 "turns": 1})
    result = game.play(timeout=120)
    if result is None:
        raise RuntimeError("scripted human golden game did not finish")
    os.makedirs(output_dir, exist_ok=True)
    path = os.path.join(output_dir, f"game_{seed}.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(rec.finish(gs, result), fh, separators=(",", ":"))
    game_record.end()
    recorder.stop_recording()
    return path


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: human_golden.py OUTPUT_DIR")
    print(generate(sys.argv[1]))
