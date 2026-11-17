# o2-photonuc-settings — findings handoff
Date: 2026-11-17 (paper session; reading only, nothing run or edited in `phase0/`, `src/` or the interface sources).

Question (register open item O2, from `2026-11-04_em-photonuclear-swap.md` lines 249, 267): does the FLUKA.CERN interface's FLUKA initialisation enable the same PHOTONUC mechanisms, in the same materials, as the MAIA PHOTONUC cards of the FLUKA references? Since D16 (2026-11-16) this covers the neutron reference `flukapn_ref` / `fluka_pn` as well as the photon reference `photonuc` / `flukapn`.

Paths: interface sources are under `/scratch/jdervan/flukastudy/FlukaInterface_v114/` (the copy register M2 cites); FLUKA under `/scratch/jdervan/flukastudy/fluka4-5.2/`; others relative to `g4fluka/`.

## Claims

- **O2-1.** Claim: The interface sets the photonuclear flag to 1111 for every FLUKA material it creates: once for the dummy material at initialisation, and again for each new target (Z, A) at run time. It also sets the tabulation density `rhphnc` to 1. No interface option, environment variable or card changes these values.
  Evidence: `FlukaInterface_v114/source/fluka5/hadronic_interactions/interface_to_G4/fluka_interface.cc` lines 126–128 (`initialize()`: `phnccm_.rhphnc[mmat - 1] = ONEONE; phnccm_.ifphnc[mmat - 1] = 1111;`) and lines 504–506 (the same two assignments inside `if (initializeMaterial)`). `grep` for `ifphnc` / `rhphnc` over the whole `FlukaInterface_v114` tree finds only these four assignments (and the common-block include).
  Status: settled [M] (source reading).

- **O2-2.** Claim: Code 1111 means all four photonuclear mechanisms on. The FLUKA 4-5.2 manual (PHOTONUC, `WHAT(1)` ≥ 10) decodes the flag as ih + 10·id + 100·iq + 1000·ig, i.e. high energy, Δ resonance, quasi-deuteron and giant dipole resonance.
  Evidence: `fluka4-5.2/doc/FLUKA_Manual.txt` lines 16502–16537 (PHOTONUC `WHAT(1)`); `fluka4-5.2/include/phnccm.inc` (`IFPHNC (i)` = photonuclear flag for the i-th FLUKA material).
  Status: settled.

- **O2-3.** Claim: In both FLUKA references, the MAIA card `PHOTONUC 1.0 … BLCKHOLE @LASTMAT` is stored by FLUKA as code 1111 in every medium from 3 to the last material, slab materials included.
  - Neutron reference (`flukapn_ref`, W 1000 MeV s01, cycle 001): the echoed cards are `PHOTONUC 1.000 … 1.000 710.0` (plain, ELECTNUC) and `PHOTONUC 1111. … MUMUPAIR`. FLUKA prints "Gamma Photo-nuclear int. activated for media # N with code 1111" for N = 3 … 28, 26 media. Tungsten and BPE are media 23 and 28 (baseline-arm note A3).
  - Photon reference (`photonuc` / `flukapn`): the same three cards, and code 1111 in 26 media, in each `.out` checked (γ BPE 15, 50, 1000 MeV; γ W 200 MeV; e⁻ BPE 2000 MeV s01–s04).
  Evidence: `phase0/results/flukapn_ref/fluka_fluka_pn_W_1000MeV_s01/extract/fluka_fluka_pn_W_1000MeV_s01/fluka_fluka_pn_W_1000MeV_s01001.out` lines 225–231 (cards), 1346–1368 onward (activation lines); the rendered deck `…_s01.inp` lines 64–66; card rendering in `/scratch/jdervan/flukastudy/fluka_reference/scripts/run_case.sh` lines 137–141; `phase0/results/photonuc/fluka_flukapn_{gamma,em}_*/extract/*/*001.out` (`grep -a "Gamma Photo-nuclear int. activated"`).
  Status: settled [M].

- **O2-4.** Claim: **O2 answer:** the interface and both FLUKA references enable the same photonuclear mechanisms (all four, code 1111) in every material that matters for the slabs. On the mechanism and material settings, the interface's FLUKA photonuclear and the references' FLUKA photonuclear are set up identically.
  Evidence: O2-1 to O2-3.
  Status: settled. Closes O2 for the mechanism and material flags.

- **O2-5.** Claim: The interface computes the γ cross section with FLUKA's own photonuclear routine (`pphcho_`) for the material it has just set up, divides out the tabulation density (`rhphnc` = `rho` = 1) and converts to a per-atom cross section. e± get zero cross section, so electronuclear stays in Geant4 (register M6). The references' ELECTNUC and MUMUPAIR cards therefore have no interface counterpart, and none is needed.
  Evidence: `fluka_interface.cc` lines 304–317.
  Status: settled (source reading).

## Caveats and unverified assumptions

- **Not compared: photonuclear settings other than the on/off flag.** Common `PHNCCM` also holds per-mechanism cross-section weights (`WQUADE`, `WGDRTT`, `WGDELT`, `WGAMHG`), the E2 cross-section option (`IE2SGM`, `FIVGQR`) and the lepton-virtual-photon flag (`ILPVPH`) (`fluka4-5.2/include/phnccm.inc`). The interface never assigns them, so they keep whatever `cmsppr_()` / `zeroin_()` set (`fluka_interface.cc` lines 96–99). The reference decks set none of them on a card. Whether `DEFAULTS PRECISIO` changes any of them in the standalone runs can't be read: FLUKA's input parsing ships compiled only, and the `.out` files don't print them. [O]. The photonuclear source-term agreement with the swap (register P1: W interactions 1.0088–1.0581, BPE 0.9970–1.0051) is consistent with them matching, but doesn't show it.
- O1 (whether γ is a *supported* interface projectile) is a separate question and remains open (asked 2026-11-09).
- Only the W 1000 MeV `flukapn_ref` cycle-001 output was checked line by line on the neutron side. The cards come from one template rendering (`run_case.sh -P`), so the other points should be identical; their activation lines weren't grepped.

## Register rows affected

- Open item O2 ("Open items for the user", item 4): close for the mechanism and material flags, keep the caveat above.
- M9, P1: O2 no longer qualifies them; O1 still does.
