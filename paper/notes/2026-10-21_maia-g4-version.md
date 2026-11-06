# maia-g4-version — findings handoff
Date range / commits: session `f3edf73b`, 2026-10-21 → 2026-10-23. Filename date 2026-10-21: that is the session's only physics-relevant work (the Geant4 version check). Its only activity on 2026-10-23 was a reply to another session about pending g4fluka edits (there were none), which is not physics work. So this file deviates from the manifest's expected name `2026-10-23_maia-g4-version.md`. This session produced no `g4fluka` commits. Evidence was re-checked read-only on 2026-11-05 for this handoff.

## Claims
- Claim: The MAIA software stack used in `/scratch/jdervan/maia_hackathon` runs Geant4 11.4. Every DD4hep/ddsim overlap-check log in the hackathon scratchpad prints the banner `Geant4 version Name: geant4-11-04 [MT]   (5-December-2025)`.
  Evidence: `/scratch/jdervan/maia_hackathon/scratchpad/overlapDump_{MAIA_v0,MAIA_v0_v2,MAIA_v0_engulf,MAIA_v0_innermatch,MAIA_v0_narrowwall,MuColl_v1,MuSIC_v2}.txt`. The banner is at line 394 of `overlapDump_MAIA_v0.txt`, and the same banner appears in all 7 files (lines 347–398). The files date from 2026-08-18 to 2026-08-20; `overlapDump_MAIA_v0.txt` loads `k4geo/MuColl/MAIA/compact/MAIA_v0/MAIA_v0.xml`. Command: `grep -n 'Geant4 version' scratchpad/overlapDump_*.txt`.
  Status: settled (for "11.4"; see the next claim for the patch level).
- Claim: The banner has no patch suffix (`geant4-11-04`, not `geant4-11-04-patch-NN`). By Geant4's naming convention, that would make MAIA's build 11.4.0, not 11.4.2, the version the paper uses (C1). The naming convention, and that 2025-12-05 is the 11.4.0 release date, are from memory; no file checked.
  Evidence: the same banner lines as above. The convention itself has not been checked against Geant4 release notes.
  Status: open.
- Claim: The hackathon's batch jobs set up the MAIA stack by running `source /opt/setup_mucoll.sh` inside the container `/cvmfs/unpacked.cern.ch/ghcr.io/muoncollidersoft/mucoll-sim-ubuntu24:v3.1-amd64`.
  Evidence: `/scratch/jdervan/maia_hackathon/condor/digi_reco_bib_prod.sh` (lines 10, 33) and `condor/digi_reco_bib_test.sh` (lines 8, 25); `setup_mucoll.sh` also appears in `digi_reco_bib_native.sh` and `digi_reco_bib_displays.sh`.
  Status: settled as a description of the scripts. It is open whether the overlap dumps were made in this same v3.1 image: the dumps don't record the image or a release tag.
- Claim (superseded): `Geant4 10.2.2`, found by a text search of the hackathon tree, is not the version in use. It comes from historical release notes for the geometry package.
  Evidence: `/scratch/jdervan/maia_hackathon/k4geo/doc/ReleaseNotes.md`.
  Status: superseded (by the runtime banner above, 2026-10-21). A text search alone misleads here.

## Methods details worth stating in the paper
- The methods sentence "Geant4 11.4, as MAIA uses" is supported by the runtime banner. "11.4.2, as MAIA uses" (wording in `phase0/PAPER_FRAMING.md` line 19) is not: the banner indicates a different patch level (open claim above).
- Suggested provenance pointer: the muon-collider simulation image `mucoll-sim-ubuntu24:v3.1` and the ddsim banner. Not a path in a personal scratch area.

## Caveats and unverified assumptions
- The patch level inferred from the banner relies on Geant4's naming convention (from memory; no file checked).
- The overlap dumps were made from 2026-08-18 to 2026-08-20. If MAIA's software release has changed since, the version may differ. Not checked.
- That the overlap dumps and the condor jobs used the same image is assumed, not shown.

## Open questions
- Exact Geant4 patch level in MAIA. To resolve it without new physics runs: inside the v3.1 image, run `geant4-config --version` after `source /opt/setup_mucoll.sh`, or check the image's Spack/Key4hep package list. This is a read-only check, but it runs a container, so it's the user's call.
- If MAIA is on 11.4.0, does the paper need to say 11.4.0 vs 11.4.2 makes no difference? The relevant changes (nRadCaptureHP default capture, #2660) are 11.4 features per memory note `g4v114-pilot`, but no 11.4.0 test exists.

## Claim check
- C1: not-my-area. Related: MAIA itself runs `geant4-11-04` with no patch suffix (likely 11.4.0, open). C1's statement of what the paper uses is unaffected, but any "as MAIA uses" phrasing tied to 11.4.2 should be checked (`phase0/PAPER_FRAMING.md:19`).
- C2: not-my-area
- C3: not-my-area
- C4: not-my-area
- C5: not-my-area
- C6: not-my-area
- C7: not-my-area
- C8: not-my-area
- C9: not-my-area
- C10: not-my-area
- C11: not-my-area
- C12: not-my-area
- C13: not-my-area
- C14: not-my-area
- C15: not-my-area
- C16: not-my-area
- C17: not-my-area
- C18: not-my-area
- C19: not-my-area
- C20: not-my-area
- C21: not-my-area
- C22: not-my-area
- C23: not-my-area
- C24: not-my-area
- C25: not-my-area
- C26: not-my-area
- C27: not-my-area
- C28: not-my-area
- C29: not-my-area
- C30: not-my-area
- C31: not-my-area
- C32: not-my-area
- C33: not-my-area
- C34: not-my-area
- C35: not-my-area
- C36: not-my-area. This session only got a heads-up on 2026-10-23 that another session was adding the Celeritas build (commit `607847f`); it did no Celeritas work.
- C37: not-my-area
- C38: not-my-area
