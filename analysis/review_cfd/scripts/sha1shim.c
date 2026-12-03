/* Work-around for the Ubuntu 24.04 openfoam 1912 package: Foam::dictionary::digest() aborts with
 *   FOAM FATAL IO ERROR: error in IOstream "sha1" for operation operator<<(Ostream&, const word&)
 * as soon as controlDict contains any function object (the SHA1 output stream of this build is broken
 * with the installed libstdc++).  The digest is only used to detect edited function-object dictionaries
 * at run time, so a constant digest is harmless.  Interposed with LD_PRELOAD:
 *   gcc -shared -fPIC -O2 -o libsha1shim.so sha1shim.c
 *   LD_PRELOAD=/path/libsha1shim.so simpleFoam ...
 * Itanium ABI: SHA1Digest (20 bytes) is returned through a hidden pointer, 'this' is the second argument. */
#include <string.h>
void *_ZNK4Foam10dictionary6digestEv(void *ret, const void *self)
{
    (void)self;
    memset(ret, 0x5a, 20);
    return ret;
}
