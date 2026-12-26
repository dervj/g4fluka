*$ CREATE MGDRAW.FOR
*COPY MGDRAW
*
*=== mgdraw_firsthit ===================================================*
*
*  Credit: structure follows Daniele Calzolari's mgdraw_in_noz_area.f
*  (mucoll-mdi-simulation-lattice-0.8, CERN GitLab); needs his
*  part_info.inc from the same package.
*
*  BIB yield-gap study, single-particle SR test (CELERITAS_BIB_LOG.md Q25).
*  BXDRAW writes every crossing from a vacuum region into a non-vacuum
*  region (FirstHit_hits.txt):
*    NCASE JTRACK LTRACK EKIN[GeV] X Y Z[cm] t[s rel. crossing] ZSAMP REGION
*  Used with EMFCUT 10 TeV in all non-vacuum regions, so e+-/gamma die on
*  entry: the twin of Geant4's G4FLUKA_BEAMLINE_FIRSTHIT=1.
*
*=======================================================================*
      SUBROUTINE MGDRAW ( ICODE, MREG )
      INCLUDE 'dblprc.inc'
      INCLUDE 'dimpar.inc'
      INCLUDE 'iounit.inc'
      INCLUDE 'part_info.inc'
      INCLUDE 'caslim.inc'
      INCLUDE 'comput.inc'
      INCLUDE 'sourcm.inc'
      INCLUDE 'fheavy.inc'
      INCLUDE 'flkstk.inc'
      INCLUDE 'genstk.inc'
      INCLUDE 'mgddcm.inc'
      INCLUDE 'paprop.inc'
      INCLUDE 'quemgd.inc'
      INCLUDE 'sumcou.inc'
      INCLUDE 'trackr.inc'
      INCLUDE 'flkmat.inc'
      LOGICAL LFCOPE
      SAVE LFCOPE
      DATA LFCOPE / .FALSE. /
      INTEGER, SAVE :: MEDVAC
      CHARACTER*8 RNAME
      IF ( .NOT. LFCOPE ) THEN
         LFCOPE = .TRUE.
         CALL GEON2R ( 'BP_VAC  ', NVAC, IERR1 )
         IF ( IERR1 .NE. 0 ) CALL FLABRT ( 'MGDRAW', 'no BP_VAC' )
         MEDVAC = MEDFLK ( NVAC, 1 )
         WRITE ( LUNOUT, * ) 'MGDRAW firsthit: vacuum medium index ',
     &                       MEDVAC
         OPEN ( UNIT = IODRAW, FILE = 'FirstHit_hits.txt',
     &          STATUS = 'REPLACE', FORM ='FORMATTED' )
      END IF
      RETURN
      ENTRY BXDRAW ( ICODE, MREG, NEWREG, XSCO, YSCO, ZSCO )
      IF ( JTRACK .LT. -6 ) RETURN
      IF ( MEDFLK ( MREG, 1 ) .EQ. MEDVAC .AND.
     &     MEDFLK ( NEWREG, 1 ) .NE. MEDVAC ) THEN
         CALL GEOR2N ( NEWREG, RNAME, IERR )
         WRITE(IODRAW,'(I8,1X,I4,1X,I4,1P,6(1X,E15.8),1X,A8)')
     &        NCASE, JTRACK, LTRACK, ETRACK - AM(JTRACK),
     &        XSCO, YSCO, ZSCO, ATRACK + AGESAMP - AGECROS, ZSAMP, RNAME
      END IF
      RETURN
      ENTRY EEDRAW ( ICODE )
      RETURN
      ENTRY ENDRAW ( ICODE, MREG, RULL, XSCO, YSCO, ZSCO )
      RETURN
      ENTRY SODRAW
      RETURN
      ENTRY USDRAW ( ICODE, MREG, XSCO, YSCO, ZSCO )
      RETURN
      END
