# Corrections and deviations, dated

Every departure from `PREREGISTRATION.md`, with its reason and its effect. None of them changes a
hypothesis, a level, a statistic or a decision rule. All were made before or during the run and none
was made after seeing a displacement.

1. **Ridge alpha selection.** In the registered script the alpha was chosen by scoring each candidate
   on a validation matrix standardised with the validation set's own statistics. That is a
   validation-time leak in the selection step. It was corrected to a pipeline fitted on the training
   block, and every cell, including the refit base, was then run with the corrected script. No cell
   had been scored when this was corrected.

2. **Cell identifiers.** The script named the two vintage cells `V1p` and `V2p`; the registration
   names them V1 and V2. The script now uses the registered names. No content changed.

3. **A refit of the base protocol.** The seven information cells are refitted with this repository's
   code, while the base cell is scored from the benchmark's saved predictions. Comparing the two
   would confound the information change with an implementation change, so the base protocol was
   also refitted (cell B0R) and compared with the archive's base ranking. It reproduces it exactly:
   zero of fifteen pairs differ in either ranking. The implementation floor is therefore zero and
   the information cells' displacement is attributable to the information change alone. B0R is not a
   grid cell and enters no hypothesis.

4. **Output path.** The script wrote refits to an absolute scratch path; it now writes to `cells/`
   beside the script.

5. **Two missing weather runs.** The provider returns HTTP 400 for the 00Z and 12Z runs of
   2024-03-12 and 2024-03-13, which do not exist. Cells that read a run two or three days before
   delivery (G3, V2, GV3) therefore train from 2024-03-17 rather than 2024-03-15: two delivery days
   out of two hundred in the short training window, one per cent, and only in those three cells.

6. **Calendar quarters.** The block's delivery days span four calendar quarters of at least 2,000
   hours plus a 25-day October tail. The four quarter cells use the four full quarters; the tail is
   covered by the 30-day windows instead.
