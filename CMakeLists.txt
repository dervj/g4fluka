cmake_minimum_required(VERSION 3.16)
project(G4FlukaComparison)

set(CMAKE_CXX_STANDARD 17)

# Find Geant4 — adjust the path if needed
find_package(Geant4 REQUIRED ui_all vis_all)
include(${Geant4_USE_FILE})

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
# built against the same Geant4.
set(G4FLUKA_CELERITAS OFF CACHE BOOL "Offload EM to Celeritas")
if(G4FLUKA_CELERITAS)
    message(STATUS "G4FLUKA_CELERITAS=ON : EM offload to Celeritas (implies G4FLUKA_LEAN)")
    set(G4FLUKA_LEAN ON CACHE BOOL "Compile out diagnostic tallies (timing benchmark)" FORCE)
    find_package(Celeritas 0.7 REQUIRED)
    add_definitions(-DG4FLUKA_CELERITAS -DG4FLUKA_BOUNDARY_SD)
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

add_executable(g4fluka g4fluka.cc ${SOURCES})
target_link_libraries(g4fluka ${Geant4_LIBRARIES})
if(G4FLUKA_CELERITAS)
    # celeritas_target_link_libraries handles CUDA device linking when
    # Celeritas was built with CUDA; plain linking otherwise
    if(COMMAND celeritas_target_link_libraries)
        celeritas_target_link_libraries(g4fluka Celeritas::G4)
    else()
        target_link_libraries(g4fluka Celeritas::G4)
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
