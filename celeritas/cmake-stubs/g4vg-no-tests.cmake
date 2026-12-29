# Injected at project(G4VG) via CMAKE_PROJECT_G4VG_INCLUDE: skip G4VG's own
# unit tests (they want the legacy GTest::GTest target, absent with the
# builtin GTest). Celeritas's tests, including its G4VG-based ones, still build.
set(G4VG_BUILD_TESTS OFF)
