#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <unistd.h>
#include <sys/syscall.h>
#include <sys/ioctl.h>
#include <sys/wait.h>
#include <linux/perf_event.h>

static long perf_open(struct perf_event_attr *hw, pid_t pid, int cpu, int grp, unsigned long flags) {
    return syscall(__NR_perf_event_open, hw, pid, cpu, grp, flags);
}

typedef struct { const char *name; uint32_t type; uint64_t config; } Ev;
// ARMv8 PMUv3 standard event IDs for Cortex-A76
static const Ev EVS[] = {
    {"cycles",        PERF_TYPE_RAW, 0x0011},
    {"instructions",  PERF_TYPE_RAW, 0x0008},
    {"l1d_refill",    PERF_TYPE_RAW, 0x0003},
    {"l2d_refill",    PERF_TYPE_RAW, 0x0017},
    {"l3d_refill",    PERF_TYPE_RAW, 0x002A},
    {"l1d_tlb_refill",PERF_TYPE_RAW, 0x0005},
    {"dtlb_walk",     PERF_TYPE_RAW, 0x0034},
    {"itlb_walk",     PERF_TYPE_RAW, 0x0035},
    {"stall_front",   PERF_TYPE_RAW, 0x0023},
    {"stall_back",    PERF_TYPE_RAW, 0x0024},
    {"br_mis_pred",   PERF_TYPE_RAW, 0x0010},
    {"bus_access",    PERF_TYPE_RAW, 0x0019},
};

int main(int argc, char **argv) {
    if (argc < 2) { fprintf(stderr, "Usage: %s <cmd...>\n", argv[0]); return 1; }
    int n = sizeof(EVS) / sizeof(EVS[0]);
    int fds[16];
    for (int i = 0; i < n; i++) {
        struct perf_event_attr pe;
        memset(&pe, 0, sizeof(pe));
        pe.type = EVS[i].type;
        pe.size = sizeof(pe);
        pe.config = EVS[i].config;
        pe.disabled = 1;
        pe.inherit = 1;
        pe.enable_on_exec = 1;
        pe.exclude_kernel = 0;
        pe.exclude_hv = 1;
        fds[i] = perf_open(&pe, 0, -1, -1, 0);
    }
    pid_t pid = fork();
    if (pid == 0) {
        execvp(argv[1], &argv[1]);
        perror("execvp"); _exit(127);
    }
    int status = 0;
    waitpid(pid, &status, 0);
    uint64_t vals[16] = {0};
    fprintf(stderr, "\n=== CORTEX-A76 HARDWARE PMU PROFILE ===\n");
    for (int i = 0; i < n; i++) {
        if (fds[i] >= 0) {
            struct { uint64_t val, ena, run; } d = {0};
            // read single value
            read(fds[i], &vals[i], sizeof(uint64_t));
            close(fds[i]);
            fprintf(stderr, "  %-16s : %14llu\n", EVS[i].name, (unsigned long long)vals[i]);
        } else {
            fprintf(stderr, "  %-16s : (unavailable)\n", EVS[i].name);
        }
    }
    if (vals[0] > 0) {
        fprintf(stderr, "  IPC              : %.3f\n", (double)vals[1] / (double)vals[0]);
        fprintf(stderr, "  Stall Front %%    : %.1f%%\n", 100.0 * vals[8] / vals[0]);
        fprintf(stderr, "  Stall Back  %%    : %.1f%%\n", 100.0 * vals[9] / vals[0]);
        fprintf(stderr, "  DTLB walk / 1K i : %.3f\n", 1000.0 * vals[6] / (vals[1] ? vals[1] : 1));
        fprintf(stderr, "  L3 refill / 1K i : %.3f\n", 1000.0 * vals[4] / (vals[1] ? vals[1] : 1));
    }
    return WIFEXITED(status) ? WEXITSTATUS(status) : 1;
}
