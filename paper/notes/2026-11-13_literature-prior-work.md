# Prior-work search: Geant4 + FLUKA.CERN interface vs standalone FLUKA

File: `paper/notes/2026-11-13_literature-prior-work.md` (saved first as `litsearch.md`; renamed 2026-11-13).
Search session: 2026-11-13 (literature only; nothing run in `phase0/`; register, `DECISIONS.md` and `_conflicts.md` untouched).
Status: **provisional** as first written (V1 and V2 open). **2026-11-13 addendum (§7): V1, V2 and the forward-citation check are closed; I3 is ready for the user's decision.**

---

## 0. Verdicts (one line each)

| Q | Verdict |
|---|---|
| Q1 direct overlap | **No published (paper or proceedings) thick-target / shielding comparison of Geant4 + interface vs standalone FLUKA found.** But the FLUKA.CERN team has *shown* (talk 2023-12-11, thesis figure 2024) at least one transport-level neutron-fluence plot of FLUKA v4 vs a Geant4-based run with the "FLUKA physics list" (which carries the interface). Geometry/energy unknown from text → **V1/V2 open; provisionally B, could be A.** |
| Q2 partial overlap | Yes, but none against standalone FLUKA: interaction level (7 TeV p+C, Geant4 native vs interface) and calorimeter level (ATLAS HEC 20–160 GeV, Geant4 with vs without interface, both vs data). All ≥ GeV, all from the developers. |
| Q3 interface in transport studies | Nothing found outside the developer group. FLUKA forum interface category has 3 threads (build/segfault/packaging), none on physics results. |
| Q4 context | MARS15-vs-FLUKA BIB benchmark (Collamati et al.), MAIA (FLUKA BIB with photo/electronuclear on; nozzle = W alloy + BPE), Geant4-vs-FLUKA photonuclear yields (Quintieri et al. 2017), SATIF-15 intercomparison, Moira thesis. Reference papers for FLUKA.CERN 4 and the interface verified. |
| Q5 photonuclear | Two published statements beyond CALOR2024 slide 17: **EPJ N 10, 20 (2024) §3.3 (peer-reviewed)** and **EPJ WC 320, 00027 (2025) §3**. Neither says how to register γ, energy range, or threading. Shipped example physics list (as presented 2023-12-11) keeps γ-nuclear in Geant4 via `G4EmExtraPhysics`. No release up to 11.4.2 adds γ to a shipped constructor. |
| Q6 wording | Do **not** use unqualified "first". Recommended: "to our knowledge, the first systematic published comparison … in thick-target transport" (full wording §5), and cite the developers' preliminary transport-level comparison explicitly. Tighten further after V1/V2. |

### Open visual checks (must be done before I3 is closed)

- **V1.** Donadón Servelle thesis (2024), §6.4.9 "G4-FLUKA Interface", p. 84–85, Fig. 6.17. Text extraction via WebFetch stopped at ~p. 47 both times (truncation, not size: file is 9.77 MB). Paper session: `curl` the PDF (Infoscience `EPFL_TH10826.pdf` or INSPIRE file `714d8ff7359ee9727c517dd6924eeb1c`), extract pp. 84–85 with `pypdf`, and look at the figure. Record: geometry, target material/thickness, projectile, energy, scored quantity, which Geant4 list, which FLUKA version.
- **V2.** G. Hugo, HSF DetSim talk 2023-12-11, slide 29 (and slide 16, which mentions a Pb target / 10 GeV p pencil beam and CHARM targets). Slide text only gives the three run labels; the plot content is an image. Very likely the same plot as V1 (thesis caption credits G. Hugo). Same record fields as V1.

Decision rule after V1/V2: if the plot is a thick target with neutrons < 1 GeV, or W/BPE, treat as **A** for the claim (scope unchanged, wording must cite it and say "first systematic/published"). Otherwise keep **B**.

---

## 1. Correction to the handoff (affects how CALOR2024 is cited)

The handoff says CALOR2024 talk slides 20–21 (ATLAS HEC) are Geant4 11.1 vs **standalone** FLUKA.CERN 4-3.3 and predate the interface. The CALOR2024 **proceedings** (EPJ WC 320, 00027, §4 and Fig. 4 caption) say the HEC comparison is Geant4 simulated *with and without* the FLUKA.CERN interface replacing hadron inelastic, using Geant4 11.1.ref05 and FLUKA 4-3.3. The G4CM 2023 slides (Pezzotti et al., 2023-09) and the ATLHECTB GitHub README describe the same set-up (custom FTFP_BERT with the FLUKA constructor; 11.1.ref05; single-threaded only). So:

- HEC result = **Geant4 native vs Geant4 + interface** (calorimeter, 20–160 GeV π⁻, vs data). It *is* an interface comparison, but **not** against standalone FLUKA. Class B.
- The "2020" label on the talk plots is likely the geant-val plot template or test-beam vintage; the paper session should not rely on it. Cite the proceedings, not the slides.

---

## 2. Classified hit table

Classes: A direct overlap; B partial overlap; C context; P photonuclear statement. "Read" = what I actually read. Snippet-only items are flagged and must not be cited for content until read.

| # | Source | What was compared | Agreement reported | Class | Read |
|---|---|---|---|---|---|
| H1 | Pezzotti, Hugo, Konstantinov, Ribon, *Validating Geant4 and its FLUKA.CERN interface against calorimeters beam tests*, EPJ Web Conf. **320**, 00027 (2025), CALOR2024, doi:10.1051/epjconf/202532000027 | (a) §3, Fig. 3: event-generator mode, 7 TeV p + natC, p and n secondaries, Geant4 FTFP_BERT vs FLUKA hadron inelastic via interface. (b) §4, Fig. 4: ATLAS HEC test beam, π/e (20–160 GeV) and longitudinal-profile RMS; Geant4 11.1.ref05 FTFP_BERT with vs without interface (FLUKA 4-3.3), both vs data. Physics list: FLUKA hadron inelastic only; elastic, n < 20 MeV, EM, transport stay Geant4 (§3). | §4: both overestimate π/e by up to a few %; authors call the mutual agreement on mean signal remarkable. Shower length: Geant4 under data, FLUKA via interface over data, mostly above 120 GeV. | B (and P) | Full text (4 pp.) |
| H2 | Hugo et al. (FLUKA.CERN Collab.), *Latest FLUKA developments*, EPJ Nuclear Sci. Technol. **10**, 20 (2024), doi:10.1051/epjn/2024023 | §3.3 describes the interface: wraps PEANUT up to 20 TeV, equilibrium stage, parametrised XS; integrated in Geant4 from 11.2-beta (June 2023) / 11.2 (Dec 2023) and in FLUKA v5. §3.2: FLUKA v5 framework (Geant4-based) lets FLUKA users run Geant4 physics lists on converted v4 inputs; "inter-comparison studies" being done internally from simplified targets to n_TOF, CHARM, LHC collimation. No results shown. | None shown. | C (reference) + P | Full text |
| H3 | G. Hugo, *The next FLUKA generation and its tangible convergences with Geant4*, HSF Detector Simulation WG meeting, 2023-12-11, https://indico.cern.ch/event/1338814/ | Slides 22–25: interaction-level Geant4 vs FLUKA (7 TeV p+C, 10⁶ events; XS plot). Slide 26: shipped physics list `G4_HP_CernFLUKAHadronInelastic_PhysicsList` = Livermore EM + `G4EmExtraPhysics` + HP elastic + FLUKA hadron inelastic + ions, stopping, decay, radioactive decay. Slides 27–28: process dumps (neutron inelastic: FLUKA 20 MeV–100 TeV, NeutronHP below). **Slide 29: three transport runs — FLUKA 4; FLUKA 5 framework with FTFP_BERT_HP LIV + pointwise n; FLUKA 5 framework with the FLUKA physics list.** Slide 16: Pb target, 10 GeV p pencil beam; CHARM targets. | Plot content not in text. | **B, possibly A (V2)** | Slide text in full; plots not inspected |
| H4 | A. Donadón Servelle, *Bridging Monte Carlo Worlds: A New Framework for Accelerator Physics Simulations Applied on Shielding and Machine Protection Studies*, PhD thesis, EPFL (2024), CERN-THESIS-2024-121, doi:10.5075/epfl-thesis-10826 | "Moira" (= FLUKA v5 precursor): Geant4 application reading FLUKA inputs; Geant4 physics lists vs FLUKA in SATIF-15 particle production, space shielding, n_TOF EAR1 neutron flux, CHARM BLMs, LHC IR3/IR4/IR6. §6.4.9 + Fig. 6.17: neutron fluences, FLUKA v4 vs a prepackaged Geant4 list vs "the FLUKA physics list" (caption credits G. Hugo). Thesis claims novelty for equivalent-setup G4-vs-FLUKA shielding/machine-protection comparisons GeV–multi-TeV in complex geometry (§2.9). | Fig. 6.17 not read. Ch. 7 results not read. | **B, possibly A (V1)**; C for ch. 7 | pp. i–~47 read (abstract, ToC, list of figures, ch. 1–3, part of 4); §6.4.9 not reached |
| H5 | A. Ribon, *Geant4 11.1.p02 and Hadronic Physics Status*, Geant4 Technical Forum, 2023-09-28 (indico 1307331) | Says comparisons with FLUKA through the new interface show close agreement with Geant4 (context: hadronic showers). | Qualitative. | C | **Snippet only** |
| H6 | L. Pezzotti et al., *Validation of Geant4 physics via calorimeter test-beams*, Geant4 Collab. Meeting 2023 (indico 1307331); and EP-SFT talks 2023-09-05, 2024-04-22 | Same ATLAS HEC/TileCal studies as H1; caveats listed: FLUKA licence, 11.1.ref05 only, single-threaded. | As H1. | B (superseded by H1) | Snippets only |
| H7 | Collamati, Curatolo, Lucchesi, Mereghetti, Mokhov, Palmer, Sala, *Advanced Assessment of Beam-Induced Background at a Muon Collider*, arXiv:2105.09116 | FLUKA+LineBuilder vs MARS15, 1.5 TeV μ collider MDI, particles exiting machine (μ decays within 25 m). Nozzle/IR materials include W and borated polyethylene (BCH2) (Fig. 2). | Particle counts agree within a factor of two or better (§4, Table 3); residual differences attributed to geometry. Neutrons: FLUKA 1.1e8 vs MARS15 7.6e7. | C | Full text (arXiv v-current); journal ref **not verified** |
| H8 | Bell et al., *MAIA: A new detector concept for a 10 TeV muon collider*, arXiv:2502.00181 (v2 2026-07-07) | BIB simulated with FLUKA with photonuclear and electronuclear enabled; nozzle = inner W heavy alloy + borated polyethylene cladding (MAP-derived); detector response in Geant4 via DD4hep. No Geant4-vs-FLUKA BIB comparison found in what I read. | — | C (motivation for W/BPE, and for Geant4 transporting BIB in the detector) | Abstract page + search excerpts of v1/v2; full text **not** read |
| H9 | Quintieri, Pia, Augelli, Saracco, Capogni, Guarnieri, *Quantification of the validity of simulations based on Geant4 and FLUKA for photo-nuclear interactions in the high energy range*, EPJ Web Conf. **153**, 06023 (2017), ICRS-13/RPSD-2016, doi:10.1051/epjconf/201715306023 | Geant4 vs FLUKA photo-neutron yields/spectra vs n@BTF data (W target, e⁻ beams); XS vs IAEA for W, Pb, Zn. | Not read. | C (context for γ/W) | **Abstract only** |
| H10 | SATIF-15 particle-production inter-comparison, OECD-NEA session 4 PDF (2024) | 10 GeV p on Al/Cu/Au(?) targets; Geant4 Shielding, PHITS, FLUKA 2021.2, FLUKA 4-2.2; fluence > 20 MeV. | Snippet shows code-to-code max/min ratios up to ~1.8 for neutrons > 20 MeV. | C | **Snippet only** (site robots block fetch) |
| H11 | Araújo, Kudryavtsev, Spooner, Sumner, *Muon-induced neutron production and detection with GEANT4 and FLUKA*, NIM A (2005), hep-ex/0411026 | Thick-target muon-induced neutrons, G4 6.2 vs FLUKA-2003. | Geant4 lower above ~100 GeV μ, up to ×2 in some materials. | C (old; illustrates long-standing G4/FLUKA neutron differences) | Snippets only; NIM volume/page not verified |
| H12 | Ahdida et al., *New Capabilities of the FLUKA Multi-Purpose Code*, Front. Phys. **9**, 788253 (2022), doi:10.3389/fphy.2021.788253 | FLUKA.CERN 4 reference; announces Geant4-based next generation and plan to let users run the same input with both codes. | — | C (reference) | Abstract + bibliographic pages |
| P1 | Geant4 release notes: 11.2-beta (2023-06-30), 11.2.0 HTML, 11.2.2 (2024-06-21), 11.3.2 (2025-04-25), 11.4.0 (2025-12-05) | 11.2-beta: new FlukaCern example, hadron-nucleus XS and final states. 11.3.2: FlukaCern made compatible with FLUKA 4-5.0. 11.4.0: no FlukaCern entry at all. None mentions γ / photonuclear for the interface. | — | P (negative) | 11.4.0 full; others via excerpts |
| P2 | `FlukaCern/FlukaInterface/README.md` (LXR "master" mirror, eic-code-browser) | Describes "FLUKA CERN hadron inelastic physics" only; physics list = FTFP_BERT_HP with FLUKA hadron inelastic. No γ. | — | P (negative) | Full; mirror version **not pinned** — cross-check against local 11.4.2 copy |

### Not overlap, checked and dropped
FLUKA forum "Geant4 forum G4GNXS W" thread (Geant4 γ-nuclear XS for ¹⁸⁶W; useful for the paper's γ discussion but not prior work on the interface — consider as C for §γ). Mokhov et al. arXiv:1808.02154 MARS vs FLUKA (125 GeV μC; snippet only). IRIDE white book (FLUKA vs Geant4 W photoneutrons at 1 GeV; snippet only).

---

## 3. Search log (all 2026-11-13)

Queries contain generic physics terms only.

| # | Tool | Query / URL | Result |
|---|---|---|---|
| 1 | search | Geant4 FLUKA.CERN interface hadron inelastic | Found H1 proceedings, H2, H5, README, forum category |
| 2 | fetch | H1 proceedings PDF (Indico papers) | Read in full |
| 3 | search | exact title of H1 | EPJ WC 320 00027; G4CM23 slides (H6); EP-SFT talks |
| 4 | fetch | epj-conferences.org H1 abstract | Bibliography verified |
| 5 | fetch | DOAJ H2 | Bibliography verified |
| 6 | fetch | INSPIRE file H2 | Read in full |
| 7 | search | "Bridging Monte Carlo Worlds" thesis | H4 records (Infoscience, Indico defence, INSPIRE) |
| 8–9 | fetch ×2 | INSPIRE thesis PDF (60k, 112k token limits) | Both truncated ~p. 47; §6.4.9 not reached → V1 |
| 10 | search | Geant4 11.2 release notes FlukaCern | 11.2-beta notes, 11.2 highlights, Ribon 11.2 highlights |
| 11 | search (extended) | FlukaCern photonuclear gamma FLUKA interface constructor | Only H1 photonuclear sentence; Fermilab tutorials (C, usage instructions); H3 found |
| 12 | fetch | H3 slides | Slide text read in full → V2 |
| 13 | search | muon collider BIB FLUKA Geant4 MARS | H7, H11, Mokhov 2018 |
| 14 | fetch | arXiv 2105.09116 | Read in full |
| 15 | search | MAIA arXiv 2502.00181 BIB FLUKA nozzle | H8 |
| 16 | search (extended) | interface + shielding + FTFP_BERT comparison | Nothing new (Nothing outside developer group) |
| 17 | search (extended) | class names `G4_HP_CernFLUKAHadronInelastic` / `CernFLUKAHadronInelastic` / `FLUKAHadronInelasticPhysicsConstructor` | Only H3 and Fermilab tutorial slides. No papers. |
| 18 | fetch | FLUKA forum interface "About" post | Category description: hadron inelastic only |
| 19 | fetch | FLUKA forum interface category listing | 3 threads: build error (2024-06), segfault (2024-07), 4-5.2 RPM packaging (2026-08). **Nothing on γ or comparisons.** |
| 20 | search | Geant4 11.4 release notes FlukaCern | 11.4.0 notes, 11.4.2 patch excerpts |
| 21 | fetch | 11.4.0 release notes HTML | Read in full: **no FlukaCern entry** |
| 22 | search | Geant4 11.3 release notes "FlukaCern" | 11.3.2: FLUKA 4-5.0 compatibility only |
| 23 | fetch | FlukaInterface README (LXR master) | Hadron inelastic only |
| 24 | search | Geant4 FLUKA photoneutron W comparison | H9, IRIDE, Geant4 forum W thread |
| 25 | fetch | H9 abstract page | Bibliography verified; full text not read |
| 26 | search | Ahdida Front. Phys. 788253 | H12 verified |
| 27 | search (extended) | FLUKA v5 Geant4 inter-comparison CHEP/SNA+MC/SATIF | H10 (SATIF-15 snippet) |
| 28 | fetch | OECD-NEA SATIF-15 PDF | **Blocked (robots)** |
| 29 | search (extended) | arXiv 2025–2026 interface thick-target comparison | Nothing new |
| 30 | search | H3 title on Indico | Venue confirmed: HSF Detector Simulation WG, virtual, 2023-12-11 |

### Not searched this session (gaps the paper session should know about)
geant-val.cern.ch (interface results there, if any, are not indexed by search); forum.geant4.org (only one tangential thread surfaced); Indico agendas of Geant4 Collaboration Meetings 2024, 2025, 2026 and FLUKA.CERN users' meetings; CHEP 2023/2024 and ACAT proceedings tables of contents; ICRS-14/SATIF-16/ND2025; IMCC interim report and ESPPU BIB sections; INSPIRE / Google Scholar forward citations of H1 and H2 (no API access from here). In my judgement the forward-citation check of H2 (EPJ N 10, 20) is the highest-value remaining search: any paper using the interface for transport would almost certainly cite it.

---

## 4. Verified bibliography

Verified = DOI/arXiv ID, volume, article number read from the publisher/arXiv/repository page this session.

```bibtex
@article{Pezzotti2025CALOR,
  author  = {Pezzotti, Lorenzo and Hugo, Gabrielle and Konstantinov, Dmitri and Ribon, Alberto},
  title   = {Validating {Geant4} and its {FLUKA.CERN} interface against calorimeters beam tests},
  journal = {EPJ Web of Conferences},
  volume  = {320},
  pages   = {00027},
  year    = {2025},
  doi     = {10.1051/epjconf/202532000027},
  note    = {20th Int. Conf. on Calorimetry in Particle Physics (CALOR 2024), on behalf of the Geant4 Collaboration}
}

@article{Hugo2024LatestFLUKA,
  author  = {Hugo, Gabrielle and others},
  title   = {Latest {FLUKA} developments},
  journal = {EPJ Nuclear Sciences \& Technologies},
  volume  = {10},
  pages   = {20},
  year    = {2024},
  doi     = {10.1051/epjn/2024023}
}

@article{Ahdida2022FLUKA,
  author  = {Ahdida, C. and others},
  title   = {New Capabilities of the {FLUKA} Multi-Purpose Code},
  journal = {Frontiers in Physics},
  volume  = {9},
  pages   = {788253},
  year    = {2022},
  doi     = {10.3389/fphy.2021.788253}
}

@phdthesis{DonadonServelle2024,
  author  = {Donad{\'o}n Servelle, Andr{\'e}},
  title   = {Bridging {Monte Carlo} worlds: a new framework for accelerator simulations applied on shielding and machine protection studies},
  school  = {EPFL},
  year    = {2024},
  doi     = {10.5075/epfl-thesis-10826},
  note    = {CERN-THESIS-2024-121}
}

@article{Quintieri2017,
  author  = {Quintieri, Lina and Pia, Maria Grazia and Augelli, Mauro and Saracco, Paolo and Capogni, Marco and Guarnieri, Guido},
  title   = {Quantification of the validity of simulations based on {Geant4} and {FLUKA} for photo-nuclear interactions in the high energy range},
  journal = {EPJ Web of Conferences},
  volume  = {153},
  pages   = {06023},
  year    = {2017},
  doi     = {10.1051/epjconf/201715306023}
}

@misc{Collamati2021BIB,
  author        = {Collamati, F. and Curatolo, C. and Lucchesi, D. and Mereghetti, A. and Mokhov, N. and Palmer, M. and Sala, P.},
  title         = {Advanced Assessment of Beam-Induced Background at a Muon Collider},
  eprint        = {2105.09116},
  archivePrefix = {arXiv},
  year          = {2021},
  note          = {Journal version not verified this session}
}

@misc{MAIA2025,
  author        = {Bell, Charles and others},
  title         = {{MAIA}: A new detector concept for a 10 {TeV} muon collider},
  eprint        = {2502.00181},
  archivePrefix = {arXiv},
  primaryClass  = {physics.ins-det},
  year          = {2025},
  note          = {v2, 2026-07-07}
}

@misc{Hugo2023HSF,
  author       = {Hugo, Gabrielle},
  title        = {The next {FLUKA} generation and its tangible convergences with {Geant4}},
  howpublished = {HSF Detector Simulation Working Group meeting, 11 December 2023},
  url          = {https://indico.cern.ch/event/1338814/}
}
```

Unverified (do not use as-is): Geant4 NIM A 506 (2003), IEEE TNS 53 (2006), NIM A 835 (2016) — details taken from H1's reference list only; Araújo et al. NIM A 2005 volume/page; Collamati et al. journal version; SATIF-15 proceedings reference.

---

## 5. Proposals for the paper session (not applied)

### 5.1 New register row I3 — novelty claim

- **Claim (recommended wording for §1):**
  "To our knowledge, this is the first systematic, published comparison of Geant4 with the FLUKA.CERN hadronic interface against standalone FLUKA in thick-target transport. Earlier interface studies addressed single interactions and calorimeter response at GeV–TeV energies [H1], and a preliminary transport-level neutron-fluence comparison was shown by the FLUKA.CERN developers [H3, H4]; here we cover neutron (0.1–1000 MeV) and photon (15–1000 MeV) beams on thick tungsten and borated-polyethylene slabs, including photonuclear interactions handled by the interface."
- **Fallback if V1/V2 show a thick-target, sub-GeV neutron comparison:** drop "first systematic", keep "to our knowledge, the first published comparison … for neutron and photon beams below 1 GeV in W and BPE", and describe [H3, H4] as the developers' preliminary demonstration.
- **Do not claim:** "first comparison of Geant4 and FLUKA" (decades of prior work, e.g. H9–H11); "first use of the interface in transport" (H3/H4 are Geant4-based transport with the interface hadronics).
- **Photonuclear clause:** keep "including photonuclear interactions handled by the interface" only if the paper's γ runs actually route γ-nuclear through the interface (D3). No public transport result with γ through the interface was found.
- **Evidence:** this note (§2, §3).
- **Status:** provisional; blocked on V1, V2; recommended extra check: forward citations of H2.

### 5.2 Context-citation rows for §1

| Row | Cite | Use in §1 |
|---|---|---|
| C-a | H2 (EPJ N 10, 20) | Interface reference: what it wraps, from which Geant4 release |
| C-b | H12 (Front. Phys. 9, 788253) | FLUKA.CERN 4 reference |
| C-c | H1 (EPJ WC 320, 00027) | Prior interface validation: interaction + calorimeter, Geant4 with/without interface, ≥ 20 GeV |
| C-d | H3, H4 | Developers' preliminary transport-level comparison; FLUKA v5 / Moira as the other route to code-to-code comparison |
| C-e | H7, H8 | μ-collider BIB is FLUKA-simulated; FLUKA vs MARS15 agree within ×2; nozzle = W + BPE; detector response in Geant4 → motivation for knowing G4-vs-FLUKA differences in exactly these materials |
| C-f | H9 | Geant4 vs FLUKA photonuclear neutron yields on W (context for γ beams) — read full text before citing content |
| C-g | Motivation sentence from CALOR2024 talk slide 22 (already in handoff) | Keep, but cite H1 for anything substantive |

### 5.3 Updates to M9 / L7 / O1 / D3

- **L7:** cite **H2 §3.3** as the primary source for "interface supports photonuclear" (peer-reviewed; wording matches CALOR2024 slide 17). Cite H1 §3 as secondary. Slide 17 can drop to tertiary.
- **M9 / O1:** public sources confirm γ support exists but give **no** registration recipe, energy range, `UseGeneralProcess` interplay, or thread-safety statement. The shipped example physics list, as presented by the developer on 2023-12-11 (H3 slide 26), registers `G4EmExtraPhysics` (comment says synchrotron radiation and γ-nuclear) and builds the FLUKA constructor for hadrons — i.e. γ-nuclear stays Geant4 in the shipped list. Consistent with what the project found locally. Threading: 2023 caveats (H6, ATLHECTB README) say single-threaded only with 11.1.ref05; no newer public statement found. O1 stays open; the author query of 2026-11-09 remains the only route to a definitive answer.
- **D3:** no public source contradicts the D3 choice; record that the photon-beam configuration (γ-nuclear via interface) is a project choice beyond the shipped example, supported in principle by H2 §3.3.
- **Release check:** 11.4.0 notes have no FlukaCern item; 11.3.2 only FLUKA 4-5.0 compatibility. With the local History top entry FlukaCern-V11-03-04 (2025-11-10), predating 11.4.0 (2025-12-05), no 11.4.x patch changed the example. **No Geant4 release up to 11.4.2 adds γ to a shipped constructor.**

### 5.4 New `DECISIONS.md` item (for the user)

**D-new: novelty wording for §1.**
Options: (a) "first comparison" — not supported; (b) "to our knowledge, the first systematic published comparison … in thick-target transport" + cite H3/H4 — **recommended now**; (c) narrower "first published … below 1 GeV for W/BPE" — use if V1/V2 show thick-target sub-GeV neutron results.
Recommendation: adopt (b) provisionally; close after V1, V2 and the H2 forward-citation check; consider a courtesy mention of H3/H4 to the interface developers alongside the open O1 query, since they may have unpublished transport results.

---

## 6. Manifest row (to add to `paper/notes/_manifest.md`)

`| 2026-11-13 | 2026-11-13_literature-prior-work.md | Prior-work search: interface vs standalone FLUKA; novelty verdict (provisional, V1/V2 open); photonuclear public statements (L7/M9/O1/D3); proposed I3 + D-new | provisional |`

(Adjust columns to the manifest's actual header.)
---

## 7. Addendum, 2026-11-13 (review session): V1 and V2 closed, HEC correction verified, forward citations

Added by the session that wrote the handoff, after reviewing this note. Sources were downloaded and the text extracted with `pymupdf`. The figures were rendered and inspected visually.

### V1: closed
- Donadón Servelle thesis (INSPIRE file `714d8ff7359ee9727c517dd6924eeb1c`, 207 pp.), §6.4.9, p. 84 text: "Figure 6.17 exhibits the fluence of neutrons due to the interaction of 20 GeV protons on lead, comparing FLUKA v4, FTFP_BERT_HP and the described FLUKA physics list in Moira. Further details can be found in [119]."
- The FLUKA physics list there is: "FLUKA hadron inelastic interactions; Geant4 neutron HP; FLUKA ions inelastic interactions; G4 elastic interactions; G4 EM Livermore package".
- Fig. 6.17 (p. 85, inspected):
  - title "Neutron fluence - 20 GeV proton in LEAD";
  - y axis "Fluence [dN/dlnE/cm2/pr]";
  - x axis 1 meV–10 GeV;
  - legend: "FLUKA - pw neutron tr.", "FTFP BERT HP LIV", "G4 Physics list including interface to FLUKA hadron inelastic".
- All three curves lie on top of each other by eye on a log scale over five decades. There is no ratio panel and no quantitative statement. Target geometry and thickness are not given.

### V2: closed
- Same plot as V1. HSF talk PDF: `https://indico.cern.ch/event/1338814/contributions/5635983/attachments/2769510/4825119/Next_FLUKA_generation_and_Geant4.pdf`.
- Slide 29 title: "Neutron fluence in LEAD - 20 GeV proton in spallation target".
- Annotations: "FLUKA 4 run"; "Run on FLUKA 5 framework with FTFP_BERT_HP LIV"; "Run on FLUKA 5 framework with the FLUKA physics list".

### Where the plot comes from (thesis ref. [119]): new hit H13
G. Hugo, "FLUKA.CERN Hadronic event generator interface", 2022-09-30, `https://indico.cern.ch/event/1156193/contributions/5051331/attachments/2519353/4332076/FLUKA_HADRONIC_GENERATOR_2.pdf` (35 slides, read in full as text; slides 27 and 35 inspected).
- **Slide 27:**
  - "Moira integration: 20 GeV proton gun on Pb target";
  - plot "Neutron fluence in LEAD, 20 GeV proton on Pb-WATER", with the same three arms;
  - annotated **"Preliminary results, ~600 events."**
- **Slide 5:**
  - the interaction-level event generator "provides consistent results versus raw FLUKA calls … Results are binwise identical with FLUKA Fortran version";
  - so the interface vs standalone FLUKA has been checked at the **single-interaction level**. Class B; worth citing, because it isolates our transport-level residuals from the interface itself.
- **Slides 16–18:** with the interface, elastic cross sections follow Geant4, and neutron inelastic follows Geant4 below 20 MeV. This agrees with D2.
- **Slide 35:** FLUKA vs FTFP_BERT_HP LIV proton fluence, 20 MeV p on Pb. Native Geant4 only, not the interface. Class C.

**Classification.** H3, H4 and H13 are one preliminary, qualitative demonstration: about 600 primaries, 20 GeV p on Pb, agreement judged by eye, no ratios, no geometry given. It is **B, not A**: it doesn't overlap the paper's beams, materials, observables or precision. But it *is* Geant4 + interface vs standalone FLUKA in transport. So any unqualified "first comparison", and "first transport-level comparison", are ruled out.

**Recommended wording.** Option (b), with "quantitative" in place of "published", because the thesis is itself published:
> "To our knowledge, this is the first systematic, quantitative comparison of Geant4 with the FLUKA.CERN interface against standalone FLUKA in thick-target transport. The interface developers verified it against FLUKA at the single-interaction level [H13] and showed a preliminary neutron-fluence spectrum for 20 GeV protons on lead [H4, H13]; calorimeter studies compared Geant4 with and without the interface against test-beam data [H1]."

Option (c) is not needed.

### HEC correction: verified
The proceedings PDF is open on Indico: `https://indico.cern.ch/event/1339557/papers/5898513/files/13680-CALOR2024_lopezzot_7.0_final.pdf` (4 pp., read in full).
- **§4:**
  - "we report the first comparison of Geant4 (development version 11.1.ref05, similar to 11.2.beta) and FLUKA.CERN (release 4-3.3) hadronic models over this experimental benchmark";
  - "compares the experimental reference with Geant4 simulations with and without the FLUKA.CERN interface that substitutes the hadronic inelastic models with the FLUKA.CERN one".
- **§3:**
  - "Photonuclear reactions are also supported.";
  - "The physics list encompasses hadron inelastic physics from FLUKA, while all other components such as elastic scattering, neutron treatment below 20 MeV, electromagnetic physics and particle transport rely on the Geant4 implementation."
- **Fig. 3 caption:** Geant4 FTFP_BERT vs "the FLUKA.CERN hadron inelastic process used via the Geant4 interface". This is not standalone FLUKA.
- The handoff's statement (HEC = standalone FLUKA, predating the interface) was wrong. This note's §1 is correct.

### Forward citations: done (INSPIRE public API, 2026-11-13; abstract level only)
- **EPJ N 10, 20 (INSPIRE recid 2873294): 18 citing records.** Titles screened:
  - P³-TID;
  - FCC liquid-lead beamstrahlung absorber;
  - heavy-ion SEE;
  - FCC-ee radiation environment;
  - SND@LHC muon flux;
  - PET muon detection;
  - FLUKA X-ray reflection;
  - the CALOR proceedings;
  - DarkLight;
  - PHITS SINBAD benchmark;
  - soft-edge quadrupoles;
  - FLUKA v4-4.0 proton dosimetry;
  - CEE beam monitor;
  - optical BLMs;
  - laser-plasma guiding;
  - LHC IR4 Timepix;
  - KamLAND-Zen;
  - Sb proton activation.

  Only the CALOR proceedings mention Geant4 or the interface in their abstracts. None is a Geant4 + interface vs FLUKA transport study.
- **CALOR proceedings (recid 2899741):** 0 citations.
- The thesis DOI returned no INSPIRE record via the API.
- Full texts of the citing papers were not read.

### Status after this addendum
- V1 and V2 are closed. I3 is ready for the user's decision with the wording above.
- Remaining unsearched venues (§3 list) are lower value given the forward-citation result. They are not required to close.

```bibtex
@misc{Hugo2022Interface,
  author       = {Hugo, Gabrielle},
  title        = {{FLUKA.CERN} Hadronic event generator interface},
  howpublished = {Talk, 30 September 2022, \url{https://indico.cern.ch/event/1156193/contributions/5051331/}},
  year         = {2022}
}
```
