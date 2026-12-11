# Independent code audit — 2026-12-10

## Scope

Reviewed the project guidance and code-review plan, then traced the phase snapshot/undo
path, replay RNG behavior, the strategy-plan implementation, and simulated ship state.
The findings below are concrete defects or unimplemented replay/state invariants found
by trace and branch review; this is not a line-by-line certification of every UI or
rules path.

## Finding

### Medium: phase undo does not restore the seeded non-dice RNG cursor

`src/rng.py:10-13` increments `GameState.rng_counter` for each game-scoped random
choice. The module documents that this stream survives phase undo, and the counter is
also part of the complete saved game state. However, `TurnController._save_phase_start`
in `src/turn_controller.py` snapshots only ships, ordnance, and blast markers;
`undo_to_phase_start` restores those collections but leaves `rng_counter` advanced.

After undoing a phase that used `game_random`, the next non-dice random draw therefore
uses a later seed than the phase-start state. This breaks restoration of the random
stream; it does not promise identical phase decisions because dice state is not rewound.

**Suggested regression:** begin a phase at a fixed `game_seed` and `rng_counter`, draw
once with `game_random`, undo to the phase start, and assert that the next draw matches
the first draw and the counter returns to its phase-start value.

**Recommended fix:** include `rng_counter` in the internal phase-start snapshot and
restore it in `undo_to_phase_start`; keep single-ship movement undo from rewinding the
game-wide stream.

### Medium: skipped AI random draws can shift cosmetic values during replay

`src/ai_player.py` refuses to make decisions while `replay.NO_AI` is set, and
`src/replay_verify.py` sets that flag for verification. But `game_random` in
`src/rng.py` uses one shared `rng_counter` for every named stream, including AI
decisions and `cosmetic_heading`. A recorded AI choice is replayed from its event
without making the original random draw; a later blast-marker heading can then use a
different counter. `src/game_record.py` includes blast-marker data in its state hash,
so this can make a replay diverge. A minimal same-seed reproduction (one AI draw before
`cosmetic_heading` in the recorded game, no AI draw in replay) produces different
headings.

**Recommended follow-up:** isolate cosmetic random values from random draws used only
to make recorded player decisions. Before changing this behavior, check compatibility
with existing golden records; this audit did not regenerate them.

### Medium: a two-turn simulated strategy was removed after the root turn

`LookaheadAI._plan_move_toward` initialized a selected two-turn strategy with
`strat.turns - 1` in `SimState.plans`. `_simulate_turn` immediately decrements every
plan count, so a plan that should remain for the second simulated turn disappeared
after the root move.

**Fix and regression:** initialize the plan with `strat.turns`, not `strat.turns - 1`,
and verify the plan remains for the first follow-up turn. This preserves the root move
as the first turn and the minimax follow-up as the remaining turn.

### Medium: carried strategies were lost when the game flow created a new AI instance

`AIPlayer._strategy_plans` was instance-local, while movement phases can construct a
fresh `AIPlayer` or `LookaheadAI`. A strategy remembered in one movement phase could
not be recovered in the next turn.

**Fix and regression:** store strategy plans in `GameState` (`gs._strategy_plans`), and
expire them from the stored turn number. The focused test creates a second AI instance
for the same `GameState` and verifies that the carried plan remains available.

### Medium: refinement could hide a strategy's originating source

Coarse-to-fine refinement changed a source such as `strategy:flank_left` into
`refined (strategy:flank_left)`. The base movement chooser only recognized sources
beginning with `strategy:`, so it could choose a refined strategy move without carrying
or remembering that strategy.

**Fix and regression:** recognize `strategy:` anywhere in the source label and retain
the originating strategy name. The focused test verifies a refined candidate remains
associated with its strategy.

## Independent review and disposition

A separate read-only review confirmed the phase-undo and replay draw-shift findings,
traced the replay draw-shift through `NO_AI` and the state hash, and found the strategy
state defects above. The phase-undo fix is implemented and covered by a focused test.
The strategy follow-ups, persistence, refinement source handling, and simulated-plan
turn count are implemented with focused tests. Cosmetic-stream isolation is still
deferred because it changes seeded marker headings and needs golden-record compatibility
work. No rules or balance changes are proposed.
