# Independent code audit — 2026-12-10

## Scope

Reviewed the current project guidance and code-review plan, then traced the phase
snapshot/undo path against the seeded non-dice RNG implementation and its tests. The
finding below is limited to a concrete state-restoration defect; this is not a
line-by-line certification of every UI and rules path.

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

## Independent review and disposition

A separate read-only review confirmed both findings. It confirmed the phase-undo
recommendation, with the caveat above that dice are not rewound, and independently
traced the replay draw-shift through `NO_AI` and the state hash. The phase-undo fix is
implemented in this branch and covered by a focused test; the full test suite passes.
Cosmetic-stream isolation is reported separately because it changes seeded marker
headings and needs golden-record compatibility work. No rules or balance changes are
proposed.
