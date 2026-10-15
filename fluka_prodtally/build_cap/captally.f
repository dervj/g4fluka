*  captally.f -- production-side neutron-capture energetics (Phase 1, W
*  energy-deposition check). Called from USDRAW for ICODE=300 (low-energy
*  neutron interaction secondaries, on GENSTK). A capture is an
*  interaction of a neutron whose secondaries contain no neutron. Tallies
*  captures, gamma count and gamma energy at creation, other secondary
*  energy, and a per-capture total-gamma-energy histogram (0.1 MeV bins).
*  Output: $CAPTALLY_PREFIX.dat (rewritten every 1000 events). The first
*  20 interactions are echoed to captally_dbg.txt to check the GENSTK
*  content for this FLUKA version.
      SUBROUTINE CTFILL ( MREG )
      INCLUDE 'dblprc.inc'
      INCLUDE 'dimpar.inc'
      INCLUDE 'iounit.inc'
      INCLUDE 'genstk.inc'
      INCLUDE 'paprop.inc'
      INCLUDE 'trackr.inc'
      PARAMETER ( NBC = 120 )
      COMMON / CAPCM / CHIST (NBC), CAPN, CAPG, CAPEG, CAPEO, ANINT,
     &                 NDBGC, NEVC
      DOUBLE PRECISION CHIST, CAPN, CAPG, CAPEG, CAPEO, ANINT
      INTEGER NDBGC, NEVC
      SAVE / CAPCM /
      INTEGER MREG, I, NN, NG, IB
      DOUBLE PRECISION EG, EO
      IF ( JTRACK .NE. 8 ) RETURN
      ANINT = ANINT + 1.D+00
      NN = 0
      NG = 0
      EG = 0.D+00
      EO = 0.D+00
      DO 10 I = 1, NP
         IF ( KPART (I) .EQ. 8 ) THEN
            NN = NN + 1
         ELSE IF ( KPART (I) .EQ. 7 ) THEN
            NG = NG + 1
            EG = EG + TKI (I)
         ELSE
            EO = EO + TKI (I)
         END IF
   10 CONTINUE
      IF ( NDBGC .LT. 20 ) THEN
         IF ( NDBGC .EQ. 0 ) OPEN ( UNIT = 79, FILE =
     &        'captally_dbg.txt', STATUS = 'UNKNOWN' )
         NDBGC = NDBGC + 1
         WRITE (79,'(A,I4,A,ES12.4,A,I3,A,I3)') 'reg', MREG,
     &      ' Ekin_n[GeV]', ETRACK - AM (8), ' NP', NP, ' nneut', NN
         WRITE (79,'(6(I4,ES12.4))') ( KPART (I), TKI (I), I = 1, NP )
      END IF
      IF ( NN .GT. 0 ) RETURN
      CAPN  = CAPN  + 1.D+00
      CAPG  = CAPG  + NG
      CAPEG = CAPEG + EG * 1.D+03
      CAPEO = CAPEO + EO * 1.D+03
      IB = INT ( EG * 1.D+03 / 0.1D+00 ) + 1
      IF ( IB .GE. 1 .AND. IB .LE. NBC ) CHIST (IB) = CHIST (IB) + 1.D+00
      RETURN
      END

      SUBROUTINE CTEVT
      PARAMETER ( NBC = 120 )
      COMMON / CAPCM / CHIST (NBC), CAPN, CAPG, CAPEG, CAPEO, ANINT,
     &                 NDBGC, NEVC
      DOUBLE PRECISION CHIST, CAPN, CAPG, CAPEG, CAPEO, ANINT
      INTEGER NDBGC, NEVC
      SAVE / CAPCM /
      NEVC = NEVC + 1
      IF ( MOD (NEVC,1000) .EQ. 0 ) CALL CTDUMP
      RETURN
      END

      SUBROUTINE CTDUMP
      PARAMETER ( NBC = 120 )
      COMMON / CAPCM / CHIST (NBC), CAPN, CAPG, CAPEG, CAPEO, ANINT,
     &                 NDBGC, NEVC
      DOUBLE PRECISION CHIST, CAPN, CAPG, CAPEG, CAPEO, ANINT
      INTEGER NDBGC, NEVC
      SAVE / CAPCM /
      CHARACTER*256 PREF, FNAME
      INTEGER I
      CALL GETENV ( 'CAPTALLY_PREFIX', PREF )
      IF ( PREF .EQ. ' ' ) PREF = 'captally'
      FNAME = PREF ( 1:LNBLNK (PREF) ) // '.dat'
      OPEN ( UNIT = 77, FILE = FNAME, STATUS = 'UNKNOWN' )
      WRITE (77,'(A,I12)') 'events', NEVC
      WRITE (77,'(A,ES16.8)') 'neutron_interactions', ANINT
      WRITE (77,'(A,ES16.8)') 'captures', CAPN
      WRITE (77,'(A,ES16.8)') 'capture_gammas', CAPG
      WRITE (77,'(A,ES16.8)') 'capture_gamma_energy_MeV', CAPEG
      WRITE (77,'(A,ES16.8)') 'capture_other_energy_MeV', CAPEO
      DO 10 I = 1, NBC
         IF ( CHIST (I) .GT. 0.D+00 ) WRITE (77,'(A,2F8.2,ES16.8)')
     &      'hist', 0.1 * (I - 1), 0.1 * I, CHIST (I)
   10 CONTINUE
      CLOSE ( 77 )
      RETURN
      END
