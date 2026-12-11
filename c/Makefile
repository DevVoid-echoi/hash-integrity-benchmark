# Build: make -C c      (tạo c/crc32bench)
CC ?= cc
CFLAGS = -O2 -Wall -Wextra
ARCH := $(shell uname -m)
ifeq ($(ARCH),arm64)
  CFLAGS += -march=armv8-a+crc
endif
ifeq ($(ARCH),aarch64)
  CFLAGS += -march=armv8-a+crc
endif

crc32bench: crc32bench.c
	$(CC) $(CFLAGS) -o $@ $< -lm

clean:
	rm -f crc32bench