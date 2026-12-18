# One promotion: design

Status: decided by the operator on 2026-12-18. Build-order steps 1 to 6 are built. The decision and why it was made are in `docs/adr/0001-one-promotion-two-shows.md` and `docs/adr/0002-card-position-never-sets-match-odds.md`. The words are defined in `GLOSSARY.md`. This document is the build plan.

## Before the build

`RosterManager._generate_world()` builds six promotions, one per rank from E to S. Rank is one letter that does four jobs:

| Job | Where | How rank is used |
|---|---|---|
| Which shows the player works | `ShowManager._get_show_promotion` | Unsigned, the player works the promotion of their rank. Signed, they work their contract's promotion. |
| Contract offers | `GM._check_contract_offer` | Each week while unsigned, fame at or over the rank's threshold (15 to 90) offers the rank's promotion. |
| Opponents and NPC rank-ups | `ShowManager._pick_opponent`, `RosterManager._check_npc_promotion` | Opponents come from the player's rank. A career NPC with 10 wins, a 65% win rate and 30 fame moves to the next rank's promotion. |
| Fame, titles and odds | `PromotionResource.prestige`, `ShowManager._resolve_title_match`, `RANK_ADVANTAGE_PER_TIER` | Fame from a show is multiplied by prestige (0.5 at E up to 2.0 at S). Each promotion has one title. A PLE match is a title match when the player has 50 fame. Each rank of difference adds to the player's match score. |

The player's rank comes from fame alone (`GM._get_player_rank`): E under 20, then D at 20, C at 40, B at 55, A at 70 and S at 85.

## Decided shape

**One promotion, card position.** The six letters become the internal key for card position: E Opener, D Undercard, C Midcard, B Upper midcard, A Main event, S Headliner. The player only ever sees the names. The tables keyed by rank (stat ranges, fame floors, lifespans) stay. `prestige` moves to a table keyed by card position with today's values, so fame per show is unchanged. `get_promotion_for_rank` and the six-promotion loops are deleted. Its 9 call sites in 4 files migrate in the same change.

**Contract.** The player is under contract to the one promotion from day one. `contracted_promotion_id` always holds its id, so the tour rule `overlaps_booked_shows` warns on every tour that covers an episode. The weekly contract offer is replaced by the push announcement.

**Push.** A wrestler moves up one card position when they reach the next position's fame threshold (20, 40, 55, 70, 85) and have 5 wins and a winning record since their last push. The same rule applies to the player and NPCs. NPCs no longer change rosters when they move up. Nobody drops down the card yet.

**Shows.** The promotion runs 2 weekly shows. The count is data, so a third can come later. Each show has a name, a weekday, a home cast and two titles. NPCs are dealt to a home show. The player can work any episode. Shows are optional. A skipped episode costs nothing extra yet.

**Roster.** The roster keeps today's head count per card position: 2 anchors, 4 career NPCs and 2 transient slots, so 48 NPCs, split across the two home shows. An anchor that dies is replaced at its card position, as today.

**Opponents.** On an episode, the opponent comes from that show's cast at the player's card position. A rival or enemy can come from any show or position, and story events can override the pick.

**Match odds.** Delete `RANK_ADVANTAGE_PER_TIER`. A match is decided by combat score and the roll only. Before each match, the player sees the opponent's card position and a matchup read: Favored, Even, Underdog or Outclassed, from the combat-score gap.

**Titles.** Each show has a midcard title (for Midcard and Upper midcard) and a world title (for Main event and Headliner). NPCs hold all four at game start. The path to a title:

1. Being eligible by card position, or being the reigning midcard champion for the world title, plus 3 or more wins since the last PLE, qualifies a wrestler.
2. Before each PLE, each show books one No. 1 Contender's match per title. With 2 qualifiers it is singles, with 3 a Triple Threat, with 4 or more a Fatal 4-Way of the 4 with the most wins. NPCs fill it when the player does not qualify.
3. The winner gets the title shot at the PLE.

When a wrestler qualifies for both shows' titles, they challenge on the show they worked more episodes of in the last 28 days. A Big Four PLE defends all four titles. Other PLEs defend the titles that have a No. 1 Contender. Episodes see each title defended about once every 4 PLE cycles. A champion gets ×1.25 fame from every match. Title matches feed the rivalry system like any match, with more weight, and are not tied to feuds by rule.

**Grand Prix.** It is promotion-wide and draws from both casts. It is open to every card position, with the bracket seeded by card position.

**Season writer.** `ScheduleWriters.write_season` gets one promotion with two shows. It writes one TV slot per show per week, the PLEs and their tiers, and the Grand Prix rounds. The episode entries carry the show's id.

**Save format.** `SAVE_VERSION` goes to 2, and version-1 saves are refused, as `load_state` already does.

**Golden-seed hash.** World generation draws fewer numbers, so the hash changes. The commit explains it with a trace diff.

## Build order

1. Collapse to one promotion with card position, move prestige to card position, and migrate the 9 `get_promotion_for_rank` call sites. Contract from day one. Built.
2. Push rule for the player and NPCs, replacing the contract offer and the NPC roster transfer. Built.
3. Two shows with home casts. Opponent selection by show and card position. Built.
4. Remove `RANK_ADVANTAGE_PER_TIER`. Add the matchup read. Built: thresholds and win rates in `docs/experiments/matchup-odds.md`.
5. Titles per show, No. 1 Contender's matches with a multi-way resolver, title shots and defenses. Built: the rules are `Titles`, the booking is `ShowManager.book_episode` and `book_ple`.
6. Rerun the calendar experiments. Built: the numbers are in `docs/experiments/titles.md`. Measure:
   - appearances and fame against today's numbers;
   - title shots per PLE cycle, against the 2 to 3 cycle target;
   - win rates by stat gap, against "comparable stats, about 50/50".

## Later, not in this build

- Dropping down the card, and costs for skipped episodes.
- Contracts that lapse, switching promotions, and more than one promotion.
- A true brand split. Title matches booked by story onto episodes.
- Feud scenes beyond the rivalry record.
- Moves learned from opponents. Move odds from stats, tour style and species.
