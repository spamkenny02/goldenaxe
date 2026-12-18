# V332 French game-over correction

The candidate builds on the verified merchant-price correction. The French
death menu widens from 11 to 13 tile columns, retaining its six rows and
center position. It displays FIN DU JEU, CONTINUER and FIN. Both choices use
the original cursor positions and event loop. English and Spanish continue
through the original rendering function. Existing normal-font letter glyphs
are reused in the French-only death-menu font.

The overlay is compiled from source against the exact merchant-corrected ROM,
with instruction, font, reserved-space, and unchanged SRAM-header assertions.
Build output: `validation/gameover-fix-build/candidate.bin`. The workflow
rebuilds the V332 reference, builds both fixes, runs merchant tests against the
combined candidate, and runs death-menu tests in PAL and NTSC. Fixture ROMs
invoke the native UI routines directly rather than reaching them through a
normal playthrough; no hardware certification is implied.
