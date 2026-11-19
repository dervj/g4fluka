# nohp-illustration — findings handoff
Date range / commits: 2026-11-19 (single session; date of the runs and the figure). `g4fluka` branch `phase0`: `5ac4680` (switch, build script, config, campaign), `4c5f749` (figure script).

## Purpose (user, 2026-11-19)

A side plot for paper 1, purely illustrative. It shows that Geant4 is a toolkit with many open choices, so an "out-of-the-box" configuration isn't very meaningful. That supports building the swap-ready baseline (D15) rather than comparing against a default list. Caption only: no discussion of the features in the spectrum, no overselling. The user chose the point before any data existed.

## Claims

- Claim: Figure: exiting photon spectrum, BPE 10.5 cm, 10 MeV neutron beam. FLUKA 4-5.2 reference vs Geant4 11.4.2 stock `FTFP_BERT`: no NeutronHP, no NRESP71, all-time scoring. Visibly different from FLUKA. The baseline (`FTFP_BERT_HP` + NRESP71 + capture fix + prompt scoring) agrees with FLUKA at this point.
  Evidence: `phase0/results/paper/nohp_bpe10_photon.{pdf,png}`, made by `phase0/paper_fig_nohp.py`. Data: campaign `nohp_illus`, config `native_v114_nohp`, vs `flukapn_ref` / `fluka_pn`. The baseline agreement is register B7: `v114b` BPE 10 MeV BdxPhot 0.9780±0.0060 (`notes/2026-11-17_baseline-arm.md` line 120).
  Status: settled.
- Claim: Why this point: 10 MeV is below the interface threshold, so the baseline and the Geant4+FLUKA configuration are identical there (register B3). Any difference from FLUKA therefore comes only from Geant4-side choices. At ≥50 MeV in BPE, the Geant4 hadronic models alone put photons at 2.5–3.4× FLUKA, which would mask the point.
  Evidence: `notes/2026-11-17_baseline-arm.md` B3 (line 82) and the B7 table (lines 121–125).
  Status: settled.

## Methods details worth stating in the paper (caption level)

- Same geometry, scorers and statistics as the baseline arm: 10 seeds × 100 000 events. Geant4 11.4.2, production cut 0.1 mm.
- Stock `FTFP_BERT` in 11.4.2 has neither NeutronHP nor RadioactiveDecay. So NRESP71 and the capture-isotope fix have nothing to act on, and prompt vs all-time scoring makes no difference. The plot illustrates "an unconsidered list choice", not each setting separately. A caption shouldn't credit the difference to NRESP71 or to prompt scoring.

## Caveats and unverified assumptions

- Don't quote the integrated photon count. It is 0.9797 ± 0.0053 of FLUKA, close to the baseline's 0.9780, by coincidence. The difference is in the spectral shape.
- Ran locally through the production job script (`run_v114m_local.py`), not on OSPool. Binary `build_nohp/g4fluka`, md5 `0252f811fbe0`: current sources plus the env-gated `G4FLUKA_NOHP=1` switch. It is not the frozen baseline binary; the native `FTFP_BERT_HP` path is unchanged by the switch.

## Open questions

- None for the plot.
- Placement depends on the possible merge of sections 2 and 3. The user is leaning toward merging them, but will decide only after section 3 drafting is complete (not acted on as of 2026-11-19). The figure fits either way, next to the baseline definition (M6) or the "what you must match" material.

## Claim check

- C1–C6: not-my-area (this session added one illustrative arm and touched none of the paper arms).
