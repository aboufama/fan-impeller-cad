/* XFOIL (Debian build) traps FP exceptions and aborts in its plotting code when graphics
   are off; make the trap switch a no-op (plain IEEE arithmetic, as upstream). */
void _gfortran_set_fpe(int flags) { (void)flags; }
