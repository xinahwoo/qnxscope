# QNX SDP 8.0 — build for aarch64le target (Raspberry Pi 5 / QEMU)
CC = qcc
CFLAGS = -Vgcc_ntoaarch64le -O2 -Wall
robot: robot.c
	$(CC) $(CFLAGS) -o robot robot.c
