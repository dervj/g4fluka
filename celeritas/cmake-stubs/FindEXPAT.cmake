# Stub FindEXPAT for the LCG_110a Geant4 11.4.2 on EL9: that Geant4 links the
# system libexpat.so.1 (EL9 expat 2.5.0, present in the OSPool image), but the
# image has no expat-devel headers, so CMake's FindEXPAT fails. Nothing built
# here includes expat.h; only the library is needed (via G4persistency).
set(EXPAT_FOUND TRUE)
set(EXPAT_VERSION_STRING "2.5.0")
set(EXPAT_LIBRARY /usr/lib64/libexpat.so.1)
set(EXPAT_LIBRARIES ${EXPAT_LIBRARY})
set(EXPAT_INCLUDE_DIR "")
set(EXPAT_INCLUDE_DIRS "")
if(NOT TARGET EXPAT::EXPAT)
  add_library(EXPAT::EXPAT UNKNOWN IMPORTED)
  set_target_properties(EXPAT::EXPAT PROPERTIES
    IMPORTED_LINK_INTERFACE_LANGUAGES "C"
    IMPORTED_LOCATION "${EXPAT_LIBRARY}")
endif()
