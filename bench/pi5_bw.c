#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <time.h>
#include <pthread.h>
#include <arm_neon.h>

static double now_s(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return ts.tv_sec + ts.tv_nsec * 1e-9;
}

typedef struct {
    const uint8_t *buf;
    size_t len;
    uint64_t sink;
} Arg;

static void *worker(void *p) {
    Arg *a = (Arg*)p;
    const uint8_t *ptr = a->buf;
    size_t n = a->len;
    uint64x2_t acc0 = vdupq_n_u64(0), acc1 = vdupq_n_u64(0), acc2 = vdupq_n_u64(0), acc3 = vdupq_n_u64(0);
    for (int r = 0; r < 6; r++) {
        for (size_t i = 0; i < n; i += 64) {
            acc0 = vaddq_u64(acc0, vld1q_u64((const uint64_t*)(ptr + i)));
            acc1 = vaddq_u64(acc1, vld1q_u64((const uint64_t*)(ptr + i + 16)));
            acc2 = vaddq_u64(acc2, vld1q_u64((const uint64_t*)(ptr + i + 32)));
            acc3 = vaddq_u64(acc3, vld1q_u64((const uint64_t*)(ptr + i + 48)));
        }
    }
    acc0 = vaddq_u64(vaddq_u64(acc0, acc1), vaddq_u64(acc2, acc3));
    a->sink = vgetq_lane_u64(acc0, 0) + vgetq_lane_u64(acc0, 1);
    return NULL;
}

int main(void) {
    size_t total = 256ULL * 1024 * 1024;
    uint8_t *buf = aligned_alloc(16384, total);
    memset(buf, 1, total);
    for (int nt = 1; nt <= 4; nt++) {
        pthread_t th[4]; Arg args[4];
        size_t chunk = (total / nt) & ~63ULL;
        double t0 = now_s();
        for (int i = 0; i < nt; i++) {
            args[i].buf = buf + i * chunk;
            args[i].len = chunk;
            pthread_create(&th[i], NULL, worker, &args[i]);
        }
        uint64_t s = 0;
        for (int i = 0; i < nt; i++) { pthread_join(th[i], NULL); s += args[i].sink; }
        double dt = now_s() - t0;
        double gbs = (double)(chunk * nt * 6ULL) / dt / 1e9;
        printf("READ %dT: %.2f GB/s (%.3fs, sink=%llu)\n", nt, gbs, dt, (unsigned long long)(s & 0xff));
    }
    free(buf);
    return 0;
}
