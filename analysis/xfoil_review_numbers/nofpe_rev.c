/* reviewer's own shim: make libgfortran's FP-trap switch a no-op */
void _gfortran_set_fpe(int f) { (void)f; }
void _gfortran_set_fpe_ (int f) { (void)f; }
