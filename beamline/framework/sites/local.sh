# Site profile: this cluster's login/compute nodes, and any host with CVMFS and
# apptainer. The stack is LCG_110a (Geant4 11.4.2, gcc 13) inside the OSPool EL9
# image; CUDA builds/runs use the htc/rocky:9-cuda-12.6.0 image (CUDA 12.6,
# gcc 13 from the same LCG view), the images the OSPool jobs run in.
BIB_CONTAINER=apptainer
BIB_IMAGE_CPU=/cvmfs/singularity.opensciencegrid.org/opensciencegrid/osgvo-el9:latest
BIB_IMAGE_GPU=/cvmfs/singularity.opensciencegrid.org/htc/rocky:9-cuda-12.6.0
BIB_SETUP='source /cvmfs/sft.cern.ch/lcg/views/LCG_110a/x86_64-el9-gcc13-opt/setup.sh'
BIB_SETUP_GPU='export PATH=/usr/local/cuda-12.6/bin:$PATH CUDACXX=/usr/local/cuda-12.6/bin/nvcc'
BIB_BINDS=/cvmfs
# LCG_110a's Geant4Config.cmake wants Motif and expat headers, absent in the images
BIB_CMAKE_MODULES=$BIB_REPO/celeritas/cmake-stubs
