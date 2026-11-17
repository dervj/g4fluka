# Handoff: why is the γ 15 MeV beam the exception in the W photonuclear deficit?

Brief for a separate chat. Written 2026-11-09 by the paper-decisions session (D6, `paper/DECISIONS.md`). Read `paper/CLAUDE.md` for the evidence rules. This is a paper-support check: it reads existing outputs and reports the result. It doesn't change the paper files.

## The claim to verify

Register P5 (`paper/notes/_claims_register.md`), from `phase0/EM_SHOWER.md` §1.2 and line 19 [M]:
- At every W photon-beam point except 15 MeV, fewer neutrons per interaction in the GDR band (10–25 MeV) carry 81–107% of the Geant4 11.4.2 photonuclear neutron deficit.
- At the 15 MeV beam, the interaction rate (W interactions 0.888 of FLUKA's) carries 55% and n/int 45%.

The paper session proposed an *explanation* of why 15 MeV is different: the 15 MeV primaries sit inside the GDR band, so Geant4's lower GDR cross section (0.88–0.95 of FLUKA's, `EM_SHOWER.md` §1.1) acts on most interactions directly. At the higher beams, the GDR band is reached only by shower secondaries, and other bands with ratio ≥1 dilute it (overall interactions 0.98–1.05). **That explanation is an inference [I]. The user wants it verified before it goes in the paper.**

## What would settle it

1. From existing outputs, the share of W photonuclear interactions in each photon-energy band, per beam, for both codes.
   - Is the 15 MeV beam's interaction count dominated by the 10–25 MeV band?
   - Does band share × band cross-section ratio reproduce the overall interaction ratio (0.888 at 15 MeV; 0.98–1.05 elsewhere)?
2. Whether the rate part of the deficit in table [7] at 15 MeV sits in the GDR band, or partly in the <10 MeV sub-threshold band (ratio 1.67–1.85, n/int 0.17), which would complicate the story.
3. A consistency point: P5 gives 0.888 (`photonuc_v114u`), while P4 gives 0.8906796581742674 (`photonuc_v114p`) for W interactions at 15 MeV. These are different campaigns; say which one the paper should quote.

## Where to look (read-only)

- `phase0/results/photonuc_v114u/analysis/emshower.txt`: tables [7] (deficit split by projectile class × band, rate vs n/int) and [8].
- `phase0/EM_SHOWER.md` §1.1 (cross section per band) and §1.2 (budget).
- `phase0/results/photonuc_v114p/analysis/pn_source.csv` (paper mechanism arm).
- The script that writes `emshower.txt` (see `EM_SHOWER.md` for its name) shows how the bands are defined.

## Rules

- No new runs. If the existing tallies can't answer it, say so and describe the run that would.
- Quote numbers exactly, with file and line.
- Report back as a findings note `paper/notes/2026-11-DD_gdr-15mev.md` and add it to `paper/notes/_manifest.md`. The paper session then updates register P5 and D6.
- Tag the result [M] if the band shares are measured directly, otherwise [I].

## Until it comes back

The draft uses the wording without the explanation: "except for the 15 MeV beam (the lowest photon energy), where the lower GDR cross section carries 55%".
