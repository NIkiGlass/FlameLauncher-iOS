// Stand-in for libterracotta.a (Online LAN), which takes a full Rust build.
// Returning 0 is the documented "could not start" result, so the Online LAN
// screen shows its normal error and everything else works.
// Use Scripts/build-terracotta.sh instead to build the real library.
#include <stdint.h>

uint16_t terracotta_ios_start(const char *data_dir) {
    (void)data_dir;
    return 0;
}
