/**
 * @file wrapper_lib.c
 * @brief Wrapper library to work around -fPIC issue
 * 
 * This creates a shared library that links the static libraries,
 * which can then be linked into the Python extension.
 * 
 * This is a workaround when we can't rebuild TuyaOpen with -fPIC.
 */

/* Force reference to symbols from static libraries */
/* This forces the linker to include the symbols even without -fPIC */

void __attribute__((used)) force_link_tuyaapp(void) {
    /* Reference symbols that might be problematic */
    extern void sg_ai_audio;  /* This symbol causes the -fPIC error */
    (void)sg_ai_audio;
}

