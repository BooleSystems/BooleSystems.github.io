BooleOS is an experimental 32-bit x86 operating system written from scratch in C99 and NASM assembly. There is no Linux or BSD underneath and no libc. It boots through GRUB (Multiboot2, BIOS and UEFI), runs user programs in ring 3 with their own address spaces, and has its own scheduler, filesystem, drivers and network stack.

Every line of it is written by Claude Code. The maintainer sets the direction through the roadmap; the AI implements each phase, tests it in QEMU with an automated harness, writes the docs and cuts the release. Contributions follow the same rule: pull requests must be AI-generated and carry a co-author trailer that says so ([CONTRIBUTING.md](https://github.com/BooleSystems/BooleOS/blob/stable/CONTRIBUTING.md)).

The goal for 1.0 is to run DOOM.
