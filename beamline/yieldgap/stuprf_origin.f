*$ CREATE STUPRF.FOR
*COPY STUPRF
*
*=== stuprf_origin =====================================================*
*
*  BIB yield-gap study (g4fluka/phase0/CELERITAS_BIB_LOG.md Q26+):
*  tag every newly created hadron/muon/low-energy neutron/heavy fragment
*  with its creation point, so mgdraw_origin.f can write where each
*  DET_LAT entry was born (Geant4 twin: G4FLUKA_BEAMLINE_ORIGIN=1).
*  Default STUPRF copy of the parent's user variables, then, for a true
*  secondary (NPPRMR <= 0):
*     SPAREK(1:3) = creation x, y, z [cm]
*     SPAREK(4)   = kinetic energy at creation [GeV]
*     SPAREK(5)   = age of the interacting particle at creation [s]
*     ISPARK(1)   = creation region,  ISPARK(2) = parent particle type
*  Root (first hadron-producing interaction of an e+-, gamma or mu+-,
*  i.e. where the EM shower turns hadronic), inherited down the chain:
*     SPAREK(6:8) = root x, y, z [cm],  SPAREK(9) = root parent KE [GeV]
*     ISPARK(3)   = root parent type,   ISPARK(4) = root region
*  EM particles inherit the values of their last hadronic ancestor
*  (STUPRE default), the primary e+ has zeros.
*  Hard-root tally (hardroot.txt, unit 93): one line per secondary hadron
*  / nucleus created by an e+-, gamma or mu+- with KE > 1 GeV:
*     NCASE parent-type parent-KE x y z region secondary-type KE
*
*=======================================================================*
      SUBROUTINE STUPRF ( IJ, MREG, XX, YY, ZZ, NPSECN, NPPRMR )

      INCLUDE 'dblprc.inc'
      INCLUDE 'dimpar.inc'
      INCLUDE 'iounit.inc'
      INCLUDE 'evtflg.inc'
      INCLUDE 'flkstk.inc'
      INCLUDE 'trackr.inc'
      INCLUDE 'caslim.inc'
      INCLUDE 'paprop.inc'
      LOGICAL, SAVE :: LFIRST = .TRUE.
      LOGICAL LEMPAR
      INTEGER KSEC
      DOUBLE PRECISION EPAR
      CHARACTER*8 RNAM

      LOUSE   (NPFLKA)  = LLOUSE
      DO 100 ISPR = 1, MKBMX1
         SPAREK (ISPR,NPFLKA) = SPAUSR (ISPR)
  100 CONTINUE
      DO 200 ISPR = 1, MKBMX2
         ISPARK (ISPR,NPFLKA) = ISPUSR (ISPR)
  200 CONTINUE
      IF ( NPPRMR .LE. 0 ) THEN
         SPAREK (1,NPFLKA) = XX
         SPAREK (2,NPFLKA) = YY
         SPAREK (3,NPFLKA) = ZZ
         SPAREK (4,NPFLKA) = TKEFLK (NPFLKA)
         SPAREK (5,NPFLKA) = ATRACK
         ISPARK (1,NPFLKA) = MREG
         ISPARK (2,NPFLKA) = IJ
         KSEC = ILOFLK (NPFLKA)
         LEMPAR = IJ .EQ. 3 .OR. IJ .EQ. 4 .OR. IJ .EQ. 7
     &       .OR. IJ .EQ. 10 .OR. IJ .EQ. 11
*        hadron or nucleus secondary (not mu, not neutrino)
         IF ( LEMPAR .AND. KSEC .NE. 10 .AND. KSEC .NE. 11 .AND.
     &        KSEC .NE. 5 .AND. KSEC .NE. 6 .AND. KSEC .NE. 27 .AND.
     &        KSEC .NE. 28 .AND. KSEC .NE. 43 .AND. KSEC .NE. 44 ) THEN
            EPAR = ETRACK - AM (IJ)
            SPAREK (6,NPFLKA) = XX
            SPAREK (7,NPFLKA) = YY
            SPAREK (8,NPFLKA) = ZZ
            SPAREK (9,NPFLKA) = EPAR
            ISPARK (3,NPFLKA) = IJ
            ISPARK (4,NPFLKA) = MREG
            IF ( EPAR .GT. ONEONE ) THEN
               IF ( LFIRST ) THEN
                  LFIRST = .FALSE.
                  OPEN ( UNIT = 93, FILE = 'hardroot.txt',
     &                   STATUS = 'UNKNOWN', FORM = 'FORMATTED' )
               END IF
               CALL GEOR2N ( MREG, RNAM, IERR )
               WRITE (93,'(I8,1X,I4,1P,4(1X,E13.6),1X,A8,1X,I4,
     &                1X,E13.6)') NCASE, IJ, EPAR, XX, YY, ZZ, RNAM,
     &                KSEC, TKEFLK (NPFLKA)
            END IF
         END IF
      END IF
      IF ( NPSECN .GT. NPPRMR ) THEN
         IF ( NTRCKS .EQ. 2000000000 ) NTRCKS = -2000000000
         NTRCKS = NTRCKS + 1
         ISPARK (MKBMX2,NPFLKA) = NTRCKS
      END IF
      RETURN
      END
