cmake_minimum_required(VERSION 3.16)
project(G4FlukaComparison)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CUDA_STANDARD 17)

# Batch build (no UI/vis; the beamline framework and all OSPool/Perlmutter jobs):
# only needs Geant4 with GDML. Interactive builds keep ui_all vis_all.
set(G4FLUKA_BATCH OFF CACHE BOOL "Batch-only executable (no UI/vis)")
if(G4FLUKA_BATCH)
    find_package(Geant4 REQUIRED gdml)
    add_definitions(-DG4FLUKA_BATCH)
else()
    find_package(Geant4 REQUIRED ui_all vis_all gdml)
endif()
include(${Geant4_USE_FILE})
set(G4FLUKA_PROBES ON CACHE BOOL "Also build the xsprobe/gnxsprobe cross-section probes")

#----------------------------------------------------------------------------
# FLUKA.CERN interface (optional): swaps neutronInelastic/protonInelastic
# for the FLUKA (PEANUT) interface in PhysicsListFluka -- see
# include/PhysicsListFluka.hh. Off by default so the ordinary FTFP_BERT_HP
# build (used by every other run) needs no FLUKA dependency.
#
# To build with it:
#   source /path/to/geant4/bin/geant4.sh
#   source /scratch/jdervan/flukastudy/FlukaInterface/env_FLUKA_G4_interface.sh
#   cmake .. -DGeant4_DIR=... -DG4_USE_FLUKA=1
#   make -j
set(G4_USE_FLUKA OFF CACHE BOOL "Using FLUKA.CERN interface")
if(G4_USE_FLUKA)
    message(STATUS "G4_USE_FLUKA=ON : building g4fluka with the FLUKA.CERN interface")
    list(APPEND CMAKE_MODULE_PATH "${Geant4_DIR}/Modules")
    add_definitions(-DG4_USE_FLUKA)
    find_package(FLUKAInterface REQUIRED)
    if(NOT FLUKAInterface_FOUND)
        message(FATAL_ERROR "FLUKA cmake module was NOT found! Did you source env_FLUKA_G4_interface.sh?")
    endif()
else()
    message(STATUS "G4_USE_FLUKA=OFF : building g4fluka without the FLUKA.CERN interface (default). \n \
    Repeat cmake with -DG4_USE_FLUKA=1 (after sourcing env_FLUKA_G4_interface.sh) to enable it.")
endif()

#----------------------------------------------------------------------------
# Lean build for the CPU-timing benchmark (phase0/CPU_TIMING_HANDOFF.md):
# compiles out every SteppingAction/MeshSD diagnostic, keeping only the
# scorers the FLUKA deck has (BdxNeut/Prot/Phot/CHad/Elec, YldNeut,
# EdepSlab/NeutSlab meshes), so G4 and FLUKA pay for the same scoring.
# Use a separate build dir (build_lean), never build_fluka.
set(G4FLUKA_LEAN OFF CACHE BOOL "Compile out diagnostic tallies (timing benchmark)")

#----------------------------------------------------------------------------
# Celeritas (GPU EM offload) build: e-/e+/gamma tracked by Celeritas via the
# Geant4 tracking manager (CELER_DISABLE=1 at run time = plain Geant4).
# Implies the lean build; slab-exit spectra move to BoundarySD on DSTREG,
# because offloaded tracks never reach SteppingAction. Use its own build dir
# (build_celer*), with Celeritas_DIR pointing at a Celeritas >= 0.7 install
# built against the same Geant4. A CUDA Celeritas (CELERITAS_USE_CUDA) also
# compiles src/CelerBeamline.cu, the device side of the beamline black-hole
# kill (CelerBlackHole.hh), for Celeritas's CMAKE_CUDA_ARCHITECTURES.
set(G4FLUKA_CELERITAS OFF CACHE BOOL "Offload EM to Celeritas")
if(G4FLUKA_CELERITAS)
    message(STATUS "G4FLUKA_CELERITAS=ON : EM offload to Celeritas (implies G4FLUKA_LEAN)")
    set(G4FLUKA_LEAN ON CACHE BOOL "Compile out diagnostic tallies (timing benchmark)" FORCE)
    find_package(Celeritas 0.7 REQUIRED)  # enables CUDA when Celeritas has it
    add_definitions(-DG4FLUKA_CELERITAS -DG4FLUKA_BOUNDARY_SD)
    if(CELERITAS_USE_CUDA)
        message(STATUS "Celeritas has CUDA (${CMAKE_CUDA_ARCHITECTURES}): device black-hole kernel")
        add_definitions(-DG4FLUKA_CELERITAS_CUDA)
    endif()
endif()
if(G4FLUKA_LEAN)
    message(STATUS "G4FLUKA_LEAN=ON : diagnostic tallies compiled out")
    add_definitions(-DG4FLUKA_LEAN)
endif()

# Headers
include_directories(${PROJECT_SOURCE_DIR}/include)
if(G4_USE_FLUKA)
    include_directories(${FLUKAInterface_INCLUDE_DIR})
endif()

# Sources
file(GLOB SOURCES ${PROJECT_SOURCE_DIR}/src/*.cc)

if(G4FLUKA_CELERITAS AND CELERITAS_USE_CUDA)
    list(APPEND SOURCES ${PROJECT_SOURCE_DIR}/src/CelerBeamline.cu)
endif()

if(G4FLUKA_BATCH)
    # no UI or vis libraries (as geant4-config --libs-without-gui): LCG's EL9
    # G4interfaces needs Motif (libXm), absent there, and the vis drivers need it
    list(FILTER Geant4_LIBRARIES EXCLUDE REGEX
         "G4(interfaces|vis_management|ToolsSG|FR|RayTracer|Tree|VRML|GMocren|modeling|OpenGL|OpenInventor|Qt3D|Vtk)")
endif()

add_executable(g4fluka g4fluka.cc ${SOURCES})
target_link_libraries(g4fluka ${Geant4_LIBRARIES})
if(G4FLUKA_CELERITAS)
    # Celeritas::accel = Geant4 integration (TrackingManagerIntegration); it
    # pulls in celeritas/orange/geocel/corecel. celeritas_target_link_libraries
    # handles CUDA device linking when Celeritas was built with CUDA.
    if(COMMAND celeritas_target_link_libraries)
        celeritas_target_link_libraries(g4fluka Celeritas::accel)
    else()
        target_link_libraries(g4fluka Celeritas::accel)
    endif()
endif()
if(G4_USE_FLUKA)
    target_link_libraries(g4fluka ${FLUKAInterface_LIBRARIES})
    # libfluka_no_random.a (via Biaser.o/PopulationController.o/tetraf.o,
    # pulled in transitively) references FLUKA's geometry-viewer/data/math
    # helper symbols (MeshData, Usrbin, SolidMesh, ...) that live in
    # separate archives. This is the same set fluka-config's own --lib
    # (used by bin/lfluka to link any FLUKA-linked executable) lists
    # alongside -lfluka; env_FLUKA_G4_interface.sh doesn't add them since
    # the interface's own test executable apparently doesn't need them.
    if(NOT DEFINED ENV{FLUKA_LIB_DIR})
        message(FATAL_ERROR "\n $FLUKA_LIB_DIR is not set! Did you source env_FLUKA_G4_interface.sh? \n")
    endif()
    target_link_libraries(g4fluka
        -L$ENV{FLUKA_LIB_DIR} -lgeometry -ldata -lmath -ltool -lz -lpthread)
endif()

# Copy macros to build directory
file(GLOB MACROS macros/*.mac)
foreach(_mac ${MACROS})
    configure_file(${_mac} ${PROJECT_BINARY_DIR} COPYONLY)
endforeach()

# Cross-section probe (neutron in W, native vs FLUKA-interface data sets)
if(G4FLUKA_PROBES)
add_executable(xsprobe probe/xsprobe.cc ${SOURCES})
target_link_libraries(xsprobe ${Geant4_LIBRARIES})
if(G4_USE_FLUKA)
    target_link_libraries(xsprobe ${FLUKAInterface_LIBRARIES}
        -L$ENV{FLUKA_LIB_DIR} -lgeometry -ldata -lmath -ltool -lz -lpthread)
endif()
add_executable(gnxsprobe probe/gnxsprobe.cc ${SOURCES})
target_link_libraries(gnxsprobe ${Geant4_LIBRARIES})
if(G4_USE_FLUKA)
    target_link_libraries(gnxsprobe ${FLUKAInterface_LIBRARIES}
        -L$ENV{FLUKA_LIB_DIR} -lgeometry -ldata -lmath -ltool -lz -lpthread)
endif()
endif()
