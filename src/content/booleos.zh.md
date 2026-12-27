BooleOS 是一个实验性的 32 位 x86 操作系统，用 C99 和 NASM 汇编从零编写。底层没有 Linux 或 BSD，也没有 libc。它通过 GRUB 启动（Multiboot2，支持 BIOS 和 UEFI），在 ring 3 中运行用户程序，每个程序有自己的地址空间，并且有自己的调度器、文件系统、驱动程序和网络栈。

它的每一行代码都由 Claude Code 编写。维护者通过路线图确定方向；AI 实现每个阶段，用自动化测试框架在 QEMU 中测试，编写文档并发布版本。贡献也遵循同样的规则：拉取请求必须由 AI 生成，并附上说明这一点的共同作者尾注（[CONTRIBUTING.md](https://github.com/BooleSystems/BooleOS/blob/stable/CONTRIBUTING.md)）。

1.0 的目标是运行 DOOM。
