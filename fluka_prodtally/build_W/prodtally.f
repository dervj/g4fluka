*=== prodtally =========================================================*
*  Production-side gamma tally per neutron-inelastic collision (FLUKA,
*  standalone). Mirrors g4fluka SteppingAction "ProdGammaPerCollision /
*  ProdResidual / ProdInventory": projectile = neutron with KE >= 20 MeV,
*  ICODE 101 (inelastic secondaries). Secondaries are read from GENSTK
*  (+ FHEAVY for evaporated / fragment ions). No transport involved.
*  Keys: target group IT (1=H, 2=B, 3=C, 4=other) x parent-KE bin IP
*  (W variant: 1=20-50, 2=50-100, 3=100-200, 4=200-500, 5=>=500 MeV, matching g4fluka NeutronYieldPerCollision bands).
*  Output (text, overwritten every 1000 events): $PRODTALLY_PREFIX.<pid>.dat
*=======================================================================*
      SUBROUTINE PTFILL ( ICODE )
      INCLUDE 'dblprc.inc'
      INCLUDE 'dimpar.inc'
      INCLUDE 'iounit.inc'
      INCLUDE 'fheavy.inc'
      INCLUDE 'genstk.inc'
      INCLUDE 'paprop.inc'
      INCLUDE 'resnuc.inc'
      INCLUDE 'trackr.inc'
      PARAMETER ( NB = 100 )
      COMMON / PRODCM / GSPEC (NB,4,5), NCOLL (4,5), SPCNT (0:130,4,5),
     &                  SPEK (0:130,4,5),
     &                  RESN (4,0:12,0:30), RESG (3,4,0:12,0:30),
     &                  NDBG, NEVT
      DOUBLE PRECISION GSPEC, SPEK
      INTEGER NCOLL, RESN, NDBG, NEVT
      DOUBLE PRECISION SPCNT, RESG
      SAVE / PRODCM /
      DOUBLE PRECISION EKP, EK, EG, EDGE1, RATIO
      INTEGER IT, IP, I, KP, IB, IZT, IAT, IZR, IAR, IBAND, IZH, IAH
      INTEGER NG(3), ICHG, IBAR
      LOGICAL LFIRST
      SAVE LFIRST
      DATA LFIRST / .TRUE. /
      IF ( JTRACK .NE. 8 ) RETURN
      EKP = ETRACK - AM (8)
      IF ( EKP .LT. 0.020D+00 ) RETURN
      IF ( EKP .LT. 0.050D+00 ) THEN
         IP = 1
      ELSE IF ( EKP .LT. 0.100D+00 ) THEN
         IP = 2
      ELSE IF ( EKP .LT. 0.200D+00 ) THEN
         IP = 3
      ELSE IF ( EKP .LT. 0.500D+00 ) THEN
         IP = 4
      ELSE
         IP = 5
      END IF
*  target identity from RESNUC (checked against charge/baryon balance below)
      IZT = ICHTAR
      IAT = IBTAR
      IF ( IZT .EQ. 1 ) THEN
         IT = 1
      ELSE IF ( IZT .EQ. 5 ) THEN
         IT = 2
      ELSE IF ( IZT .EQ. 6 ) THEN
         IT = 3
      ELSE
         IT = 4
      END IF
      NCOLL (IT,IP) = NCOLL (IT,IP) + 1
      NG (1) = 0
      NG (2) = 0
      NG (3) = 0
      EDGE1 = 1.0D-04
      RATIO = 5000.D+00 ** 0.01D+00
      ICHG = 0
      IBAR = 0
      DO 100 I = 1, NP
         KP = KPART (I)
         EK = TKI (I)
         IF ( KP .GE. 0 .AND. KP .LE. 130 ) THEN
            SPCNT (KP,IT,IP) = SPCNT (KP,IT,IP) + 1.D+00
            SPEK  (KP,IT,IP) = SPEK  (KP,IT,IP) + EK * 1.D+03
         END IF
         IF ( KP .GE. 1 ) THEN
            ICHG = ICHG + ICHRGE (KP)
            IBAR = IBAR + IBARCH (KP)
         END IF
         IF ( KP .NE. 7 ) GO TO 100
         EG = EK
         IF ( EG .GE. EDGE1 .AND. EG .LT. 0.5D+00 ) THEN
            IB = INT ( LOG (EG / EDGE1) / LOG (RATIO) ) + 1
            IF ( IB .GE. 1 .AND. IB .LE. NB )
     &         GSPEC (IB,IT,IP) = GSPEC (IB,IT,IP) + 1.D+00
         END IF
         IF ( EG .LT. 1.0D-04 ) THEN
            GO TO 100
         ELSE IF ( EG .LT. 5.0D-04 ) THEN
            NG (1) = NG (1) + 1
         ELSE IF ( EG .LT. 4.0D-03 ) THEN
            NG (2) = NG (2) + 1
         ELSE
            NG (3) = NG (3) + 1
         END IF
  100 CONTINUE
*  heavy fragments / evaporated light ions
      IZH = 0
      IAH = 0
      DO 200 I = 1, NPHEAV
         KP = KHEAVY (I)
         IF ( KP .GE. 3 .AND. KP .LE. 12 ) THEN
            SPCNT (100+KP,IT,IP) = SPCNT (100+KP,IT,IP) + 1.D+00
            IF ( KP .LE. 6 ) SPEK (100+KP,IT,IP) =
     &         SPEK (100+KP,IT,IP) + TKHEAV (I) * 1.D+03
            ICHG = ICHG + ICHEAV (KP)
            IBAR = IBAR + IBHEAV (KP)
            IF ( IBHEAV (KP) .GT. 4 .AND. IBHEAV (KP) .GT. IAH ) THEN
               IAH = IBHEAV (KP)
               IZH = ICHEAV (KP)
            END IF
         END IF
  200 CONTINUE
*  residual nucleus (RESNUC): largest A > 4 among residual + heavy frag.
      IZR = 0
      IAR = 0
      IF ( IBRES .GT. 4 ) THEN
         IZR = ICRES
         IAR = IBRES
      END IF
      IF ( IAH .GT. IAR ) THEN
         IZR = IZH
         IAR = IAH
      END IF
      IF ( IZR .LT. 0 .OR. IZR .GT. 12 .OR. IAR .GT. 30 ) THEN
         IZR = 0
         IAR = 0
      END IF
      RESN (IT,IZR,IAR) = RESN (IT,IZR,IAR) + 1
      DO 300 IBAND = 1, 3
         RESG (IBAND,IT,IZR,IAR) = RESG (IBAND,IT,IZR,IAR) + NG (IBAND)
  300 CONTINUE
      IF ( NDBG .LT. 40 ) THEN
         IF ( NDBG .EQ. 0 ) OPEN ( UNIT = 78, FILE = 'ptdbg.txt' )
         NDBG = NDBG + 1
         WRITE (78,*) 'PTDBG ekp=',EKP,' ICHTAR/IBTAR=',ICHTAR,
     &        IBTAR,' ICRES/IBRES=',ICRES,IBRES,' NP=',NP,
     &        ' NPHEAV=',NPHEAV,' sumQ/sumA(sec)=',ICHG,IBAR,
     &        ' ngam(0.1-0.5,0.5-4,>=4)=',NG,' TV=',TV,' IDEEXG=',IDEEXG
         DO 400 I = 1, NP
            WRITE (78,*) '   sec KPART=',KPART(I),' TKI(MeV)=',
     &           TKI(I)*1.D+03
  400    CONTINUE
      END IF
      IF ( NDBG .EQ. 40 ) CLOSE ( 78 )
      RETURN
      END

      SUBROUTINE PTEVT
      INCLUDE 'dblprc.inc'
      PARAMETER ( NB = 100 )
      COMMON / PRODCM / GSPEC (NB,4,5), NCOLL (4,5), SPCNT (0:130,4,5),
     &                  SPEK (0:130,4,5),
     &                  RESN (4,0:12,0:30), RESG (3,4,0:12,0:30),
     &                  NDBG, NEVT
      DOUBLE PRECISION GSPEC, SPEK
      INTEGER NCOLL, RESN, NDBG, NEVT
      DOUBLE PRECISION SPCNT, RESG
      SAVE / PRODCM /
      NEVT = NEVT + 1
      IF ( MOD (NEVT,1000) .EQ. 0 ) CALL PTDUMP
      RETURN
      END

      SUBROUTINE PTDUMP
      INCLUDE 'dblprc.inc'
      PARAMETER ( NB = 100 )
      COMMON / PRODCM / GSPEC (NB,4,5), NCOLL (4,5), SPCNT (0:130,4,5),
     &                  SPEK (0:130,4,5),
     &                  RESN (4,0:12,0:30), RESG (3,4,0:12,0:30),
     &                  NDBG, NEVT
      DOUBLE PRECISION GSPEC, SPEK
      INTEGER NCOLL, RESN, NDBG, NEVT
      DOUBLE PRECISION SPCNT, RESG
      SAVE / PRODCM /
      CHARACTER*256 PREF, FNAME
      CHARACTER*16 CPID
      INTEGER IT, IP, I, IZ, IA, PID, GETPID
      CALL GETENV ( 'PRODTALLY_PREFIX', PREF )
      IF ( PREF .EQ. ' ' ) PREF = 'prodtally'
      PID = GETPID ()
      WRITE ( CPID, '(I0)' ) PID
      FNAME = PREF ( 1:LNBLNK (PREF) ) // '.' // CPID ( 1:LNBLNK
     &        (CPID) ) // '.dat'
      OPEN ( UNIT = 77, FILE = FNAME, STATUS = 'UNKNOWN' )
      WRITE (77,'(A,I10)') '# events', NEVT
      DO 10 IT = 1, 4
         DO 10 IP = 1, 5
            IF ( NCOLL (IT,IP) .GT. 0 ) THEN
               WRITE (77,'(A,3I4,I12)') 'COLL', IT, IP, 0, NCOLL(IT,IP)
               DO 20 I = 1, NB
                  IF ( GSPEC (I,IT,IP) .GT. 0.D+00 )
     &              WRITE (77,'(A,3I4,1X,ES16.8)') 'GSPEC', IT, IP, I,
     &                GSPEC (I,IT,IP)
   20          CONTINUE
               DO 30 I = 0, 130
                  IF ( SPCNT (I,IT,IP) .GT. 0.D+00 )
     &              WRITE (77,'(A,3I4,1X,2ES16.8)') 'SPEC', IT, IP, I,
     &                SPCNT (I,IT,IP), SPEK (I,IT,IP)
   30          CONTINUE
            END IF
   10 CONTINUE
      DO 40 IT = 1, 4
         DO 40 IZ = 0, 12
            DO 40 IA = 0, 30
               IF ( RESN (IT,IZ,IA) .GT. 0 )
     &           WRITE (77,'(A,4I4,I12,3ES16.8)') 'RES', IT, IZ, IA, 0,
     &             RESN (IT,IZ,IA), RESG (1,IT,IZ,IA), RESG (2,IT,IZ,IA),
     &             RESG (3,IT,IZ,IA)
   40 CONTINUE
      CALL PTELDMP
      CLOSE ( 77 )
      RETURN
      END

      SUBROUTINE PTELDMP
      COMMON / ELASCM / ELN (5), ELIN (5), ELOUT (5)
      DOUBLE PRECISION ELN, ELIN, ELOUT
      SAVE / ELASCM /
      INTEGER IP
      DO 10 IP = 1, 5
         IF ( ELN (IP) .GT. 0.D+00 ) WRITE (77,'(A,I4,3ES16.8)') 'ELAS',
     &      IP, ELN (IP), ELIN (IP), ELOUT (IP)
   10 CONTINUE
      RETURN
      END

      SUBROUTINE PTELAS
*  elastic collisions of neutrons with KE >= 20 MeV, bands as PTFILL
      INCLUDE 'dblprc.inc'
      INCLUDE 'dimpar.inc'
      INCLUDE 'genstk.inc'
      INCLUDE 'paprop.inc'
      INCLUDE 'trackr.inc'
      COMMON / ELASCM / ELN (5), ELIN (5), ELOUT (5)
      DOUBLE PRECISION ELN, ELIN, ELOUT
      SAVE / ELASCM /
      DOUBLE PRECISION EKP
      INTEGER IP, I
      IF ( JTRACK .NE. 8 ) RETURN
      EKP = ETRACK - AM (8)
      IF ( EKP .LT. 0.020D+00 ) RETURN
      IF ( EKP .LT. 0.050D+00 ) THEN
         IP = 1
      ELSE IF ( EKP .LT. 0.100D+00 ) THEN
         IP = 2
      ELSE IF ( EKP .LT. 0.200D+00 ) THEN
         IP = 3
      ELSE IF ( EKP .LT. 0.500D+00 ) THEN
         IP = 4
      ELSE
         IP = 5
      END IF
      DO 10 I = 1, NP
         IF ( KPART (I) .EQ. 8 ) THEN
            ELN (IP) = ELN (IP) + 1.D+00
            ELIN (IP) = ELIN (IP) + EKP * 1.D+03
            ELOUT (IP) = ELOUT (IP) + TKI (I) * 1.D+03
            RETURN
         END IF
   10 CONTINUE
      RETURN
      END
