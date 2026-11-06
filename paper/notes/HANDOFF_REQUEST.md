# Findings handoff request (paste into an existing session)

> **TOPIC:** `<fill in from paper/notes/_manifest.md, e.g. em-shower>`

We are starting the paper write-up. Your work in this session is one of the sources. Please write a findings handoff: **one file**, nothing else.

## What to do

1. Read `/scratch/jdervan/flukastudy/g4fluka/paper/CLAUDE.md` first. It has the paper's scope, the rules for evidence and status, and where things live.
2. Write exactly **one** file: `/scratch/jdervan/flukastudy/g4fluka/paper/notes/YYYY-MM-DD_<topic>.md`.
   - `YYYY-MM-DD` is the date of this session's **last physics work** (the last run, measurement or analysis), not today's date.
   - Exception: if the conclusions changed materially after that date (a reinterpretation, a correction, or a new attribution, even without new runs), use the date of that last change instead. Results may have been revised later through crosstalk with other sessions.
   - State which date you used, and why, on the "Date range / commits" line.
   - `<topic>` is the TOPIC above.
3. **Don't rerun anything.** No jobs, analysis scripts, builds or plots. Don't edit any other file: not code, results, `phase0/*.md`, memory notes, nor other notes in `paper/notes/`. Don't commit. Read-only commands (`cat`, `grep`, `git log`/`git show`, listing result files) are fine and encouraged for finding evidence pointers.
4. **Say plainly when you are working from memory** (this conversation's context or its summary) rather than from a file you've just read. Write "(from memory; no file checked)" next to that claim, and give it status `open` unless you then find the file.
5. **Record dead ends and overturned conclusions explicitly.** List them as claims with status `superseded (by what, when)`. Include hypotheses that turned out wrong, approaches abandoned, and numbers later corrected. The paper may need them for its narrative, and leaving them out hides why the final configuration looks the way it does.
6. Copy numbers **exactly** as they appear in their source, and cite that source. Don't round or re-average. Use absolute dates.

## Template (use it as is; add the "Claim check" section at the end)

```markdown
# <topic> — findings handoff
Date range / commits:
## Claims
- Claim:
  Evidence: <path / run ID / script / config>
  Status: settled | superseded (by what, when) | open
## Methods details worth stating in the paper
## Caveats and unverified assumptions
## Open questions
## Claim check
- C1: confirm | contradict | not-my-area — <evidence, required for contradict>
- C2: ...
```

Notes on the template:
- **Date range / commits:** the dates of your work, and the `g4fluka` commit hashes it produced (`git log` will show them).
- **Claims:** one bullet per finding, including superseded ones. Make the evidence pointer specific: a file path relative to `g4fluka/` or absolute, a campaign name or OSPool cluster number, a script with its arguments, a config name, or a commit hash.
- **Methods details:** settings, versions, scorer definitions, statistics, workarounds and tools that a methods section or appendix would need.
- **Caveats:** anything assumed but not tested, anything that depended on a choice someone could question, and known flaky behaviour.
- **Open questions:** what's unresolved, and what you'd need to resolve it.

## Claim check

Below is the current list of key claims as one session (the paper-split session) understands them. For **each** number, write one line in the "Claim check" section:
- `confirm`: your work supports it; cite your evidence if you have it.
- `contradict`: your work says otherwise. **Evidence is required**, and say what you think the correct statement is.
- `not-my-area`: your session didn't touch it.

Don't fix the claims in place. Contradictions go in your file, and a later session logs the conflict for the user. Paths are relative to `g4fluka/`.

### Configurations and methods
- **C1.** The paper's comparison uses Geant4 11.4.2 (LCG_110a), the FLUKA.CERN interface as shipped with 11.4.2 (FlukaCern-V11-03-04), and FLUKA 4-5.2 with DEFAULTS PRECISIO. [`phase0/PAPER_SPLIT_ROADMAP.md` B6; `build_g4v114_fluka.sh`]
- **C2.** Both codes use JEFF-3.3-based low-energy neutron data: G4NDL as used here is JEFF-3.3-based, and FLUKA PRECISIO uses the pointwise JEFF-3.3 library. So there is no library mismatch. [`interfacediag/W50_LIBRARY_CONFOUND_CHECK.md`]
- **C3.** The interface replaces hadron inelastic only (all hadrons in the paper's configuration). Hadron elastic (CHIPS above 19.5 MeV), NeutronHP below 20 MeV, and EM stay Geant4. [`phase0/PAPER_FRAMING.md`, BPE 100 MeV item; roadmap §3d]
- **C4.** The interface's coalescence and heavy-fragment evaporation flags must be off to match plain-PRECISIO FLUKA. With them matched, W exiting neutrons interface/FLUKA are 1.006105789761716 at 200 MeV and 0.9699918570627053 at 500 MeV (Geant4 11.2). The earlier ~5% W neutron deficit was this settings mismatch. [campaign `wave1`; `phase0/analyze_wave1.py` → `phase0/results/wave1/wave1_summary.csv`, rows "interface/FLUKA, flags off", BdxNeut]
- **C5.** The interface copy shipped with Geant4 11.2.0 (FlukaCern-V11-01-00) rotates the final state of non-+z projectiles twice; this was fixed in FlukaCern-V11-02-01. On 11.2 the fix changes W exiting neutrons by 1.024, 1.035 and 1.025 at 200, 500 and 1000 MeV (±0.004). Using 11.4.2 avoids it. [campaign `dirfix`; `phase0/analyze_dirfix.py`; `PAPER_FRAMING.md`]
- **C6.** The unified configuration (config `allhad_c0h0_v114p`, frozen binary md5 14f3acd99cf4) is:
  - the interface on all hadrons, coalescence and heavy-fragment flags off;
  - NRESP71 on;
  - the capture-isotope fix from Geant4 PR #119, compiled in as a renamed copy (`G4FLUKA_CAPXS=pr119`);
  - RadioactiveDecay on, with scoring prompt by decay type.

  [`phase0/make_jobs.py` G4_CONFIGS; roadmap §2]
- **C7.** "Prompt" is a decay-type tag (`*Prompt_*.csv` scorers), not a time window. No single time cut works for both W (isomers 5 s–100 s are prompt in FLUKA) and BPE (¹⁰C/¹¹C β⁺ are delayed). [`phase0/W_DECAY_EDEP.md`; `PAPER_FRAMING.md` Part B table]
- **C8.** The FLUKA neutron-beam reference is the cluster-made campaign `wave2`, config `fluka_none`. It supersedes the Mac Flair exports in `imports/*.lis`. [`phase0/analyze_wave2.py`; campaign `wave2`]
- **C9.** In the neutron-beam FLUKA reference, PHOTONUC was active only in hydrogen; this is negligible for neutron beams. [roadmap §3d]
- **C10.** The exit spectra stop at 0.5 GeV. The BPE 1 GeV exit ratios therefore describe the secondary component only (the transmitted beam is ~88% of primaries). [roadmap §3d]
- **C11.** The paper's beam energies are 0.1–1000 MeV; there is no 1–5 GeV extension (decided 2026-10-12). [`phase0/PAPER_FRAMING.md` Part A]

### Neutron beams (unified configuration `v114p`, 10 seeds per point, vs FLUKA `wave2 fluka_none`)
- **C12.** Exiting neutrons:
  - W at ≥50 MeV: 1.0706, 1.0374, 1.0211, 1.0119, 1.0096 (50–1000 MeV);
  - BPE at ≥1 MeV: 0.9952–1.0133.

  Neutron track length: W 0.9989–1.0087, BPE 0.9864–1.0022. [`phase0/results/v114p/compare_v114u.txt`]
- **C13.** Energy deposited, prompt, at 0.1, 1, 10, 50, 100, 200, 500 and 1000 MeV:
  - W: 1.0007, 0.9742, 1.0062, 0.9821, 0.9823, 0.9848, 0.9895, 0.9918;
  - BPE: 1.0006, 0.9993, 0.9984, 0.9581, 1.0204, 0.9885, 1.0005, 0.9865.

  [`phase0/results/v114p/compare_v114u.txt`]
- **C14.** The W 1 MeV energy-deposit gap comes from Geant4 NeutronHP inelastic on W: it drops the residual excitation in ~13% of interactions, 0.073 MeV per primary against a 0.078 ± 0.007 gap. There is no switch for it. [`phase0/W_DECAY_EDEP.md`]
- **C15.** By default the interface's BPE photons are 1.17–1.39 of FLUKA. This comes from two Geant4 settings outside the hadronic swap:
  - NRESP71 off: carbon break-up channels are de-excited by γ emission;
  - radioactive-decay photons: the ¹¹C/¹⁰C β⁺ 0.511 MeV line.

  With both matched, BPE photons are 0.97–1.01 except at 100 MeV. [`phase0/BPE_SHARED_EXCESS.md`; campaign `v114m`]
- **C16.** The BPE 100 MeV +7% protons and +8% photons come from Geant4's CHIPS n-p elastic angular distribution; the cross section agrees to 2–3%. This was shown with a 10 cm LH₂ test. [`phase0/results/htest/`; `PAPER_FRAMING.md`]
- **C17.** The exiting e± fluence excess (1.3–3.8×) is a 1/cosθ grazing-angle weight artefact (`kMinCos` = 1e-3); the e± current agrees at 1.00–1.04. [`phase0/results/elec_current/`; `PAPER_FRAMING.md`]
- **C18.** The W exiting-photon spectrum shape (1–2 MeV ≈0.85, 2–4 MeV ≈1.2, at every W energy ≥50 MeV) is Geant4's nRadCaptureHP cascade. It emits 4.43 vs FLUKA's 5.95 γ per capture at the same energy. The interface's own (≥20 MeV) γ production is 1.00 ± 0.003 of FLUKA's. [`phase0/W_PHOTON_SPECTRUM.md`; `phase0/results/wphotsrc/analysis.txt`]
- **C19.** Stock 11.4.2 FTFP_BERT_HP picks the capturing isotope by abundance alone (Bugzilla #2782). In W at 0.1 MeV:
  - ¹⁸³W share of captures 0.142 vs FLUKA 0.235;
  - 6.033 vs 6.279 MeV per capture.

  The pre-11.4 capture model (`G4ParticleHPCapture`) re-selects the isotope itself and is unaffected. [`phase0/CAPTURE_ISOTOPE_BUG.md`; `phase0/capsel/`; `phase0/analyze_wdecay.py`]
- **C20.** The PR #119 copy and the earlier `CaptureIsoSelectXS` agree within 2σ: 74 neutron-beam point × observable pairs and 149 photon/electron-beam pairs, with none beyond 2σ. ¹⁸³W share 0.240 vs 0.237. [`phase0/results/v114p/compare_v114u.txt`; roadmap §3e]
- **C21.** The interface's shipped example list with NRESP71 and `/process/had/particle_hp/use_photo_evaporation true` gives W energy deposited 0.999 / 1.007 at 0.1 / 10 MeV, with no physics code of ours. Without photon evaporation it gives 0.779 / 0.890 / 0.892 at 0.1 / 10 / 200 MeV. [`phase0/results/shipped_test/analysis.txt`]
- **C22.** 11.2 photon evaporation fixes W capture energy but gives 2.75 vs FLUKA's 5.90 γ per capture (wave 3). [campaign `wave3`; roadmap §3e]
- **C23.** Turning RadioactiveDecay off in W (`v114m`) lowers W energy deposited to 0.94–0.98. Part of this is ~1% of prompt isomer and sub-µs level energy that FLUKA emits promptly. [`phase0/W_DECAY_EDEP.md`; campaign `v114m`]

### BIB-weighted summary
- **C24.** BIB_v9 (`/ospool/uc-shared/public/futurecolliders/gregorypenn/BIB_v9`) is the reference spectrum, read with the Key4hep stack (release 2.9 misreads it). 7.2% of in-time neutrons are above 20 MeV and carry 76% of the neutron energy. [commit `352d7a5` (2026-10-21) message; `phase0/bib/extract_bib_spectrum.py`, `phase0/bib/bib_neutron_spectrum_v9_*_intime.csv`; `phase0/fold_bib.py`]
- **C25.** Energy-weighted, the unified configuration gives:
  - W: neutrons 1.049 ± 0.013, track length 1.005, energy deposited 0.986, photons 1.039 ± 0.049;
  - BPE: 1.001 / 0.997 / 0.992 / 1.004.

  The W neutron and photon values lean on the noisy W 1 MeV point; with `v114u` they were 1.035 / 1.016. [`phase0/results/paper/bib_folded.csv`; roadmap §2]
- **C26.** Geant4 default (FTFP_BERT_HP, prompt), energy-weighted:
  - W: neutrons 1.129, energy deposited 0.966;
  - BPE: energy deposited 0.887, photons 2.475.

  [`phase0/results/paper/bib_folded_native.csv`]

### Photon beams
- **C27.** EM agrees:
  - energy deposited: W 0.998–1.000, BPE 0.984–1.000;
  - exiting photons and e± current agree to ≤2.5%;
  - EM thresholds are immaterial.

  [`phase0/EM_SHOWER.md`; `phase0/results/photonuc_v114p/analysis/slab.csv`]
- **C28.** With Geant4 photonuclear (11.4.2), W photonuclear interactions are 0.98–1.05 of FLUKA (0.89 at 15 MeV), but vertex neutrons are 0.80–0.84. The cause is the 11.4.2 de-excitation: 12.8% of 12 MeV interactions emit no neutron (11.2: 0.9%). [`phase0/EM_SHOWER.md`; campaign `photonuc_v114u`]
- **C29.** In BPE under 11.4.2, photo-excited ¹²C goes to 3α in 95% of interactions at 50 MeV (measured). The likely cause, the Fermi break-up limit removed in V11-03-19, is inferred and not switch-tested. [`phase0/EM_SHOWER.md`]
- **C30.** In Geant4 11.2, GammaGeneralProcess drops photonNuclear above 100 MeV, and the W GDR cross section is ~2× FLUKA's (G4PARTICLEXS 4.0+). These are history: 11.4.2 fixes both. [campaign `photonuc`; `phase0/PHOTONUCLEAR_HANDOFF.md`]
- **C31.** FLUKA photonuclear through the interface works for γ (not e±), with `/process/em/UseGeneralProcess false` (`G4FLUKA_PHOTONUC=fluka`). Ratios to FLUKA, campaign `pnfluka_v114p`, at γ 15/50/200/1000 MeV:

  | | Interactions | Neutrons produced |
  |---|---|---|
  | W | 1.009 / 1.058 / 1.024 / 1.014 | 1.004 / 1.064 / 1.024 / 1.016 |
  | BPE | 1.002 / 0.997 / 1.005 / 1.001 | 0.989 / 0.974 / 0.992 / 0.995 |

  Not yet confirmed with the interface authors that γ is a supported projectile. [roadmap R1′; `phase0/results/pnfluka_v114p/analysis.txt`]
- **C32.** The W γ 50 MeV +6% in interactions is the EM shower, not the interface cross section. In the GDR band, σ_eff agrees (1.018 / 1.004 / 0.996 at 50 / 200 / 1000 MeV), while Geant4 has 1.042 / 1.027 / 1.024× the photon track length there. [roadmap R7; `phase0/results/pnfluka_v114p/analysis.txt`]
- **C33.** The 11.4.2 electronuclear cross section on W is 0 below 25 MeV; electronuclear is negligible for the neutron source. [`phase0/EM_SHOWER.md`]
- **C34.** Electron beams are not rerun with the photonuclear swap. In W, e⁻-beam neutrons are those of a 1 GeV photon beam (0.807 vs 0.802 with Geant4 photonuclear), and electronuclear is <1% of vertex neutrons. [roadmap §2; `phase0/EM_SHOWER.md` table, W e⁻ 2000 row]

### Paper 2 and scope
- **C35.** G4/FLUKA CPU time is 2–3.5× in W (measured on 11.2). e±/γ take 20–33% of Geant4 time in W, so Celeritas can give at most ~1.5× for neutron beams; for photon beams on W the cap is ×18–55. [campaign `cputime`; `phase0/analyze_cputime.py`; `PAPER_FRAMING.md`]
- **C36.** Celeritas 0.7.0 silently drops photonuclear for the photons it takes over. [`phase0/CELERITAS.md`]
- **C37.** Interface-only scope: differences between native Geant4 and FLUKA are not investigated; native appears only as a context arm. [user decision; roadmap §3]
- **C38.** Remaining open residuals are:
  - W energy deposited −1 to −2% at ≥50 MeV (R3);
  - W exiting neutrons +3–7% at 50–100 MeV (R4);
  - which code is right for CHIPS n-p elastic (R5).

  [roadmap §3b]
