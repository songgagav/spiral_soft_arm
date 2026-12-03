# B32 v26 — the bay with the dual-ideal-diode architecture

**Status:** candidate. The ideal-diode devices themselves are placeholders (the
selection is deferred). Not a print release, not a water release.

> **A note on the numbering.** This folder contains two different "v26"s, and
> they are not the same thing:
>
> * **`B32_v26_电子仓检修盖与法兰环.step`** — the *service deck and collar*,
>   built by `generate_service_deck.py`. Its "v26" is a **B32 part number**,
>   not a bay design generation.
> * **`B32_v26_双路理想二极管电子仓.step`** — this work. Its "v26" is the
>   **bay design generation** (v24 selected hardware → v25 power input and
>   M28 → **v26 the dual-ideal-diode power path**).
>
> The next bay generation would be v27; the v27 already in the repo
> (`integrated_assembly_v27_1m_modular_m2006`) is the *whole machine*, a
> different namespace again.

---

## What changed, and why

v25 is the confirmed power-input and M28 interface bay: the regulator, the cell
stack, the confirmed 38.5 mm M28 socket, with the upper stack lifted 7 mm to
clear the socket's tail.

v26 is **the same bay with the power path changed to the dual-ideal-diode
architecture**.

### DELETED — the UPS (100 × 50 × 15 mm)

The UPS's job was to hold the bus up across a source change. The OR node does
that job better: ideal diodes switch in **microseconds** instead of tens of
milliseconds, they have no standing loss, and the UPS was the least-documented
component in the machine.

Its slot was also **15 mm wide — less than one 21700's 21.55 mm diameter**, so
it could never have held a cell. It is exactly where the new electrical parts
go.

### DELETED — the v24's single-channel ideal diode

The v24 carried one 30 × 16 × 3 placeholder (x 18…48, y −39…−23, z −216…−213)
for the old single-path design. The dual architecture needs **two channels**,
one per source. Keeping the old one would leave a third, redundant board in
the bay.

### ADDED — the dual-channel module and the switching capacitor

*** THE IDEAL DIODE IS ONE DUAL-CHANNEL MODULE, NOT TWO BOARDS. ***

| part | size | position (AABB) | role |
|---|---|---|---|
| **ideal diode module** | **24.5 × 16 × 10** | **x −35…−7, y −10.5…7, z −215…−205** | **one module, two dies**: channel D1 is the **shore's** diode (stops the pack back-feeding the shore) and channel D2 is the **pack's** diode (stops the shore charging the pack) |
| switching capacitor | **Ø35 × 50, upright** | centre (22.5, 0.5, −93) | holds the OR node up while it falls 9.2 V when the shore is cut |

*** THE MODULE IS MODELLED AT THE DEVICE's REAL SIZE. *** The old boards
were 30 × 16 × 3 placeholders reused from the v24's envelope; the selected
device is 24.5 × 16 × 10, and the generator now searches for the space at
**that** size. It found **32698 candidates** and took the one nearest the
regulator.

The module is mounted on the UPS's old backing wall (x 5…7, z −200…−96),
which is **kept** and re-used. The UPS itself is **deleted**.

---

## The capacitor's requirements

* **35 V, never 16 V.** The node reaches 24.0 V with the shore present; a 16 V
  part would fail immediately.
* **2200 µF** gives a **9.89 ms** transition — inside the 20 ms start-up
  specification in `v29_regulator_nameplate_spec.md`.
* **Sealed (vented) type only.** An unsealed electrolytic leaks its electrolyte
  when it sits unused.

### Why an electrolytic is admissible here

The electronics bay **is a trapped dry cavity** once the complete seal kit is
fitted: `_v29_sealing_kit.json` reports `the_bay_is_trapped = True` with
5313 L of enclosed volume, no longer in communication with the sea. (As built,
before the kit, the bay reaches the sea — `the_bay_reaches_the_sea = True`.)

---

## The positions are searched, not chosen

This is the part of the work with the most instructive failure.

**The first version placed the capacitor by eye**, at x 9…44, z −189…−139.
The boolean audit caught it: **12 435 mm³ of overlap with the controller**,
which spans x 28…38, z −178…−95. The hand-placed capacitor went straight
through it.

**The first search then reported that a 35 mm capacitor had nowhere to go.**
That was an artefact of a **bounding-sphere filter**, not of the geometry: a
box's bounding sphere is huge (the controller's is 49 mm of radius), so it
rejected feasible points. The exact-distance-to-AABB filter finds thousands
of places.

> **Without the boolean verification as the decider, a filter artefact becomes
> a design conclusion.** That is the same lesson as the false interference
> reports this project keeps meeting.

### *** AND THE FILTER HAD TO MEASURE THE CANDIDATE, NOT ITS CENTRE ***

The next version of the filter measured the **centre point's** distance to
each obstacle and compared it with the candidate's half-width. That is
wrong: a 30 mm wide board whose centre sat 16 mm from the UPS's backing
plate (x 5…7) was let through — but the board spans x −10…20 and passes
**straight through the plate**.

The filter now measures the distance between the **candidate's own AABB**
and each obstacle's AABB. Fixing it cut the capacitor's valid candidates
from **2140 to 912** — and **that 1228 delta was exactly the collisions the
broken filter had been passing.**

### *** AND THE MAIN OVERLAP AUDIT COULD NOT SEE IT ***

The backing plate is a `part`, not a `body`, and the repo's audit set
deliberately excludes the parts (the cell carrier's sleeves wrap the cells
on purpose). So a part that a new board must mount **on** is still an
obstacle **to** that board. The generator adds it to the obstacles for the
boards explicitly, and has a dedicated negative control for it.

### And the search runs against **v25**, not v24

v25 lifted the regulator, the cell carrier and the cells by 7 mm. A position
that is clear in v24 can be **inside a cell** in v25. The first version of this
generator searched the v24 geometry, and the physics_review script kept its own
separate copy of the same search — **two copies of one fact, already
diverged**. v26 now searches the real v25 geometry, and the physics_review
script **reads the CAD's result instead of recomputing it**.

### The search's two phases

1. a cheap **exact distance to each obstacle's AABB** — removes only points
   that cannot work;
2. an **OCC boolean intersection** on the survivors — **this decides**.

Ranking is by a design criterion, not proximity: the capacitor serves the OR
node at the regulator's input, so the wiring wants it near the regulator, off
the wall, and reachable at service.

---

## Running it

```
python.exe -X utf8 generate_dual_diode_bay.py
```

Writes `v26_装配空间审查.json`. The generator **does not** export STEP yet —
the v26 assembly export is done: the STEP is written and **re-imported and
verified** (37 solids, valid BREP), as the v25 export does.

## Self-check: 15 checks, 8 negative controls, 0 failures

The negative controls are the point:

1. the boolean test must find a **planted** overlap and not report the
   separated pair;
2. the UPS must **not** be in the v26 bay;
3. the v24's single-channel ideal diode must be **replaced**, not joined;
4. the capacitor's position must come from a search that found **many**
   candidates -- *a search that finds almost nothing is a filter artefact*;
5. a capacitor **too big for the cavity must find no place**;
6. the diode boards must **clear the backing plate as a solid** -- the
   backing is a `part`, so the main overlap audit cannot see this;
7. the two boards must **not share a z band** (they stack on the wall);
8. the pre-filter must **reject** a candidate that straddles the backing
   plate -- *the first filter measured the centre, not the candidate, and
   let it through*.

## What the generator writes

| file | what |
|---|---|
| `B32_v26_双路理想二极管电子仓.step` | the assembly, **37 solids, re-imported and valid** |
| `v26_装配空间审查.json` | the audit, including all 15 self-checks |
| `v26_parameters.json` | **the searched positions, written back by the generator** |

*** The positions are NOT transcribed into the parameters file. *** They are
searched, verified by boolean, and written back by the generator after the
verification passes. A transcribed position is a lie waiting for the next
search to change.

## Still unverified

* the ideal-diode module's **Vf curve** (the "20 mV minimum drop" is not a
  working-point drop, and the sealed dry bay's heat is sized from it);
* the module's **SOA at the motor's stall current**;
* the capacitor's ripple current and temperature rise;
* the regulator's start-up time and efficiency curve;
* the C620's bus-side undervoltage cutoff (assumed 15–19 V).
