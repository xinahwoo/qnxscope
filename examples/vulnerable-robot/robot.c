/* Deliberately flawed QNX robot controller — QNXScope demo input. */
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <pthread.h>
#include <sys/neutrino.h>

static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;

static void *control_loop(void *arg)
{
    int coid = *(int *)arg;
    while (1) {
        double *sample = malloc(sizeof(double) * 64);   /* heap in RT loop */
        printf("tick\n");                                /* blocking console I/O */
        MsgSend(coid, sample, sizeof(double) * 64, NULL, 0); /* no timeout */
        free(sample);
        usleep(10000);                                   /* drifting period */
    }
    return NULL;
}

int main(void)
{
    int coid = ConnectAttach(0, 0, 1, 0, 0);
    pthread_t t;
    pthread_create(&t, NULL, control_loop, &coid);       /* no RT priority */
    pthread_join(t, NULL);
    return 0;
}
