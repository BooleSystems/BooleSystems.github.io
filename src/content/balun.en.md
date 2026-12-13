Balun runs programs built for BooleOS on Linux and Windows, with macOS and Android planned for later. It loads the BooleOS program into an ordinary process of the host and answers its system calls itself, with the host's files, pipes and terminal, so the program runs in a terminal without booting BooleOS in a virtual machine. Programs that draw, such as the Raster desktop, get a window.

It started in December 2026 as a testing tool for BooleOS. Its tests build the BooleOS user programs and run them under Balun on every push and once a day, so a change on either side that breaks the other shows up quickly. The code is split in two: the BooleOS side, which is the same everywhere, and a host layer for each system it runs on, Linux and Windows so far.

Like BooleOS, it is written by Claude Code. The name comes from electronics: a balun is the small transformer that connects a balanced line to an unbalanced one, two sides that carry the same signal in different ways.
