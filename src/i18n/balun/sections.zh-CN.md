<!-- translation-source-sha256: c2d9d11213bc360c -->
## 状态

Balun 0.6.0 实现了 BooleOS 0.34 ABI 的所有系统调用，并在 Linux 和 Windows 上针对 BooleOS 0.34.0 进行了测试。文本模式的程序可以工作：`hello`、`init`、`cat`、`forktest` 和 shell（`ls`、`cd`、`mkdir`、`cat`、`run`、`ps`、`lspci`、管道、后台程序）。BooleOS 的桌面 Raster 也可以工作，它显示在窗口中，支持键盘和鼠标。BooleOS 的 selftest 所运行的 50 项检查全部通过，BooleOS 保存在 `tools/compat` 中的二进制兼容性程序（为 0.27 至 0.34 构建的程序）也全部通过。除第一个程序外，其他程序崩溃时只会结束该程序，与 BooleOS 0.30 相同。程序启动时带有 `argc`、`argv` 和空的 `envp`，寄存器是干净的，浮点状态也是全新的；`seek` 可以移动文件的读写位置，与 BooleOS 0.31 相同。安装程序的磁盘调用（0.32）会把 Balun 的磁盘看作一个 32 MB 的 FAT16 ATA 磁盘，其卷始终处于挂载状态，所以原始扇区访问和格式化会被拒绝，就像 BooleOS 拒绝对已挂载的磁盘执行这些操作一样，`install` 也会说明这一点；Balun 从不写入原始扇区。

| Balun | BooleOS ABI | 测试所用版本 |
|-------|-------------|--------------|
| 0.1.0 | 0.28        | BooleOS 0.28.0-nightly |
| 0.1.1 | 0.28        | BooleOS 0.28.0（稳定版） |
| 0.2.0 | 0.29        | BooleOS 0.29.0（稳定版） |
| 0.3.0 | 0.31        | BooleOS 0.31.0（稳定版），Linux 和 Windows |
| 0.4.0 | 0.32        | BooleOS 0.32.0（稳定版），Linux 和 Windows |
| 0.5.0 | 0.32        | BooleOS 0.32.0（稳定版），Linux 和 Windows |
| 0.5.1 | 0.32        | BooleOS 0.32.0（稳定版），Linux 和 Windows |
| 0.5.2 | 0.32        | BooleOS 0.33.0，Linux 和 Windows |
| 0.6.0 | 0.34        | BooleOS 0.34.0（稳定版），Linux 和 Windows |

每个 Balun 版本都以最新的 BooleOS 版本（BooleOS 的 `stable` 分支）为目标。每当 BooleOS 有新的稳定版，Balun 的 CI 都会针对它运行；只有当该 BooleOS 版本带来 Balun 必须支持的内容（新的 ABI、新增或改变的系统调用）时，才会发布新的 Balun 版本。对 BooleOS 的 `nightly` 只做观察，用来提前了解下一个版本会改变什么。具体步骤见 [CONTRIBUTING.md](CONTRIBUTING.md)。

自 0.28 以来构建的每个 BooleOS 程序都带有 ABI 注记。`balun --info PROGRAM` 会打印程序构建时所针对的 ABI。如果程序针对的 ABI 比 Balun 的新，会被拒绝（退出码 126）；如果针对较旧的 ABI，或完全没有注记（在 0.28 之前构建），则会带警告运行。

## 与 BooleOS 的区别

- `pageref` 的结果与 BooleOS 一致：Balun 为每个客户程序页面统计 `fork()` 之后有多少进程共享它，对共享页面的第一次写入会让写入方得到自己的副本（复制由 Linux 完成）。有一点不同：用 `read` 读入缓冲区时，读取方会一次得到整个缓冲区的副本，而 BooleOS 只复制它写入的页面。
- PCI 显示的是测试 BooleOS 所用机器的总线（QEMU 默认的 `pc` 机器：440FX 主桥、PIIX3 ISA 和 IDE、PIIX4 ACPI、VGA），不包括网卡，也没有 BAR。这些设备只有名称：不能对它们进行任何操作。
- 没有 USB 设备和网络设备。由于没有网卡，`icmp_echo` 返回 -ENODEV，`ping` 返回 -1，与没有网卡的 BooleOS 机器相同。
- 帧缓冲始终是 1024x768、32 位。窗口以这个尺寸打开，屏幕放不下时会小一些，并且始终保持 4:3 的比例：调整大小后会恢复这个比例，因此画面会填满窗口，没有黑边（最大化或全屏的窗口仍可能有黑边）。鼠标就是窗口的指针：移动以相对位移的形式传给程序；每当有程序接管屏幕时，Balun 会先把程序的指针移到左上角，再移到窗口指针所在的位置。在窗口上只显示程序自己的指针（Raster 会绘制一个）：宿主系统的光标在那里是隐藏的。
- 第一个程序崩溃会结束会话（在 BooleOS 上，第一个程序就是启动时的 shell）；其他任何程序崩溃时，会打印 BooleOS 的 `[FAULT] stopped` 行，并且只结束该程序。
- `clock(MONOTONIC)` 从 Balun 会话开始时计时，以 10 ms 为一个 tick，与 `uptime` 相同；`clock(REALTIME)` 返回 -ENODEV，与 BooleOS 0.29 相同。
- 失败的调用返回与 BooleOS 相同的负数错误码（`-ENOENT`、`-EBADF`、`-EFAULT` 等；见 `kernel/nos_errno.h`），未知的调用编号返回 -ENOSYS。
- `meminfo` 以及 `ps` 的 RUNS 和 ESP 列是近似值：BooleOS 从自己的内存管理器和调度器得到的数值在 Linux 上并不存在。
- 程序的运行速度取决于宿主系统，因此任何围绕定时器空转的程序（`spintest`）都比在 QEMU 中快得多。
