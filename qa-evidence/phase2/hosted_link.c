/* Test-only legacy process. Build without a longPathAware application manifest.
   The Python fixture supplies only two disposable paths, in os.link order. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdio.h>

int wmain(int argc, wchar_t **argv) {
    if (argc != 3) return 2;
    if (!CreateHardLinkW(argv[2], argv[1], NULL)) {
        DWORD error = GetLastError();
        printf("%lu\n", (unsigned long)error);
        return 1;
    }
    return 0;
}
