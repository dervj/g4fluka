      PARAMETER ( NBC = 120 )
      PARAMETER ( NBG = 100 )
      PARAMETER ( NBE = 80 )
      COMMON / CAPCM2 / CHIST (NBC), CAPN, CAPG, CAPEG, CAPEO, ANINT,
     &                 GHIST (NBG), WCAP (6), WGAM (6), WEG (6),
     &                 ICAP (6), IEG (6), XTAB (6,6), EHIST (NBE,6),
     &                 SCN, SCNG, SCG, SCEG, SCEO, SCDE,
     &                 NDBGC, NEVC
      DOUBLE PRECISION CHIST, CAPN, CAPG, CAPEG, CAPEO, ANINT,
     &                 GHIST, WCAP, WGAM, WEG, ICAP, IEG, XTAB, EHIST,
     &                 SCN, SCNG, SCG, SCEG, SCEO, SCDE
      INTEGER NDBGC, NEVC
      SAVE / CAPCM2 /
