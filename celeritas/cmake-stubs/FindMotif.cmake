# Stub FindMotif for building against the LCG_110a Geant4 11.4.2 on EL9.
# That Geant4 was built with the Motif UI (Geant4Config.cmake does an
# unconditional find_dependency(Motif)), but LCG ships Motif only for macOS
# and neither the OSPool EL9 image nor the login node has libXm. Nothing
# Celeritas or g4fluka links needs Motif except G4interfaces (celer-g4).
# Motif::Xm is defined as an empty interface target so configuration
# succeeds; anything that really links Xm symbols fails loudly at link or
# load time (libXm.so.4 not found) rather than silently.
set(Motif_FOUND TRUE)
set(MOTIF_FOUND TRUE)
set(MOTIF_INCLUDE_DIR "")
set(MOTIF_LIBRARIES "")
if(NOT TARGET Motif::Xm)
  add_library(Motif::Xm INTERFACE IMPORTED)
endif()
