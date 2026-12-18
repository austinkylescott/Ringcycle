# One promotion, with card position in place of six ranked promotions

Until the full game slice exists, the world has one promotion. The six promotions, one per rank E to S, collapse into it, and rank becomes **card position** on its card (Opener to Headliner). The letters survive only as the internal key for card position. The promotion runs two weekly **shows** (a data value, so story can add a third). Each show has a home cast and its own midcard and world titles. The roster is shared: NPCs belong to a home show, but the player can work either show. A true **brand split** is a later story feature. The player is under contract from day one, so the old contract offer has nothing left to decide.

We did it this way because the game is meant to feel like training a pro wrestler through real career beats: moving up one card, challenging for titles, choosing which show to work. Climbing a ladder of six separate companies does not feel like that.

## Considered options

- **Six promotions, one per rank (what was built).** Dropped. A promotion meant a skill band, not a company, and every rank-up was a move to a new roster.
- **One promotion with a full brand split.** Rejected for now. It would leave the player one show a week, against the intent that they choose between two shows.
- **Contract as a tryout, or as employment that can lapse.** Deferred to story. With one promotion it has nothing to decide yet.

## Consequences

- A **push** needs the next position's fame threshold plus 5 wins and a winning record since the last push. The same rule applies to the player and NPCs. Nobody drops down the card yet.
- A **title shot** goes to the winner of a **No. 1 Contender's match**: singles, Triple Threat or Fatal 4-Way, depending on how many qualify. To qualify, a wrestler needs title eligibility by card position (Midcard and Upper midcard for the midcard title, Main event and up for the world title, plus the reigning midcard champion) and 3 or more wins since the last PLE. NPCs fill the match when the player does not qualify. The target is a title shot every 2 to 3 PLE cycles for an eligible wrestler who works most episodes, tuned by sim.
- Titles change hands mostly at PLEs. At a Big Four PLE, all titles are defended. Episodes see a title defense about once every 4 PLE cycles. A title match is not tied to a feud by rule. It feeds the rivalry like any match.
- The match engine needs a multi-way resolver. Today every match is one-on-one.
- The world save changes shape, so `SAVE_VERSION` goes to 2.
