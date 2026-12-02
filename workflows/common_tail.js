
// ---------------- shared addenda (wide run) ----------------
const SHARED = `

## Addendum (overrides the briefing where they differ)
- The machine's 4 CPU cores are now shared with up to TEN other agents working in parallel (not one). Prefix heavy numpy/scipy/OpenCV commands with OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 (and call cv2.setNumThreads(1)), do not use process pools larger than 2, and keep any single computation under about 2 minutes: prefer smarter algorithms over brute force.
- Other agents read and write neighbouring directories at the same time. When you replace a file that others may read, write it under a temporary name and os.replace() it; never leave half-written JSON behind. Touch only what your task assigns to you.
- Photos 01, 02 and 05 metrology (work/scene01, scene02, scene05) and the video views (work/video) are complete. Adversarial verification of the three scene directories is running RIGHT NOW in parallel: verifiers may replace masks, contours and hub.json (originals kept as NAME.orig) and write verify_report.json when done. If your task reads those directories: load the data fresh inside your scripts (do not copy it), and before you finalise, check whether verify_report.json has appeared or the files' modification times changed; if so re-run your final computation on the updated data and say so in your report.
`
