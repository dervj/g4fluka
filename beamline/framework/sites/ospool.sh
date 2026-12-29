# Site profile: inside an OSPool job. HTCondor has already started the job in
# the image (bibval.sub: osgvo-el9 for CPU, htc/rocky:9-cuda-12.6.0 for GPU), so
# no container here; LCG_110a comes from CVMFS on the worker.
BIB_CONTAINER=none
BIB_SETUP='source /cvmfs/sft.cern.ch/lcg/views/LCG_110a/x86_64-el9-gcc13-opt/setup.sh'
BIB_SETUP_GPU='export PATH=/usr/local/cuda-12.6/bin:$PATH'
