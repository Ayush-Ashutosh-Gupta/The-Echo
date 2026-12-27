# The Echo

**Studio:** Oganesson Studios (AAG Studios — AAG AI Maniac Builder)
**Genre:** Single-player psychological horror, narrative-driven
**Scope:** Six-part campaign, 6 to 8 hours
**Status:** Design and narrative phase

> A Tragedy of Hubris, Guilt, Betrayal, Sacrifice and the Cost of Closing the Rift.

## What The Echo Is

The Echo is a single-player psychological horror game about two architects, the cages they built, and the children murdered to power them. You are not a soldier. You are an architect who understands geometry that the monsters do not. You win by knowing the building, not by shooting.

The Agency found the Void, a dimension of pure potential energy, and built cages for the things that came through. Each cage needed an architect and five children. Keeper-118 built the 118th cage on Site-47, then had his memory erased. When that cage fails, the Agency puts his memory back by force and sends him to fix what he made. Across six parts he survives a shifting island, crosses a dead sea, meets a second keeper in submerged caves, and finally closes the rift — at the cost of one life.

The story is not about saving the world. It is about two men learning what they built, and one of them choosing to die so the other can live. The motif of the series is the phrase "let's keep it that way."

## Documents

- [Game Design Document](docs/gdd.html) — pitch, pillars, core loop, mechanics with rules and numbers, entity profiles, the Agency, level list per part, UI, audio, art, accessibility, tech scope.
- [Complete Story](docs/story.html) — single-page telling of all six parts in order, every locked line verbatim, no scene summarized away.
- [Storyline Hub](docs/storyline/index.html) — six-part narrative treatment, one page per part, with a shared nav.
  - [Part I — The First Entity](docs/storyline/part-1.html)
  - [Part II — The Lighthouse Incident](docs/storyline/part-2.html)
  - [Part III — The Sea of Death](docs/storyline/part-3.html)
  - [Part IV — The Caves of Doom](docs/storyline/part-4.html)
  - [Part V — The Man Left Behind](docs/storyline/part-5.html)
  - [Part VI — The Final Sacrifice](docs/storyline/part-6.html)
- [LICENSE](LICENSE) — all rights reserved.

## The Six Parts at a Glance

| Part | Title | Lead | Setting | Entity | Words |
|------|-------|------|---------|--------|-------|
| I | The First Entity | Keeper-118 | Site-00 memory, Site-47 shore | The First Entity | ~3,050 |
| II | The Lighthouse Incident | Keeper-118 | Site-47 island | The First Entity | ~2,600 |
| III | The Sea of Death | Keeper-118 | The Death Sea | The First Entity, ghosts | ~2,650 |
| IV | The Caves of Doom | Keeper-103 | Site-91 submerged lab | The Blind Behemoth | ~2,680 |
| V | The Man Left Behind | Both | Road to Site-00 | None (memory) | ~3,000 |
| VI | The Final Sacrifice | Both | Ruins of Site-00 | Both entities | ~3,030 |

Total storyline prose: about 17,000 words across six chapters.

## Cast

- **Keeper-118** — architect of the 118th cage; protagonist of Parts I, II, III, VI. Has no one left; sacrifices himself in Part VI.
- **Keeper-103** — architect of the 103rd cage; protagonist of Parts IV, V, VI. Has someone to live for; is the man left behind.
- **The Agency Operative** — faceless, black suit; delivers the serum in Part I.
- **The murdered children** — illusions and ghosts; 3 to 5 encounters in Part II; voices on the phone in Part III.
- **Surviving children and teammates** — 1 to 2 children and 1 to 2 teammates in Part IV.

## Entities

- **The First Entity (Entity-118)** — humanoid silhouette, constantly shifting form, reality distorts around it, eyes glow red when hunting. Learns player patterns, cuts off escape routes, stalks methodically, manipulates geography. Weakness: Void geometry knowledge. Parts I, II, III, VI.
- **The Blind Behemoth (Entity-103)** — 15 ft tall, no eyes, mouth full of concentric teeth, bioluminescent veins that pulse with each echolocation wave. Hunts by sound every 30 to 60 seconds; causes bleeding ears and hallucinations. Weakness: silence. Parts IV, VI.

## Locations

- **Site-00** — birthplace of the First Entity; ruins in Part VI; floor -23 holds the rift.
- **Site-47** — island; the Lighthouse and gyro sphere; Part II.
- **The Death Sea** — the long crossing; Part III.
- **Site-91** — submerged lab and caves; Part IV.

## Mechanics Summary

- **Neural Blackout System** (Parts I, II, III, VI): random interruptions; screen floods with water, bubbles, darkness; controls unresponsive 5 to 15 seconds; cannot be skipped or paused.
- **Architectural Knowledge** (Parts I, II, VI): identify structural weaknesses, hidden passages, and security overrides from environmental clues.
- **Survival Management** (Part III): food, water, rest meters; time dilation of 1 real hour = 7 in-game days.
- **Echolocation Stealth** (Part IV): freeze during sound waves every 30 to 60 seconds; silence evades; children add escort tension.
- **Dual Character Control** (Part VI): switch between Keeper-118 (puzzles and strategy) and Keeper-103 (combat and distraction) in real time.

## The Agency

Established after discovering the Void. Goal: weaponize it for military and political dominance. Opening a rift requires 5 children (innocence as fuel), an architect to build containment, and Void energy from a previous rift. Each entity is both weapon and warning. The Agency is faceless: black suits, no names, no individual accountability, only the SYSTEM survives.

Keeper number rule: the Keeper number equals the entity they caged. Keeper-118 built the cage for the 118th entity. Every rift opening cost 5 children. Over 118 openings means over 500 children murdered.

## Repository Structure

```
The-Echo/
├── README.md
├── LICENSE
└── docs/
    ├── style.css
    ├── gdd.html
    ├── story.html
    └── storyline/
        ├── index.html
        ├── part-1.html
        ├── part-2.html
        ├── part-3.html
        ├── part-4.html
        ├── part-5.html
        └── part-6.html
```

## License and Credit

All rights reserved. See [LICENSE](LICENSE). Published for portfolio and demonstration only. Credit: Oganesson Studios — AAG Studios, AAG AI Maniac Builder. © 2026 Ayush Ashutosh Gupta.
