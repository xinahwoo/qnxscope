/* Same controller, QNXScope-clean: timeouts, pools, slog2, absolute timing. */
#include <pthread.h>
#include <sched.h>
#include <time.h>
#include <sys/neutrino.h>
#include <sys/slog2.h>

static double pool[64];                 /* pre-allocated, no heap in loop */
static slog2_buffer_t logbuf;

static void *control_loop(void *arg)
{
    int coid = *(int *)arg;
    struct timespec next;
    clock_gettime(CLOCK_MONOTONIC, &next);
    for (;;) {
        next.tv_nsec += 10000000L;      /* 10 ms period */
        if (next.tv_nsec >= 1000000000L) { next.tv_nsec -= 1000000000L; next.tv_sec++; }
        clock_nanosleep(CLOCK_MONOTONIC, TIMER_ABSTIME, &next, NULL);
        slog2f(logbuf, 0, SLOG2_INFO, "tick");
        TimerTimeout(CLOCK_MONOTONIC, _NTO_TIMEOUT_SEND | _NTO_TIMEOUT_REPLY,
                     NULL, &(uint64_t){5000000}, NULL);  /* 5 ms IPC budget */
        MsgSend(coid, pool, sizeof(pool), NULL, 0);
    }
    return NULL;
}

int main(void)
{
    pthread_mutexattr_t mattr;
    pthread_mutexattr_init(&mattr);
    pthread_mutexattr_setprotocol(&mattr, PTHREAD_PRIO_INHERIT);
    pthread_mutex_t lock;
    pthread_mutex_init(&lock, &mattr);

    int coid = ConnectAttach(0, 0, 1, 0, 0);
    pthread_attr_t attr;
    pthread_attr_init(&attr);
    pthread_attr_setinheritsched(&attr, PTHREAD_EXPLICIT_SCHED);
    pthread_attr_setschedpolicy(&attr, SCHED_FIFO);
    struct sched_param sp = { .sched_priority = 20 };
    pthread_attr_setschedparam(&attr, &sp);
    pthread_t t;
    pthread_create(&t, &attr, control_loop, &coid);
    pthread_join(t, NULL);
    return 0;
}
