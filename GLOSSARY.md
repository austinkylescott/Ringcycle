# Ringcycle

A career game about training one wrestler through a single, hidden lifespan: their training, tours and shows, and how they rise through the card of a promotion.

## Language

### Wrestlers and the promotion

**Wrestler**:
Any fighter on a **Promotion**'s roster, the player's or an NPC. Many wrestlers are clearly not human; nothing about the word assumes a person.
_Avoid_: Monster, fighter, character

**Promotion**:
The company that runs **Shows** and **PLEs** and holds a roster of **Wrestlers**. Only the company: never the act of moving up.
_Avoid_: Federation, league, company

**Contract**:
The one-to-one tie between the player's **Wrestler** and their **Promotion**. The player is under contract from day one.
_Avoid_: Signing, deal

**Card position**:
Where a **Wrestler** stands on their **Promotion**'s card: Opener, Undercard, Midcard, Upper midcard, Main event or Headliner. It is promotion-wide, the same on every **Show**.
_Avoid_: Rank, tier, level

**Push**:
A **Wrestler** moving up one **Card position**, earned by fame and wins.
_Avoid_: Promotion, rank-up, call-up

**Home show**:
The **Show** whose cast an NPC **Wrestler** belongs to. The player has none and works any **Show**.
_Avoid_: Brand

**Brand split**:
A story state in which **Wrestlers** may work only their **Home show**.

### The calendar

**Show**:
A recurring weekly program of a **Promotion**, with a home cast and its own **Titles**.
_Avoid_: Brand, program

**Episode**:
One night of a **Show**.
_Avoid_: Show (for a single night), TV show

**PLE**:
A **Promotion**-wide premium event, usually about one a month. Each has a PLE tier.
_Avoid_: PPV, special

**Big Four**:
The four major **PLEs** of a season.
_Avoid_: Tentpole

**Event**:
Anything dated a **Wrestler** can work: an **Episode** or a **PLE**.

**Grand Prix**:
A **Promotion**-wide tournament open to every **Card position**, seeded by **Card position**, whose final is a **PLE**.

**Tour**:
A booked block of two to three weeks away from the gym that holds the **Wrestler**'s days and trades them for stats and a chance at a move.
_Avoid_: Excursion (except inside a tour's name)

### Titles and stories

**Title**:
A championship that belongs to one **Show**. Each **Show** has a midcard title and a world title.
_Avoid_: Belt, championship (in code and docs)

**Title shot**:
A booked **Title** match.

**No. 1 Contender's match**:
The match whose winner gets the next **Title shot**: singles, Triple Threat or Fatal 4-Way by how many qualify.

**Rivalry**:
The relationship between two **Wrestlers**, as rival or enemy, built by the matches between them.
_Avoid_: Feud (for the relationship itself)

**Feud**:
The story the player sees, told from a **Rivalry**'s matches.

**Blow-off**:
The match that ends a **Feud**, usually at a **PLE**.

**Upset**:
A win over an opponent whose stats are clearly better.

**Matchup read**:
What the player is told of a match before it: Favored, Even, Underdog or Outclassed, judged from stats.
