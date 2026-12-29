# Site profile: NERSC Perlmutter -- TEMPLATE, NOT YET TESTED (fill in on first login;
# phase0/PERLMUTTER_HANDOFF.md). Perlmutter runs SLES 15, so the EL9 LCG binaries need an
# EL9 container. Two routes:
#  (a) shifter + CVMFS (this template): NERSC documents /cvmfs on login and compute nodes
#      and shifter --module=cvmfs (docs.nersc.gov/services/cvmfs/). Check that
#      sft.cern.ch is served: ls /cvmfs/sft.cern.ch/lcg/views/LCG_110a/x86_64-el9-gcc13-opt
#      Same images and LCG_110a stack as the local and OSPool runs -> results can be
#      bit-identical to the validated runs. Images: shifterimg pull <name> first.
#  (b) no container: Perlmutter's own gcc/cmake/cudatoolkit modules and Geant4 11.4.2
#      built there; set BIB_CONTAINER=none, BIB_SETUP to the module loads + geant4.sh,
#      BIB_CMAKE_MODULES empty (the stubs are for LCG's Geant4 config only).
# FLUKA (licence: your own download) goes in $FLUKA_PATH on $CFS or $HOME, writable.
BIB_CONTAINER=shifter
BIB_IMAGE_CPU=docker:opensciencegrid/osgvo-el9:latest
BIB_IMAGE_GPU=docker:nvidia/cuda:12.6.3-devel-rockylinux9     # placeholder: any EL9 + CUDA 12.6 devel image
BIB_SHIFTER_OPTS="--module=cvmfs"
BIB_SHIFTER_OPTS_GPU="--module=cvmfs,gpu"
BIB_SETUP='source /cvmfs/sft.cern.ch/lcg/views/LCG_110a/x86_64-el9-gcc13-opt/setup.sh'
BIB_SETUP_GPU='export PATH=/usr/local/cuda/bin:$PATH CUDACXX=/usr/local/cuda/bin/nvcc'
BIB_CMAKE_MODULES=$BIB_REPO/celeritas/cmake-stubs
