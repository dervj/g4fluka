*  captally3.f -- captally2.f plus photon-production spectra in 0.05 MeV
*  linear bins (0-20 MeV), matching Geant4 GammaProdFine: FHIST capture
*  gammas, SHIST gammas from low-energy (<20 MeV) neutron interactions
*  with a neutron among the secondaries, HHIST gammas from hadron
*  inelastic interactions (USDRAW ICODE=101, any projectile; PEANUT).
*  Output adds 'fine <lo> <hi> <cap> <scat> <had>' rows and hadron
*  inelastic totals.
*  captally2.f -- build_cap/captally.f plus the capture target isotope
*  read directly (W decay/Edep check 1). Called from USDRAW for
*  ICODE=300. A capture is a low-energy neutron interaction with no
*  neutron among the secondaries. Besides captally.f's totals and S_n
*  windows (1=187W 5.30-5.65, 2=185W 5.65-6.00, 3=183W 6.00-6.50,
*  4=181W 6.50-7.00, 5=184W 7.20-7.80, 6=other MeV) it tallies by
*  isotope taken from COMMON RESNUC: target A = IBTAR if set, else
*  residual IBRES - 1 (classes 1=186 2=184 3=182 4=183 5=180 6=other,
*  i.e. compound 187,185,183,184,181), the isotope-vs-window crosstab,
*  and the neutron kinetic energy at capture per isotope class (10
*  log bins/decade, 1e-11 - 1e-3 GeV). Also the interactions WITH a
*  neutron among the secondaries (scattering): their count, and the
*  number and energy of gammas they emit ((n,n'gamma) at these energies)
*  plus the kinetic energy of their other non-neutron secondaries.
*  The first 30 captures dump
*  RESNUC/FHEAVY to captally_dbg.txt to show which fields are filled.
*  Output: $CAPTALLY_PREFIX.dat (rewritten every 1000 events).
      SUBROUTINE CTFILL ( MREG )
      INCLUDE 'dblprc.inc'
      INCLUDE 'dimpar.inc'
      INCLUDE 'iounit.inc'
      INCLUDE 'genstk.inc'
      INCLUDE 'paprop.inc'
      INCLUDE 'trackr.inc'
      INCLUDE 'resnuc.inc'
      INCLUDE 'fheavy.inc'
      INCLUDE 'cpcm3.inc'
      INTEGER MREG, I, NN, NG, IB, JB, IW, IA, IC, KE
      DOUBLE PRECISION EG, EO, EGM, EKN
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
      IF ( NN .GT. 0 ) THEN
         DO 11 I = 1, NP
            IF ( KPART (I) .EQ. 7 ) CALL CTBIN ( SHIST, TKI (I) )
   11    CONTINUE
         SCN = SCN + 1.D+00
         IF ( NG .GT. 0 ) SCNG = SCNG + 1.D+00
         SCG  = SCG  + NG
         SCEG = SCEG + EG * 1.D+03
         SCEO = SCEO + EO * 1.D+03
*        neutron energy lost in interactions that emit gammas (the
*        level energy for (n,n'gamma)): incoming minus outgoing neutrons
         IF ( NG .GT. 0 ) THEN
            SCDE = SCDE + ( ETRACK - AM (8) ) * 1.D+03
            DO 12 I = 1, NP
               IF ( KPART (I) .EQ. 8 ) SCDE = SCDE - TKI (I) * 1.D+03
   12       CONTINUE
         END IF
         RETURN
      END IF
      EKN = ETRACK - AM (8)
      IF ( NDBGC .LT. 30 ) THEN
         IF ( NDBGC .EQ. 0 ) OPEN ( UNIT = 79, FILE =
     &        'captally_dbg.txt', STATUS = 'UNKNOWN' )
         NDBGC = NDBGC + 1
         WRITE (79,'(A,I4,A,ES12.4,A,I3,A,F9.4)') 'reg', MREG,
     &      ' Ekin_n[GeV]', EKN, ' NP', NP, ' Egam[MeV]', EG*1.D+03
         WRITE (79,'(A,6I6,4F9.2)') ' IBTAR ICHTAR IBRES ICRES '//
     &      'IBLEFT ICLEFT ANOW ZNOW ANCOLL ZNCOLL',
     &      IBTAR, ICHTAR, IBRES, ICRES, IBLEFT, ICLEFT,
     &      ANOW, ZNOW, ANCOLL, ZNCOLL
         WRITE (79,'(A,I4,A,ES12.4,A,ES12.4)') ' NPHEAV', NPHEAV,
     &      ' EKRES[GeV]', EKRES, ' AMNRES', AMNRES
         WRITE (79,'(6(I4,ES12.4))') ( KPART (I), TKI (I), I = 1, NP )
      END IF
      DO 15 I = 1, NP
         IF ( KPART (I) .EQ. 7 .AND. TKI (I) .GT. 0.D+00 ) THEN
            JB = INT ( LOG ( TKI (I) * 1.D+03 / 1.D-03 ) /
     &           LOG ( 2.D+04 ) * NBG ) + 1
            IF ( JB .GE. 1 .AND. JB .LE. NBG ) GHIST (JB) =
     &         GHIST (JB) + 1.D+00
         END IF
   15 CONTINUE
      DO 16 I = 1, NP
         IF ( KPART (I) .EQ. 7 ) CALL CTBIN ( FHIST, TKI (I) )
   16 CONTINUE
      CAPN  = CAPN  + 1.D+00
      CAPG  = CAPG  + NG
      CAPEG = CAPEG + EG * 1.D+03
      CAPEO = CAPEO + EO * 1.D+03
      IB = INT ( EG * 1.D+03 / 0.1D+00 ) + 1
      IF ( IB .GE. 1 .AND. IB .LE. NBC ) CHIST (IB) = CHIST (IB) + 1.D+00
      EGM = EG * 1.D+03
      IF ( EGM .GE. 5.30D+00 .AND. EGM .LT. 5.65D+00 ) THEN
         IW = 1
      ELSE IF ( EGM .GE. 5.65D+00 .AND. EGM .LT. 6.00D+00 ) THEN
         IW = 2
      ELSE IF ( EGM .GE. 6.00D+00 .AND. EGM .LT. 6.50D+00 ) THEN
         IW = 3
      ELSE IF ( EGM .GE. 6.50D+00 .AND. EGM .LT. 7.00D+00 ) THEN
         IW = 4
      ELSE IF ( EGM .GE. 7.20D+00 .AND. EGM .LT. 7.80D+00 ) THEN
         IW = 5
      ELSE
         IW = 6
      END IF
      WCAP (IW) = WCAP (IW) + 1.D+00
      WGAM (IW) = WGAM (IW) + NG
      WEG  (IW) = WEG  (IW) + EGM
*     Isotope class from RESNUC
      IF ( IBTAR .GT. 0 ) THEN
         IA = IBTAR
      ELSE
         IA = IBRES - 1
      END IF
      IF ( IA .EQ. 186 ) THEN
         IC = 1
      ELSE IF ( IA .EQ. 184 ) THEN
         IC = 2
      ELSE IF ( IA .EQ. 182 ) THEN
         IC = 3
      ELSE IF ( IA .EQ. 183 ) THEN
         IC = 4
      ELSE IF ( IA .EQ. 180 ) THEN
         IC = 5
      ELSE
         IC = 6
      END IF
      ICAP (IC) = ICAP (IC) + 1.D+00
      IEG  (IC) = IEG  (IC) + EGM
      XTAB (IC,IW) = XTAB (IC,IW) + 1.D+00
      IF ( EKN .GT. 0.D+00 ) THEN
         KE = INT ( 10.D+00 * ( LOG10 ( EKN ) + 11.D+00 ) ) + 1
         KE = MAX ( 1, MIN ( NBE, KE ) )
         EHIST (KE,IC) = EHIST (KE,IC) + 1.D+00
      END IF
      RETURN
      END

      SUBROUTINE CTEVT
      INCLUDE 'cpcm3.inc'
      NEVC = NEVC + 1
      IF ( MOD (NEVC,1000) .EQ. 0 ) CALL CTDUMP
      RETURN
      END

      SUBROUTINE CTDUMP
      INCLUDE 'cpcm3.inc'
      CHARACTER*256 PREF, FNAME
      INTEGER I, J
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
      WRITE (77,'(A,ES16.8)') 'scatter_interactions', SCN
      WRITE (77,'(A,ES16.8)') 'scatter_with_gamma', SCNG
      WRITE (77,'(A,ES16.8)') 'scatter_gammas', SCG
      WRITE (77,'(A,ES16.8)') 'scatter_gamma_energy_MeV', SCEG
      WRITE (77,'(A,ES16.8)') 'scatter_other_energy_MeV', SCEO
      WRITE (77,'(A,ES16.8)') 'scatter_gamma_neutron_eloss_MeV', SCDE
      DO 10 I = 1, NBC
         IF ( CHIST (I) .GT. 0.D+00 ) WRITE (77,'(A,2F8.2,ES16.8)')
     &      'hist', 0.1 * (I - 1), 0.1 * I, CHIST (I)
   10 CONTINUE
      DO 20 I = 1, NBG
         IF ( GHIST (I) .GT. 0.D+00 ) WRITE (77,'(A,2ES14.6,ES16.8)')
     &      'gspec', 1.D-03 * 2.D+04 ** (DBLE (I - 1) / NBG),
     &      1.D-03 * 2.D+04 ** (DBLE (I) / NBG), GHIST (I)
   20 CONTINUE
      DO 30 I = 1, 6
         IF ( WCAP (I) .GT. 0.D+00 ) WRITE (77,'(A,I3,3ES16.8)')
     &      'window', I, WCAP (I), WGAM (I), WEG (I)
   30 CONTINUE
      DO 40 I = 1, 6
         WRITE (77,'(A,I3,2ES16.8)') 'iso', I, ICAP (I), IEG (I)
         WRITE (77,'(A,I3,6ES12.4)') 'xtab', I, ( XTAB (I,J), J=1,6 )
   40 CONTINUE
      WRITE (77,'(A,ES16.8)') 'had_inelastic', HADN
      WRITE (77,'(A,ES16.8)') 'had_gammas', HADG
      WRITE (77,'(A,ES16.8)') 'had_gamma_energy_MeV', HADEG
      DO 45 I = 1, NBF
         WRITE (77,'(A,2F8.3,3ES16.8)') 'fine', 0.05 * (I - 1),
     &      0.05 * I, FHIST (I), SHIST (I), HHIST (I)
   45 CONTINUE
      DO 50 J = 1, NBE
         WRITE (77,'(A,ES12.4,6ES12.4)') 'ecap',
     &      10.D+00 ** ( DBLE (J - 1) / 10.D+00 - 11.D+00 ),
     &      ( EHIST (J,I), I = 1, 6 )
   50 CONTINUE
      CLOSE ( 77 )
      RETURN
      END

      SUBROUTINE CTBIN ( H, E )
      INCLUDE 'dblprc.inc'
      INCLUDE 'cpcm3.inc'
      DOUBLE PRECISION H (NBF), E
      INTEGER J
      J = INT ( E * 1.D+03 / 0.05D+00 ) + 1
      IF ( E .GE. 0.D+00 .AND. J .LE. NBF ) H (J) = H (J) + 1.D+00
      RETURN
      END

      SUBROUTINE CTHAD ( MREG )
      INCLUDE 'dblprc.inc'
      INCLUDE 'dimpar.inc'
      INCLUDE 'iounit.inc'
      INCLUDE 'genstk.inc'
      INCLUDE 'trackr.inc'
      INCLUDE 'cpcm3.inc'
      INTEGER MREG, I
      HADN = HADN + 1.D+00
      DO 10 I = 1, NP
         IF ( KPART (I) .EQ. 7 ) THEN
            HADG  = HADG  + 1.D+00
            HADEG = HADEG + TKI (I) * 1.D+03
            CALL CTBIN ( HHIST, TKI (I) )
         END IF
   10 CONTINUE
      RETURN
      END
