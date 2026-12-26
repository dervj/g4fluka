*$ CREATE SOURCE.FOR
*COPY SOURCE
*
*=== source_list =======================================================*
*
*  BIB yield-gap study (g4fluka/phase0/CELERITAS_BIB_LOG.md Q25+):
*  FLUKA twin of Geant4's G4FLUKA_BEAMLINE_PRIMARIES. Replays a fixed list
*  of muon-decay charged daughters, one per primary history, so FLUKA and
*  Geant4 + interface transport identical e+ (paired decays).
*
*  File  : primaries.csv in the run directory (beamline/source_test output,
*          header line, then one line per decay):
*          event,idx,s_cm,x_cm,y_cm,z_cm,ux,uy,uz,p_GeV,age_s,t_ns,pdg,
*          ekin_GeV,dx,dy,dz
*  SOURCE WHAT(1) = number of data lines to skip (offset).
*  Sets AGESAMP = muon age at the decay point and ZSAMP = decay z, as
*  Daniele Calzolari's source_linopt_muondec_v0.f, so the MGDRAW time
*  ATRACK + AGESAMP - AGECROS is relative to the bunch crossing. Stack
*  initialisation copied from that routine. Neutrinos are not loaded
*  (FLUKA does not transport them).
*  Credit: Daniele Calzolari (mucoll-mdi-simulation-lattice-0.8, CERN
*  GitLab); needs his part_info.inc and usrglo.f from that package.
*
*=======================================================================*
      SUBROUTINE SOURCE ( NOMORE )

      INCLUDE 'dblprc.inc'
      INCLUDE 'dimpar.inc'
      INCLUDE 'iounit.inc'
      INCLUDE 'part_info.inc'
      INCLUDE 'beamcm.inc'
      INCLUDE 'fheavy.inc'
      INCLUDE 'flkstk.inc'
      INCLUDE 'ioiocm.inc'
      INCLUDE 'ltclcm.inc'
      INCLUDE 'paprop.inc'
      INCLUDE 'sourcm.inc'
      INCLUDE 'sumcou.inc'

      LOGICAL, SAVE :: LFIRST
      DATA LFIRST / .TRUE. /
      INTEGER, SAVE :: LUNPRI, NREAD
      CHARACTER*1000 LINE
      DOUBLE PRECISION V(17), UDIR, VDIR, WDIR, DNORM
      INTEGER IPDG, KPART

      NOMORE = 0
      IF ( LFIRST ) THEN
         LFIRST = .FALSE.
         LUSSRC = .TRUE.
         TKESUM = ZERZER
         LUNPRI = 91
         CALL OAUXFI( 'primaries.csv', LUNPRI, 'OLD', IERR )
         IF ( IERR .GT. 0 )
     &      CALL FLABRT( 'SOURCE', 'cannot open primaries.csv' )
         READ( LUNPRI, '(A)' ) LINE
         NSKIP = NINT( WHASOU(1) )
         DO 10 I = 1, NSKIP
            READ( LUNPRI, '(A)', END=900 ) LINE
 10      CONTINUE
         NREAD = 0
         WRITE( LUNOUT, * ) 'SOURCE (list): primaries.csv, skipped ',
     &                      NSKIP, ' lines'
      END IF

      READ( LUNPRI, '(A)', END=900 ) LINE
      READ( LINE, * ) ( V(I), I = 1, 17 )
      NREAD = NREAD + 1
      IPDG = NINT( V(13) )
      IF ( IPDG .EQ. -11 ) THEN
         KPART = 4
      ELSE IF ( IPDG .EQ. 11 ) THEN
         KPART = 3
      ELSE
         CALL FLABRT( 'SOURCE', 'list primary is not e+ or e-' )
      END IF
      UDIR = V(15)
      VDIR = V(16)
      WDIR = V(17)
      DNORM = SQRT( UDIR**2 + VDIR**2 + WDIR**2 )
      UDIR = UDIR / DNORM
      VDIR = VDIR / DNORM
      WDIR = WDIR / DNORM
      AGESAMP = V(11)
      XSAMP = V(4)
      YSAMP = V(5)
      ZSAMP = V(6)

      CALL GEOCRS ( UDIR, VDIR, WDIR )
      CALL GEOREG ( XSAMP, YSAMP, ZSAMP, MREG, IDISC )

      WEIPRI = WEIPRI + ONEONE
      NPFLKA = NPFLKA + 1
      WTFLK  (NPFLKA) = ONEONE
      ILOFLK (NPFLKA) = KPART
      LRADDC (NPFLKA) = .FALSE.
      IGROUP (NPFLKA) = 0
      LOFLK  (NPFLKA) = 1
      LOUSE  (NPFLKA) = 0
      KCHFLK (NPFLKA) = 0
      ECRFLK (NPFLKA) = ZERZER
      INFSTK (NPFLKA) = 0
      LNFSTK (NPFLKA) = 0
      ANFSTK (NPFLKA) = ZERZER
      IPRSTK (NPFLKA) = 0
      EKPSTK (NPFLKA) = ZERZER
      DO 3600 ISPR = 1, MKBMX1
         SPAREK (ISPR,NPFLKA) = ZERZER
 3600 CONTINUE
      DO 3800 ISPR = 1, MKBMX2
         ISPARK (ISPR,NPFLKA) = 0
 3800 CONTINUE
      ISPARK (MKBMX2,NPFLKA) = NPFLKA
      NPARMA = NPARMA + 1
      NUMPAR (NPFLKA) = NPARMA
      NEVENT (NPFLKA) = 0
      DFNEAR (NPFLKA) = +ZERZER
      AGESTK (NPFLKA) = +ZERZER
      AKNSHR (NPFLKA) = -TWOTWO
      TKEFLK (NPFLKA) = V(14)
      PMOFLK (NPFLKA) = SQRT( V(14) * ( V(14) + TWOTWO * AM(KPART) ) )
      TXFLK  (NPFLKA) = UDIR
      TYFLK  (NPFLKA) = VDIR
      TZFLK  (NPFLKA) = WDIR
      TXPOL  (NPFLKA) = -TWOTWO
      TYPOL  (NPFLKA) = +ZERZER
      TZPOL  (NPFLKA) = +ZERZER
      XFLK   (NPFLKA) = XSAMP
      YFLK   (NPFLKA) = YSAMP
      ZFLK   (NPFLKA) = ZSAMP
      NRGFLK (NPFLKA) = MREG
      TKESUM = TKESUM + ( TKEFLK (NPFLKA) + AMDISC (KPART) )
     &       * WTFLK (NPFLKA)
      RADDLY (NPFLKA) = ZERZER
      CALL GEOHSM ( NHSPNT (NPFLKA), 1, -11, MLATTC )
      NLATTC (NPFLKA) = MLATTC
      CMPATH (NPFLKA) = ZERZER
      RETURN

 900  CONTINUE
      CALL FLABRT( 'SOURCE', 'primaries.csv exhausted' )
      RETURN
      END
