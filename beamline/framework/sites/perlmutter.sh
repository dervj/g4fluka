# Site profile: NERSC Perlmutter -- TEMPLATE, NOT YET TESTED (fill in on first login).
# Perlmutter runs SLES 15, so the EL9 LCG binaries need an EL9 container. Two routes:
#  (a) shifter with the OSPool images pulled from Docker Hub
#      (shifterimg pull docker:opensciencegrid/osgvo-el9:latest, and an EL9 CUDA 12
#      image for GPU) plus CVMFS for LCG_110a, if /cvmfs/sft.cern.ch is mounted on
#      the compute nodes (check: ls /cvmfs/sft.cern.ch/lcg/views/LCG_110a);
#  (b) no container: Perlmutter's own gcc/cmake/cudatoolkit modules and a Geant4
#      11.4.2 built there (then the Celeritas and g4fluka builds follow the same
#      build.sh steps with BIB_CONTAINER=none).
# FLUKA (licence: your own download) and its data go in $FLUKA_PATH on $CFS or $HOME.
BIB_CONTAINER=shifter
BIB_IMAGE_CPU=docker:opensciencegrid/osgvo-el9:latest
BIB_IMAGE_GPU=docker:opensciencegrid/osgvo-el9-cuda:latest   # placeholder: an EL9 + CUDA 12.x image
BIB_SHIFTER_OPTS="--module=cvmfs${BIB_GPU:+,gpu}"
BIB_SETUP='source /cvmfs/sft.cern.ch/lcg/views/LCG_110a/x86_64-el9-gcc13-opt/setup.sh'
BIB_SETUP_GPU='export PATH=/usr/local/cuda/bin:$PATH'
BIB_CMAKE_MODULES=$BIB_REPO/celeritas/cmake-stubs
