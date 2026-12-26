*                                                                      *
*=== mgdraw ===========================================================*
*
*  Credit: the DET_LAT entry scoring (end region looked up by name,
*  entry test, kinetic energy at entry) is adapted from Daniele
*  Calzolari's mgdraw_in_noz_area.f (mucoll-mdi-simulation-lattice-0.8,
*  CERN GitLab). Needs his part_info.inc from the same package.
*                                                                      *
      SUBROUTINE MGDRAW ( ICODE, MREG )

      INCLUDE 'dblprc.inc'
      INCLUDE 'dimpar.inc'
      INCLUDE 'iounit.inc'
      INCLUDE 'part_info.inc'
*
*----------------------------------------------------------------------*
*                                                                      *
*     Copyright (C) 2003-2019:  CERN & INFN                            *
*     All Rights Reserved.                                             *
*                                                                      *
*     Muon collider interaction region user defined scoring.
*     yieldgap copy + DET_LAT_origin.txt (stuprf_origin.f tags)        *           *
*     By D.Calzolari                                                   *
*     Written variables:                                               *
*        JTRACK = Particle id of the crossing particle                 *
*        JMOTHE = Particle id of the mother particle                   *
*        ETRACK-AM(JTRACK) = Kinetic energy of the crossing particle   *
*        XSCO, YSCO, ZSCO = Position of crossing                       *
*        CXTRCK, CYTRCK, CZTRCK = Direction of crossing                *
*        ATRACK = Age at the scoring                                   *
*        AGESAMP = Age at the muon decay                               *
*        AGECROS = age at the moment of the bunch crossing             *
*        XSAMP, YSAMP, ZSAMP = Original muon decay position (sampled)  *
*        MOXTRK, MOYTRK, MOZTRK = Position of the mother               *
*        PXMOTH, PYMOTH, PZMOTH = Momentum of the mother               *
*        MATRCK = Age of birth of the crossing particle                *
*                                                                      *
*     Created on   01 March 1990   by        Alfredo Ferrari           *
*                                              INFN - Milan            *
*                                                                      *
*----------------------------------------------------------------------*
*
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
*
*
      LOGICAL LFCOPE
      INTEGER JTRACK, JMOTHE
      DOUBLE PRECISION EKIN, 
     &        XSCO, YSCO, ZSCO,
     &        CXTRCK, CYTRCK, CZTRCK,
     &        ATRACK
      INTEGER, SAVE :: N_REG_END, LUNORG
      CHARACTER*8 VRGNAM, RRGNAM
      CHARACTER*8 NRGNAM, MRGNAM
      SAVE LFCOPE
      DATA LFCOPE / .FALSE. /
*
*----------------------------------------------------------------------*
*                                                                      *
*     Icode = 1: call from Kaskad                                      *
*     Icode = 2: call from Emfsco                                      *
*     Icode = 3: call from Kasneu                                      *
*     Icode = 4: call from Kashea                                      *
*     Icode = 5: call from Kasoph                                      *
*                                                                      *
*----------------------------------------------------------------------*
*                                                                      *
      IF ( .NOT. LFCOPE ) THEN
         LFCOPE = .TRUE.
         !Save the region number in N_REG_END
         NRGNAM = 'DET_LAT'
         CALL GEON2R ( NRGNAM, N_REG_END, IERR1 )
         IF ( IERR1 .EQ. 1 ) CALL FLABRT ("Missing detector region")
         WRITE ( LUNOUT , * ) "Region DET_LAT found in reg. number: ", 
     &                    N_REG_END
         SCOORD = 0D+0
         OPEN ( UNIT = IODRAW, FILE = 'DET_LAT_hits.txt',
     &          STATUS = 'REPLACE', FORM ='FORMATTED' )
         LUNORG = 92
         CALL OAUXFI( 'DET_LAT_origin.txt', LUNORG, 'NEW', IERR2 )
      END IF
*
*  |  End of quenching
*  +-------------------------------------------------------------------*
      RETURN
*
*======================================================================*
*                                                                      *
*     Boundary-(X)crossing DRAWing:                                    *
*                                                                      *
*     Icode = 1x: call from Kaskad                                     *
*             19: boundary crossing                                    *
*     Icode = 2x: call from Emfsco                                     *
*             29: boundary crossing                                    *
*     Icode = 3x: call from Kasneu                                     *
*             39: boundary crossing                                    *
*     Icode = 4x: call from Kashea                                     *
*             49: boundary crossing                                    *
*     Icode = 5x: call from Kasoph                                     *
*             59: boundary crossing                                    *
*                                                                      *
*======================================================================*
*                                                                      *
      ENTRY BXDRAW ( ICODE, MREG, NEWREG, XSCO, YSCO, ZSCO )
*     In case of heavy fragments, just leave
      IF ( JTRACK .LT. -6 ) RETURN
*     When going in the detector area, save the particle
      IF ( NEWREG .EQ. N_REG_END ) THEN
         EKIN = ETRACK - AM(JTRACK)
         WRITE(IODRAW,'(I8,1X,I4,1P,6(1X,E13.6))')
     &        NCASE, JTRACK, EKIN, XSCO, YSCO, ZSCO,
     &        ATRACK + AGESAMP - AGECROS, ZSAMP
*        creation point from stuprf_origin.f (one line per hit line)
         IF ( ISPUSR(1) .GT. 0 ) THEN
            CALL GEOR2N ( ISPUSR(1), VRGNAM, IERR3 )
         ELSE
            VRGNAM = 'primary'
         END IF
         IF ( ISPUSR(4) .GT. 0 ) THEN
            CALL GEOR2N ( ISPUSR(4), RRGNAM, IERR3 )
         ELSE
            RRGNAM = 'none'
         END IF
         WRITE(LUNORG,'(I8,1X,I4,1P,7(1X,E13.6),1X,A8,1X,I4,
     &        1P,4(1X,E13.6),1X,A8,1X,I4)')
     &        NCASE, JTRACK, EKIN, ATRACK + AGESAMP - AGECROS,
     &        SPAUSR(1), SPAUSR(2), SPAUSR(3),
     &        SPAUSR(5) + AGESAMP - AGECROS, SPAUSR(4), VRGNAM,
     &        ISPUSR(2), SPAUSR(6), SPAUSR(7), SPAUSR(8), SPAUSR(9),
     &        RRGNAM, ISPUSR(3)
      END IF     
      RETURN
*
*======================================================================*
*                                                                      *
*     Event End DRAWing:                                               *
*                                                                      *
*======================================================================*
*                                                                      *
      ENTRY EEDRAW ( ICODE )
      RETURN
*
*======================================================================*
*                                                                      *
*     ENergy deposition DRAWing:                                       *
*                                                                      *
*     Icode = 1x: call from Kaskad                                     *
*             10: elastic interaction recoil                           *
*             11: inelastic interaction recoil                         *
*             12: stopping particle                                    *
*             13: pseudo-neutron deposition                            *
*             14: escape                                               *
*             15: time kill                                            *
*             16: recoil from (heavy) bremsstrahlung                   *
*     Icode = 2x: call from Emfsco                                     *
*             20: local energy deposition (i.e. photoelectric)         *
*             21: below threshold, iarg=1                              *
*             22: below threshold, iarg=2                              *
*             23: escape                                               *
*             24: time kill                                            *
*     Icode = 3x: call from Kasneu                                     *
*             30: target recoil                                        *
*             31: below threshold                                      *
*             32: escape                                               *
*             33: time kill                                            *
*     Icode = 4x: call from Kashea                                     *
*             40: escape                                               *
*             41: time kill                                            *
*             42: delta ray stack overflow                             *
*     Icode = 5x: call from Kasoph                                     *
*             50: optical photon absorption                            *
*             51: escape                                               *
*             52: time kill                                            *
*                                                                      *
*======================================================================*
*                                                                      *
      ENTRY ENDRAW ( ICODE, MREG, RULL, XSCO, YSCO, ZSCO )
      RETURN
*
*======================================================================*
*                                                                      *
*     SOurce particle DRAWing:                                         *
*                                                                      *
*======================================================================*
*
      ENTRY SODRAW
      RETURN
*
*======================================================================*
*                                                                      *
*     USer dependent DRAWing:                                          *
*                                                                      *
*     Icode = 10x: call from Kaskad                                    *
*             100: elastic   interaction secondaries                   *
*             101: inelastic interaction secondaries                   *
*             102: particle decay  secondaries                         *
*             103: delta ray  generation secondaries                   *
*             104: pair production secondaries                         *
*             105: bremsstrahlung  secondaries                         *
*             110: radioactive decay products                          *
*     Icode = 20x: call from Emfsco                                    *
*             208: bremsstrahlung secondaries                          *
*             210: Moller secondaries                                  *
*             212: Bhabha secondaries                                  *
*             214: in-flight annihilation secondaries                  *
*             215: annihilation at rest   secondaries                  *
*             217: pair production        secondaries                  *
*             219: Compton scattering     secondaries                  *
*             221: photoelectric          secondaries                  *
*             225: Rayleigh scattering    secondaries                  *
*             237: mu pair production     secondaries                  *
*     Icode = 30x: call from Kasneu                                    *
*             300: interaction secondaries                             *
*     Icode = 40x: call from Kashea                                    *
*             400: delta ray  generation secondaries                   *
*  For all interactions secondaries are put on GENSTK common (kp=1,np) *
*  but for KASHEA delta ray generation where only the secondary elec-  *
*  tron is present and stacked on FLKSTK common for kp=npflka          *
*                                                                      *
*======================================================================*
*
      ENTRY USDRAW ( ICODE, MREG, XSCO, YSCO, ZSCO )
      RETURN
*=== End of subrutine Mgdraw ==========================================*
      END

