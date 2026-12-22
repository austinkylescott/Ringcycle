---
name: verify-tour-booking
description: Run bounded exhaustive verification when changing tour booking, lifespan blocking, inclusive calendar spans, scheduler indexing or calendar serialization in Ringcycle.
---

# Verify tour booking

A player tour must be blocked exactly when one of its days is already booked for that player or contains that player's lifespan_end.
A mistake can double-book a wrestler, schedule work on their death day, or silently discard a valid tour.

## Run from the repository root

Use Godot 4.8.stable.official.6b1d9928d. Set the GODOT environment variable to the console executable if Godot_v4.8-stable_win64_console.exe is outside PATH.

~~~powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .agents/skills/verify-tour-booking/run.ps1
~~~

Require exit 0 and `PASS 47880 booking cases`. The launcher imports temporary copies of the working tree scripts into a minimal project. Import errors, script errors and missing completion output invalidate the run.

## Scope

The checker calls the real GDScript once per case. It derives expected blocks by enumerating shared days independently of the scheduler's interval comparisons.

- All 28 nonempty contiguous player requests within days 1 through 7.
- 57 prior tour choices (absent or any span for player or rival) and 15 lifespan choices (absent or any day for either owner). Raw add seeds even conflicting histories.
- Each combination runs fresh and after a scheduler dictionary round trip through JSON. The request always comes last.
- Check exact block names in any order. Refusal must preserve the serialized schedule and leave the request ID zero. Acceptance must register the next ID. The request must appear exactly once on each accepted day and nowhere else in the window.

An end before the request is outside its span under the current rule. This check assumes an empty booking context. It leaves out warnings, multiple existing tours, longer calendars, cancellation, the full save codec and game progression.

## Investigate a failure

Read the diagnostic before FAIL. Prior gives owner and occupied days, lifespan_end gives owner and day, request lists the proposed days, and reload indicates JSON restoration. Null means absent. For example, seed a player tour on day 1, omit the clock and book day 1 again. An empty block list means the shared endpoint escaped no_overlap.

Compare the trace with the booking rules and scripts/tests/calendar_test.gd. For a reload-only failure compare the calendar before and after restoration. Report a contract violation with the failing inputs. If the specification intentionally changed, update the independent expectations in check.gd, the bounds and the completion count in run.ps1 together. Never discard failing cases just to pass.

## Coverage and maintenance

Last checked against `e10c1eb91473c810a24d91426870d33f5787302f`.

- scripts/core/Scheduler.gd covers book, validate, _passes_no_overlap, _locking_entries_of, _passes_within_lifespan, entries_for, add, _index, has, entries_on, to_dict and from_dict.
- scripts/core/ScheduledEntry.gd covers create, last_day, locks, to_dict and from_dict.

Run `git diff e10c1eb91473c810a24d91426870d33f5787302f -- scripts/core/Scheduler.gd scripts/core/ScheduledEntry.gd` before relying on the result. Review changes to dependencies and rules. In a scratch copy change the first <= in _passes_no_overlap to < and confirm the day-1 failure above. Discard the scratch copy and rerun clean. Advance both commit references only after confirming the checker still describes the committed code and rerunning it. Use /maintain-formal-verification-skill for drift.
