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

# Headers
include_directories(${PROJECT_SOURCE_DIR}/include)
if(G4_USE_FLUKA)
    include_directories(${FLUKAInterface_INCLUDE_DIR})
endif()

# Sources
file(GLOB SOURCES ${PROJECT_SOURCE_DIR}/src/*.cc)

add_executable(g4fluka g4fluka.cc ${SOURCES})
target_link_libraries(g4fluka ${Geant4_LIBRARIES})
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
