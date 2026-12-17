# One promotion: design proposal

Status: proposal, not built. The operator decided the game runs with one promotion until the full game slice exists. This document proposes the shape of that change and lists the questions only the operator can answer. Nothing here is implemented.

## Today

`RosterManager._generate_world()` builds six promotions, one per rank from E to S. Rank is one letter that does four jobs:

| Job | Where | How rank is used |
|---|---|---|
| Which shows the player works | `ShowManager._get_show_promotion` | Unsigned, the player works the promotion of their rank. Signed, they work their contract's promotion. |
| Contract offers | `GM._check_contract_offer` | Each week while unsigned, fame at or over the rank's threshold (15 to 90) offers the rank's promotion. |
| Opponents and NPC rank-ups | `ShowManager._pick_opponent`, `RosterManager._check_npc_promotion` | Opponents come from the player's rank. A career NPC with 10 wins, a 65% win rate and 30 fame moves to the next rank's promotion. |
| Fame and titles | `PromotionResource.prestige`, `ShowManager._resolve_title_match` | Fame from a show is multiplied by the promotion's prestige (0.5 at E up to 2.0 at S). Each promotion has one title. A PLE match is a title match when the player has 50 fame. |

The player's rank comes from fame alone (`GM._get_player_rank`): E under 20, then D at 20, C at 40, B at 55, A at 70 and S at 85.

## Proposed shape

**Rank becomes card position inside the one promotion.** Keep the six letters and their thresholds as tiers of one card: E Opener, D Undercard, C Midcard, B Upper midcard, A Main event, S Headliner. Every rank table (stat ranges, fame floors, lifespans) stays, keyed by tier. Most code that reads rank keeps working, because it already means "the player's level".

Data shape:

- One `PromotionResource`. Its `rank` field goes away. `prestige` moves to a `TIER_PRESTIGE` table keyed by card tier, with today's values, so fame per show is unchanged.
- `NPCResource.rank` keeps its values and now means card tier. Every NPC is on the one roster.
- `RM.get_promotion()` returns the one promotion. `get_promotion_for_rank` and the six-promotion loops are deleted.

**Roster and NPC rank-ups.** The roster holds today's head count per tier: 2 anchors, 4 career NPCs and 2 transient slots, so 48 NPCs. A rank-up moves an NPC up the card with today's criteria, without the roster transfer. An anchor that dies is replaced at its tier, as today.

**Contracts.** Three options, in the open questions. My recommendation is that the player is signed from day one and the weekly contract offer becomes a card promotion moment ("You've been moved up to the midcard"), fired when fame crosses a tier threshold. That keeps the progression beat the offer gives today, and nothing else is left for a contract to mean with one promotion. `contracted_promotion_id` then always holds the one id, so the scheduler's `overlaps_booked_shows` rule warns on every tour that covers a show.

**Titles.** Six titles become one. A PLE match is a title match when the player is at the Main event tier (A) or above, instead of 50 fame. A second, midcard title is an open question.

**Season writer.** `ScheduleWriters.write_season` already takes a list of promotions. It gets a list of one, so it writes one TV slot per week, one PLE a month, the PLE tiers and the two tournaments. Nothing in the writer changes. The calendar tests' show-placement check keeps working with one promotion.

**Save format.** The world save changes shape, so `SAVE_VERSION` goes to 2 and version-1 saves are refused, as `load_state` already does.

**Golden-seed hash.** World generation draws fewer numbers, so the hash changes. The commit explains it with a trace diff, as the handoff asks.

## Open questions for the operator

1. **What does "contracted" mean?**
   - (a) Signed from day one. The offer becomes a card promotion moment. (Recommended.)
   - (b) One tryout offer at 15 fame. Before it, the player works dark matches for less fame.
   - (c) Keep the contract as employment that can lapse, for example after missed shows. This is the hook for story events later.
2. **How many shows a week?** Today the E to C promotions run one TV show a week and B to S run two. One promotion needs one number. Two shows doubles show days and halves the share of days left for training and tours.
3. **Titles.** One world title for the main event, or a world title plus a midcard title for C and B? With one title, a player below A never has a title match.
4. **Card position: fame only, or fame and wins?** Today the player's rank is fame alone, while NPCs need wins too. Should the player also need a win record to move up the card?
5. **Does the card tier gate the player's opponents?** Today opponents come only from the player's own rank. On one card, a feud could cross tiers.

## What I'd build once these are answered

1. Collapse world generation to one promotion and move prestige to tier. Delete `get_promotion_for_rank` and migrate its 9 call sites in 4 files in the same change.
2. Rework contracts per question 1.
3. Rework titles per question 3.
4. Rerun the calendar experiments and compare appearance and fame numbers with today's.
