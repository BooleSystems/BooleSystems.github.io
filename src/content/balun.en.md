Balun runs programs built for BooleOS on a Linux machine. It loads the BooleOS program into an ordinary Linux process and answers its system calls itself, with the files, pipes and terminal of the Linux side, so the program runs in a terminal without booting BooleOS in a virtual machine.

It started in December 2026 as a testing tool for BooleOS. Its tests build the BooleOS user programs from BooleOS's nightly branch and run them under Balun on every push and once a day, so a change on either side that breaks the other shows up quickly. The code is split in two: the BooleOS side, which is the same everywhere, and a host layer, which is Linux for now.

Like BooleOS, it is written by Claude Code. The name comes from electronics: a balun is the small transformer that connects a balanced line to an unbalanced one, two sides that carry the same signal in different ways.
