/* zdl.exe: yanındaki PyPy ile ZDL'yi başlatır. Argümanlar olduğu gibi iletilir.
   Derleme: gcc -O2 -municode -s -DRUNTIME=L\"pypy.exe\" launcher.c -o zdl.exe */
#include <windows.h>
#include <stdio.h>
#include <wchar.h>

#define SIZE 32768

static const wchar_t *skip_program_name(const wchar_t *p) {
    if (*p == L'"') {
        for (p++; *p && *p != L'"'; p++) {}
        if (*p) p++;
    } else {
        while (*p && *p != L' ' && *p != L'\t') p++;
    }
    return p;
}

int wmain(void) {
    static wchar_t dir[SIZE], command[SIZE];
    DWORD length = GetModuleFileNameW(NULL, dir, SIZE);
    if (length == 0 || length == SIZE) return 1;
    *wcsrchr(dir, L'\\') = 0;
    int written = _snwprintf(command, SIZE - 1,
        L"\"%ls\\runtime\\%ls\" -B -E -s \"%ls\\app\\main.py\"%ls",
        dir, RUNTIME, dir, skip_program_name(GetCommandLineW()));
    if (written < 0) {
        fputs("zdl: komut satiri cok uzun\n", stderr);
        return 1;
    }
    STARTUPINFOW startup = { sizeof startup };
    PROCESS_INFORMATION process;
    SetConsoleCtrlHandler(NULL, FALSE);
    if (!CreateProcessW(NULL, command, NULL, NULL, TRUE, 0, NULL, NULL, &startup, &process)) {
        fprintf(stderr, "zdl: baslatilamadi (hata %lu)\n", GetLastError());
        return 1;
    }
    SetConsoleCtrlHandler(NULL, TRUE); /* Ctrl+C'yi ZDL programi karsilar */
    WaitForSingleObject(process.hProcess, INFINITE);
    DWORD code = 1;
    GetExitCodeProcess(process.hProcess, &code);
    return (int)code;
}
