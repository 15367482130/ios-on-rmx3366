# RMX3366（真我大师探索版）HackiOS 持久化 / Wi-Fi / 蓝牙 / 时间 —— 完整交接文档

> 生成时间：2026-12-30 13:25 GMT+8
> 目标设备：realme GT 大师探索版 RMX3366（SM8250 / kona，骁龙 870，Adreno 650，QCA6390 Wi-Fi/BT）
> 工作区：`C:/Users/79908/WorkBuddy/2026-12-29-11-11-21`
> 项目历史原文：`ios-on-rmx3366/docs/HISTORY.md`（§1–§78，含早前所有轮次）；上游参考：`work/upstream/`

---

## 1. 当前状态（已真机确认）

| 功能 | 状态 | 证据 |
|---|---|---|
| iOS 启动到桌面、触控正常 | ✅ | 官方 `itn-exp.bin` 内核自带 S6SY792 正确坐标解析（16 位小端、8640×19200、ldoc11 3008mV） |
| UFS `darwin` 分区持久化 `/private/var` | ✅ 双轮验证 | `var_store` 从 UFS 恢复 6469 目录 / 2615 文件 / 180MB，继续写 generation 33；UFS 写入 230 次 / 908MB、0 refused |
| Wi-Fi（QCA6390） | ✅ 用户确认已连上 | `wifi: THE RADIO IS UP, 2.0 s`；扫到 5 个 AP |
| 蓝牙（QCA6390） | ✅ 用户确认可打开、可搜设备 | `bt: THE CONTROLLER IS UP (QCA6390 SoC 0x400a0200, patch 0xd2b)` |
| 系统时间 | ✅ 用户确认正常 | 日志 0 条 `1970-01-01`、6602 条 `2026-12-30 13:2x` |
| 常驻运行不自动退出 | ✅ | cmdline 无 `loader_return_after`，`getvar:result` = `OKAYrunning` |
| GPU / Metal 原生合成 | ❌ 未做 | 当前 `gpu=1 gl=1` 走 Mesa freedreno 软件 GL；见 §10 |

**一句话**：持久化、Wi-Fi、蓝牙、时间互相不冲突；之前「必须关 Wi-Fi」「必须关蓝牙」「时间总错」全部是人为精简参数 + 官方 loader 缺少时钟回退造成的，不是硬件或驱动互斥。

---

## 2. 设备与启动链事实（先记住这些，别走回头路）

- 单槽 `boot` + `recovery`。loader 走 **recovery 分区**（`fastboot boot` 被 ABL 拦截，无效），每次启动经 `fastboot reboot recovery` 或 ABL Fastboot 刷 `recovery`。
- USB PID：`0xD00D` = ABL Fastboot（`getvar:product` → `OKAYkona`）；`0x4EE0` = xnuloader（`OKAYxnuloader`）。
- carved GPT：`darwin` first LBA `25374720`、last `30617594`、`5242875` blocks、4KB block、APFS type GUID `ef57347c-0000-11aa-aa11-00306543ecac`、unique GUID `fd6854ad-24aa-4fc3-94fe-290116858d68`。写保护起点 `BLOCK_WRITE_FIRST = 2042368`，`var_store` 双槽位于 `darwin` 内 `2097152..3145727`。
- 内核 cmdline 总长硬上限：`BOOT_LINE_LENGTH = 608`，loader 会加约 50B 前缀（`debug=0x8 rd=md0 ufs_shared_pa=...`），故 payload cmdline 宜 ≤480 字符。
- **绝对不要刷回官方 loader**（`baseline/ios-on-rmx3366-exp-v1/loader-logfix.img`）：它没有修复过的 `UFSDxe`，刷回去就没有 UFS 分区表和持久化。

---

## 3. 最终交付产物（全部在 `work/`，SHA 为前 16 位）

| 文件 | 大小 | SHA256[:16] | 作用 |
|---|---:|---|---|
| `loader-ufs15.img` | 1,839,104 | `f8987c10a4187cdb` | **已刷在手机 recovery 分区**。`XNUP`/`loader.efi` 与官方逐字节一致，仅内层 LZMA DXE FV 注入并修补 alioth `UFSDxe` |
| `itn-final-epoch.bin` | 44,175,984 | 每次刷新变化 | **当前正在运行的 payload**：`itn-final-persist.bin` + 当前 `epoch=`；由一键脚本每次现生成 |
| `itn-final-persist.bin` | 44,175,968 | `787945fd56e2ce32` | 正式常驻模板 payload（官方 kernel + `rd_wifi.apfs` + 349B cmdline，无 `loader_return_after`、无 `epoch`） |
| `rd_wifi.apfs` | 26,894,336 | `69177ca7881ac7ff` | ramdisk：`rd_fixed.apfs` 解包树仅新增 `fw/mac`，490 files / 24 dirs / 1 link |
| `rd_fixed.apfs` | 26,886,144 | `00f07c5deb0c68f0` | 修好 `/bin/var_store` sysctl 拼写的 ramdisk（不含 `fw/mac`） |
| `fw-mac-local.txt` | 19 | `21e99650770b87df` | 本地管理单播 MAC `02:07:cf:0a:7f:4c`（非出厂 MAC，不冒充） |
| `persistent_ios.py` | 5,109 | `61fa43f887433e47` | **一键复入脚本**（自动刷新 epoch + 刷 recovery + 全量 pyusb 刷入 + 抓日志） |
| `inject_epoch.py` | 1,698 | `be8ecdc33a2fa126` | 以主机当前时间重建 `itn-final-epoch.bin` |
| `flash_recovery_usb.py` | 839 | `e1e2f90d583dc699` | pyusb 64KiB 分块刷 `recovery`（绕开 Windows fastboot.exe 超时） |
| `baseline/ios-on-rmx3366-exp-v1/fb_libusb.py` | 18,002 | — | 核心 USB 通信脚本；已修 `read_stream()` 排掉 upload 尾部 `OKAY` |
| `baseline/system.apfs.001` + `.002` | 2,734,755,840 | — | 系统卷（脚本用 `baseline/system.apfs` 自动识别分卷） |

回退/中间产物：`itn-varfixed2.bin`（`wifi=0 bt=0`，SHA `74f75553fcf94ff1`）、`itn-wifi-bt-persist.bin`（带 `loader_return_after=120` 的测试版）、`build_v15.py` / `verify_v15.py` / `test_ufsv15_live.py`（loader 构建与验证）、`build_fixed_varstore.sh`、`build_wifi_ramdisk.sh`、`mk_wifi_persist_payload.py`、`mk_wifi_bt_payload.py`、`mk_final_payload.py`、`verify_wifi_ramdisk.py`、`verify_wifi_payload.py`、`handoff_inventory.py`。

**当前最终 cmdline（366B，`itn-final-epoch.bin`）**：
```
epoch=<当前unix秒> sb_delay=8 bootcpu=4 cpus=8 cs_enforcement_disable=1 board=instantnoodle
board_gpu_zap=0x8e21a000 gpu=1 gl=1 adsp=1 adsp_mem=0x91b00000 sound=4
buttons_volup_vin=1 buttons_voldown_pullup=1
wifi=1 wifi_bdf_native=1 wifi_rails=smpa6:950,smpa4:1800,smpa5:1900,smpc8:1350
bt=1 bt_ldo=ldoa16 bt_ldo_mv=3024
ufs=2 ufs_write=1 var_store=1 var_save_every=25 syssleep=0
```
（实际为单行 377B；无 `loader_return_after`；`epoch=` 由脚本每次现填。`syssleep=0` 必须保留，见 §6 最后一条。）

---

## 4. 日常操作与复现

### 一键重进（手机在 ABL Fastboot 或干净 xnuloader 均可）
```bash
python C:/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/persistent_ios.py
```
流程：刷新 epoch → 若 `0xD00D` 则 pyusb 刷 `loader-ufs15.img` 到 `recovery` 并 `reboot-recovery` → 等 `0x4EE0` → `oem ramdisk` → 下载 2.7GB `system.apfs` + payload → `oem run` → 等 25s 抓一次实时日志并打印关键行。总耗时约 2.5 分钟。

### 只读诊断命令
```bash
python baseline/ios-on-rmx3366-exp-v1/fb_libusb.py getvar product
python baseline/ios-on-rmx3366-exp-v1/fb_libusb.py getvar result
python baseline/ios-on-rmx3366-exp-v1/fb_libusb.py log <输出路径>
```
- 抓**内核实时日志**必须在内核运行期间调 `log`；内核返回后 `oem log` 只给 loader 日志。
- 当前 loader 不支持 `oem readpart logdump`（upstream 源码有，但官方 `loader-logfix.efi` 这版没有）。
- 若从干净 4EE0 只想换 payload（不重传 2.7GB）：`python fb_libusb.py flash <LOADER> <SYS> <PAY>` 会跳过 boot 阶段但仍传系统卷；`fb_libusb.py run` 内部含 `oem stop`，**带 Wi-Fi 时不要用**。

### 离线重建 ramdisk 与 payload（WSL Ubuntu-24.04）
1. 解包原 `payload_rd.img`（从 `itn-exp.bin` 的 `ramdisk` 条目提取），保留 mode/权限，替换 `/bin/var_store` 为交叉编译产物：
   ```bash
   XC=/root/work/instantnoodle-xnu/xnu-deps/host/bin/xnu-clang
   CC="$XC -arch arm64 -Os -static -nostdlib -ffreestanding -fno-stack-protector -fno-builtin"
   $CC -I"$U/libmini" -Wl,-e,_start -Wl,-pagezero_size,0x100000000 -o var_store \
       "$U/src/var_store.c" mini.o start.o
   ```
2. 重建 APFS：`cd work/upstream/tools/apfs && python3 mkapfs.py -z --plain fw -o rd_fixed.apfs hackios=/root/work/rd_extract`（`build_fixed_varstore.sh` 是完整脚本）。
3. 加 `fw/mac`：`build_wifi_ramdisk.sh`，只 copy 文件进 `/root/work/rd_extract/fw/mac`（0600）再重建 → `rd_wifi.apfs`。
4. payload 是自定义 `XNUP` 容器（magic `0x50554E58` = "PUNX"，header `<II magic, size>`，条目 16B 名 + `<II len, res>` + 数据 + 16 字节对齐），条目顺序固定 `kernel` / `ramdisk` / `cmdline`。`mk_wifi_persist_payload.py` → `mk_wifi_bt_payload.py` → `mk_final_payload.py` → `inject_epoch.py` 逐层派生，均带离线断言校验（内核哈希、ramdisk 哈希、cmdline 长度与必选参数）。

---

## 5. 完整攻克时间线与技术根因

### 阶段 A：USB 通信地基
- **坑**：`fb_libusb.py` 的 `read_stream()` 读完 upload DATA 后没读 handler 末尾的 `OKAY`，导致后续命令全部错位、`USBTimeoutError`。**修**：在 `read_stream()` 末尾增加 `tail = self._read_reply(timeout=30000)` 排掉收尾 `OKAY`。
- **坑**：发送未知测试命令会收到 `OKAY` 并污染 OUT 管道 → `Pipe error`。**修**：只发已知命令。
- **坑**：父进程持有 pyusb 句柄时子进程报 `Access denied (insufficient permissions)`。**修**：纯串行子进程模式（每条命令子进程退出即释放句柄）。
- **坑**：Windows `fastboot.exe flash recovery` 会 `AdbWriteEndpointSync failed: 信号灯超时时间已到 (121)`，把 ABL 卡在半截 `download:` 状态，`clear_halt`/`set_configuration`/`libusb reset` 都无法从主机侧清除，拔插数据线也清不掉。**修**：`flash_recovery_usb.py` 改用 pyusb 64KiB 分块 + 小写 hex 下载，0.1s 完成；一旦卡死必须**长按电源强制关机 + Power+Vol Down 重进 Fastboot**。

### 阶段 B：UFS 持久化（最硬的一块）
正确路线来自上游 `work/upstream/docs/subsystems/storage.md`：**`ufs=2 ufs_native=0`**，loader CPU0 通过 UEFI `UFSDxe` 的 `BlockIo->ReadBlocks/WriteBlocks` 服务内核邮箱请求。内核原生 UFS doorbell（`UTRLDBR=1`、`ufs_native_write=1`）在 kona 上导致硬件级整机复位，已彻底排除。

- **UFSDxe 注入**：内层 DXE FV 本来有 `PartitionDxe.efi`/`DiskIoDxe.efi`/`SmemDxe.efi`，只缺 `UFSDxe`。注入 alioth `UFSDxe`（FFS GUID `0D35CD8E-97EA-4F9A-96AF-0F0D89F76567`），DEPEX 改 `PUSH gSMEM; END` = `02D0C7E5F439D2CB47AACD7F66EF76323808`。**必须保持 `XNUP`/`loader.efi` 与官方逐字节一致**，只改内层 LZMA FV，否则污染 `oem run` 与 2.7GB `flash`。
- **v5/v6 `ufs_error_log: 28b`**：`0x9d34` 的 SCSI Test Unit Ready（TUR）对 Device W-LUN `0xD0` 必然失败（Sense `70 00 02 40 ... 04 02` = Sense Key 2 NOT READY, ASC/ASCQ 04/02 INITIALIZING COMMAND REQUIRED）。v6 跳过 `0xD0` TUR 后又暴露 RPMB W-LUN `0xC4` 同样失败 → `Cannot open UFS RPMB!`、`ASSERT UFS.c +1213`。
- **v7/v8 `no partition information`**：`tbnz w20,#7` 把所有 W-LUN 跳过 TUR 时，误跳过 `0x8eb8` 中的 `0xa928`（写 `hc[0x9a] = bNumberLU`）和 `0xa328`（写 LUN 位图），LUN 循环次数为 0，BlockIo 句柄数 0。
- **v10 读出 Sense 但 BlockIo 读盘仍 NOT READY**：6 个裸 BlockIo 已发布、raw0_block_size=4096、last_block=62056447，但 `read_blocks` 报 04/02。
- **★最终根因（v15）**：过去所有跳过 W-LUN TUR 的补丁都把 `0x8eb8` 里**只对 `w20==0xd0` 调用的 `0x9e70(ctx, 1)`** 一起跳过了。`0x9e70` 构造 **START STOP UNIT（CDB `0x1B`，byte4 = `0x10` = Power Condition Active）**，是让 UFS 逻辑单元从 NOT READY 上电激活的关键。
  **v15 正解**：**恢复 `0x8f28` 原始 `cmp w20, #0xd0; b.eq #0x8f40`**（让原生 `0x9e70` 执行），仅 NOP 掉 `0x8e28`/`0x8e84` 之后 13 个 `cbnz w0, #0x8ef4` 失败跳转（`0x8f3c`~`0x9008`），使必然失败的 TUR 不中断后续上电。结果：读出 `"EFI PART"`、`A_bio_ReadBlocks_status = 0`、PartitionInfo 句柄 82 个、BlockIo 句柄 88 个。
- **诊断插桩经验**：在 UFSDxe `.diag` PE 节或 `.text/.data` 尾部零填充区插汇编，把状态写物理内存，由内核 `hk_ufs.c` 的 HKD 扫描器经 live `oem log` 回传。插桩访外部函数必须用运行时 `ImageBase + RVA` 间接跳转，不能依赖裸 PE 立即数重定位；AArch64 AAPCS `x0`–`x18` 是 caller-saved，跨调用变量必须放 `x19`–`x28`/栈（为此写了静态寄存器活性检查器 `check_liveness_and_branches`）。v12 因 `x13` 被 `ConnectController` 踩掉报 `Synchronous Exception at 0x99DE5B40`；v13 因 Python 切片 `c1[:-4]` 误删 `sub x20, x20, x12` 报 `ELR=FAR=0xA9F8`（`x20` 残留 `0xD0`，跳到 `0xD0+0xa928`）。**禁止用列表切片偷懒删代码行，必须显式重写并回读断言**。
- **v15 + 自编译内核 `oem log` USBTimeoutError**：自编译 `hk_ufs.c` 含旧实验代码，与官方 loader 邮箱运行时不匹配 → 换回官方未改动的 `itn-exp.bin` kernel，USB 与日志立刻稳定。
- **★`var_store` 预编译二进制拼写 bug**：官方 ramdisk `/bin/var_store` 写的 sysctl 是 **`kern.hakios.var_save` / `kern.hakios.var_busy`**（少 `c`），内核节点是 `kern.hackios.*` → 必然 `ENOENT`：`var_store: this kernel does not keep the data volume (No such file or directory)`。源码 `work/upstream/userland/src/var_store.c` 拼写正确，交叉编译替换 `/bin/var_store` 后打通。另：官方 `itn-exp.bin` 的 `init` 只实现 `var_store` 归档模式，不含新版 `var_data=hfs` 的 HFS+ 分支，故最终采用 `var_store=1 ufs_write=1`。
- **持久化双轮铁证**：Boot 1 `var_store: watching...` → `slot 0 generation 1` → `slot 1 generation 2, 9537 entries, 16575320 bytes` → `ufs: 19 writes into darwin, 54804480 bytes, read back the same; 0 refused` → `OKAYreturned`；Boot 2 从 UFS 恢复 `4261 directories, 812 files (15161632 bytes), 2 links back in /private/var`，继续写 generation 3。

### 阶段 C：触控
- 自编译 WSL 内核缺 S6SY792 补丁 → 用户反馈「进系统不能触控」「点击滑动坐标错」。
- 真机正确参数（HISTORY §26，原始 8 字节报文证实）：**16 位小端** `x = ev[1] | ev[2]<<8`、`y = ev[3] | ev[4]<<8`，量程 **8640×19200**（设备树 `touchpanel,panel-coords 0x21c0 0x4b00`），队列计数 `event[7] & 0x3F`，供电 `ldoc11` **3008 mV**，`hk_input.c` 需创建 `/dev/hakios-touch` 别名。照抄一加 8 的 12 位坐标会在 4096 回绕（196 次采样 51 次瞬移）。
- **最终规避**：持久化 payload 直接用官方未改动的 `itn-exp.bin` kernel，自带正确触控路径；自编译触控内核不再使用。

### 阶段 D：Wi-Fi + 蓝牙（与持久化完全不冲突）
- 硬件：RMX3366 Wi-Fi/BT = **QCA6390 over PCIe 0**，与一加 8 同型号、同拓扑，`qcom,phy-sequence` 99 组逐字节一致；`/soc/qcom,pcie@1c00000`、`wlan-en-gpio 20`、`perst-gpio 79`、`clkreq 80`、`smmu-sid-base 0x1c00`。
- **真机根因（HISTORY §25.4 / §33.6）**：内核照抄一加 8 共享轨 `smpa6/smpf2/smpa5/smpc8`，但这台板子 RPMh cmd_db **没有 `smpf2`** → `wifi: normal startup ended (5)`（EIO）→ `wifi: UNCLEAN PCIe DMA OWNERSHIP`。`rpmh_list=1` dump 出正确四轨：
  ```
  wifi_rails=smpa6:950,smpa4:1800,smpa5:1900,smpc8:1350
  ```
  当年用户已确认 WiFi 能连能用（§33.6），§64 进一步确认 WiFi+蓝牙+基带三者共存。
- **我为什么又把它弄没了**：攻 UFS 持久化时把官方 586B cmdline 精简到 273B，顺手删了 `wifi=1 wifi_bdf_native=1 wifi_rails=... bt=... modem=...` 改为 `wifi=0 bt=0`，只为排除 PCIe/SMMU/DMA 变量、避免频繁 `oem stop` 撞上保护停机。于是 Wi-Fi 没启，伴随 `wifi: 0: no fw/mac in the small image`（ramdisk 缺 `fw/mac`）。**不是持久化把 Wi-Fi 挤掉了**。
- **`UNCLEAN PCIe DMA OWNERSHIP; loader return halted, cold recovery required` 的真实含义**：出自 `hk_wifi.c:364 pci_diag_halt()`，是**运行异常结束时**（供电轨失败 / PCIe 初始化中途 `oem stop` / panic）故意不交还 loader 的保护机制，防止网卡仍在 DMA 的内存被下一轮接管。正常起量 + `loader_return_after` 自然到期时 Wi-Fi 干净下电、loader 正常返回、`var_store` 照常最终保存。
- **铁律**：QCA6390 Wi-Fi 与蓝牙共享 `wifi_rails`，**即使 `wifi=0` 也不能删这条参数**，否则蓝牙上电失败 → bluetoothd 无限重试 → 发热卡死（§62）。
- **蓝牙补齐**：加 `bt=1 bt_ldo=ldoa16 bt_ldo_mv=3024`；ramdisk 里 `fw/htbtfw20.tlv` + `fw/htnv20.bin` 本来就齐全。日志：`bt: THE CONTROLLER IS UP (QCA6390 SoC 0x400a0200, patch 0xd2b)`。用户确认可打开、可搜到设备（iOS 用户态仍有 `marconi-bt: Not a valid MAC address (all 00s)` 与 `_BTKCGetDataCopy returned -25300` 提示，但功能可用）。
- **`fw/mac`**：本地管理单播 `02:07:cf:0a:7f:4c`（`hk_wifi_radio_address` 要求 unicast 且非全零），只新增这一个文件，`rd_wifi.apfs` 与 `rd_fixed.apfs` 逐文件 diff 只差 `/fw/mac`。

### 阶段 E：「转圈」与常驻运行
- 用户拍图：黑屏白色转圈菊花。**不是 `oem log` 读日志读挂**，而是测试参数 `loader_return_after=120` 到期后内核已交还 loader，屏幕停在最后一帧（BUGS.md B3 / §77 记录过同样现象）。
- **修**：正式 payload 删掉 `loader_return_after`（同时顺带避免 `mdp_shots` 在带该参数时默认 2000ms 拖慢渲染）。此后 `getvar:result` 为 `OKAYrunning`，系统持续运行不自动退出。

### 阶段 F：时间（1970-01-01）
- **内核无 RTC 驱动**：`work/upstream/xnu/files/iokit/Kernel/GenericARMPE.cpp:findBootEpoch()` 原文："There is no driver for a real-time clock here; whoever started the kernel says what time it was then -- the boot-arg `epoch=` ... or, failing that, the property `boot-epoch` of `/chosen` ... Without either the calendar starts in 1970"。
- **官方 loader 给不出 boot-epoch**：反汇编 `loader_logfix.efi` 中 `boot-epoch` 引用（`0xa1004db8/4dbc` 取字符串，`0xa1004db4 cbz x8, #0xa1004dd4`）：`firmware_epoch()` 仅调用 UEFI `gRT->GetTime()`；RMX3366 UEFI 无日期时钟 → `secs=0` → 跳过写属性。**新版 upstream loader** 才有 `clock_epoch()`（PMIC RTC + `darwin` 的 `FB_CLOCK_BLOCK`/`HKCLOCK1` 偏移，由 `xl settime` 写入）和 `oem settime` 命令；我们这版官方 loader 两者皆无。
- **又叠加我删了 `epoch=`**：官方 `itn-exp.bin` 原本带 `epoch=1794937359`，精简时被删 → 两条来源全断。`var_store` 只归档 `/private/var` 文件，不含时钟偏移块。
- **修（同 upstream `make_live_payload.py`）**：`inject_epoch.py` 每次刷入时用 `int(time.time())` 注入 `epoch=<当前秒>`，`persistent_ios.py` 自动调用。实测 `epoch_ok_live.txt`：`1970 lines: 0`、`2026 lines: 6602`，`2026-12-30 13:20:58`。

---

## 6. 踩坑速查表（现象 → 真因 → 正确做法）

| 现象 | 曾误判 | 真因 | 正确做法 |
|---|---|---|---|
| 后续 fastboot 命令超时 | 线/驱动坏 | `read_stream()` 漏读 upload 末尾 `OKAY` | 补 `tail = self._read_reply()` |
| 未知命令后 Pipe error | USB 不稳定 | 未知命令污染 OUT 管道 | 只发已知命令 |
| `flash recovery` 121 超时后彻底失联 | 需刷机救砖 | ABL 卡半截 `download:` | 用 pyusb 分块刷；已卡死则长按电源强制关机重进 Fastboot |
| `no partition information` | 分区表损坏 | 跳过 TUR 连带跳过 `0xa928`/`0xa328`，LUN 位图为空 | 不跳 `0x8f28`，只 NOP 13 个失败分支 |
| `ufs_error_log: 28b` / `NOT READY 04/02` | UFS 坏 | W-LUN TUR 不支持；且跳过 TUR 时把 `0x9e70` START STOP UNIT Active 一起跳过 | 保留 `0x9e70` 上电激活，让 TUR 失败但不中断 |
| `Synchronous Exception at 0x99DE5B40` | 插桩地址错 | `x13` 是 caller-saved，被 `ConnectController` 踩掉 | 跨调用变量用 x19–x28/栈 + 静态活性检查 |
| `ELR=FAR=0xA9F8` | 跳转算错 | Python 切片 `c1[:-4]` 误删 `sub x20,x20,x12` | 显式重写代码洞，不切片删行 |
| v15 + 自编译内核 `oem log` 超时 | loader 问题 | 自编译 `hk_ufs.c` 旧实验代码与官方邮箱冲突 | 用官方未改动内核 |
| `var_store: this kernel does not keep the data volume` | 分区不可写 | `/bin/var_store` 拼错 `kern.hakios.*` | 交叉编译正确 `var_store.c` 替换 |
| 触控失效 / 坐标乱跳 | 屏或触摸芯片坏 | 自编译内核缺 S6SY792 16 位小端坐标补丁 | 直接用官方 `itn-exp.bin` kernel |
| `wifi: normal startup ended (5)` + `no fw/mac` | WiFi 与持久化冲突 | 缺 `wifi_rails=...`（`smpf2` 不存在）+ 缺 `fw/mac` | 补真机四轨与本地管理 MAC |
| `UNCLEAN PCIe DMA OWNERSHIP` | WiFi 与持久化互斥 | 异常结束的保护停机（`pci_diag_halt`） | 带 WiFi 时绝不中途 `oem stop`，让自然结束 |
| 蓝牙发热卡死 | 蓝牙芯片坏 | 删了共享 `wifi_rails` | 即使 `wifi=0` 也保留 `wifi_rails`，开蓝牙加 `bt=1 bt_ldo=ldoa16 bt_ldo_mv=3024` |
| iOS 转圈菊花 | 读日志读挂 | `loader_return_after` 到期，屏幕停在最后一帧 | 正式版删 `loader_return_after` |
| 每次开机时间 1970 | 持久化没保存时间 | 内核无 RTC 驱动，UEFI 无日期时钟，且 cmdline 删了 `epoch=` | 一键脚本每次动态注入 `epoch=` |
| 开机约 25s 后黑屏、按键无反应，`getvar:result` = `OKAYhung`，日志 `THE KERNEL HUNG on core 400: no sign of life for 50 seconds` | 随机死机 / 读日志读挂 | `board=instantnoodle` 默认允许系统休眠；空闲约 25s iOS 进入系统休眠路径即挂住，内核 10s 心跳停跳，loader watchdog 50s 后收回内核，屏幕停在黑屏。之前带 `loader_return_after` 的测试跑满 120s 不挂，是因为 `mdp_shots` 默认 2000ms 不断刷屏阻止了息屏休眠 | **必须加 `syssleep=0`**（upstream Daily 配置同样 `syssleep=0`，`BOOT_ARGS.md` / `STATUS-2026-11-17.md:63`）。`work/mk_syssleep_fix.py` 已补入 `itn-final-persist.bin`；实测 95s 后 `OKAYrunning`、心跳持续 |

---

## 7. 关键日志证据索引（都在 `work/`）

| 文件 | 证明内容 |
|---|---|
| `vs3_b1_live.txt` / `vs3_b2_live.txt` / `vs3_b1_end.txt` | UFS 持久化双轮：`var_store` 写槽、恢复目录文件数、`ufs: ... writes into darwin ... 0 refused`、`OKAYreturned` |
| `wifi_persist_b1_live.txt` / `b2_live.txt` / `b2_end.txt` | Wi-Fi + 持久化同时工作：`THE RADIO IS UP, 1.9 s`、`en0 is there`、扫描 AP、`var_store` generation 10→11、`ufs: 230 writes ... 0 refused` |
| `wifi_persist_bt1_live.txt` | 蓝牙补齐：`bt: THE CONTROLLER IS UP`、`var_store` generation 16→17 |
| `final_run_live.txt` | 常驻版（无 `loader_return_after`）运行确认 |
| `epoch_ok_live.txt` | 时间修复铁证：`2026-12-30 13:20:58`，`1970 lines: 0`、`2026 lines: 6602`，同时 Wi-Fi/BT/var_store 全正常 |
| `klog_survey2.txt`、`v7_live1.txt` | 早期 WiFi 失败链（供排障参考，不再是当前配置） |

---

## 8. 给下一位 AI 的提醒 / 待办

**不要做的事**：
1. 不要刷回官方 `loader-logfix.img`；`recovery` 里必须是 `loader-ufs15.img`。
2. 不要在带 `wifi=1` 时中途 `oem stop`；不要删 `wifi_rails`（即使 `wifi=0`）。
3. 不要用 Windows `fastboot.exe` 刷 `recovery`；用 `flash_recovery_usb.py`。
4. 不要再把 `loader_return_after` 加回正式 payload（会让 iOS 自动退出停在菊花屏）。
5. 不要再删 `epoch=`；也不要用固定 epoch（会停在刷入时刻）。
6. 不要用自编译 WSL 内核替代官方 `itn-exp.bin` kernel（触控与邮箱都会退化）。
7. **不要删 `syssleep=0`**：删掉后开机约 25s 空闲休眠必挂，50s 后 loader watchdog 判 `THE KERNEL HUNG` 收回内核，表现就是黑屏+按键无反应（`work/mk_syssleep_fix.py`、`work/syssleep0_check.txt` 为证）。
7. 不要用脚本列表切片改 PE 代码洞；不要用 caller-saved 寄存器跨 UEFI 调用。

**未完成 / 可继续的方向**：
1. **GPU / Metal 原生合成**（用户明确想做）：当前 `gpu=1 gl=1` 是 Mesa freedreno 软件 GL；upstream 同 SoC（Adreno 650 / kona）已有 `metal=2 metal_backend=vk camtl=1` 路径，但 RMX3366 需核对 GPU zap 地址（`0x8e21a000`，不是一加 8 的 `0x8681a000`，也不是 redwood 的 `0x8b71a000`）、GPU 频率/电源与 ramdisk 内 `libhackiosmetal.dylib`/`libhackiosair.dylib`/Vulkan Mesa 资产是否齐备。建议先离线核资产与差异，再单轮上机，避免打挂已稳定的 Wi-Fi+BT+持久化+时间。
2. **彻底免主机对时**：给 loader 反移植 upstream `flashboot.c` 的 `clock_epoch()` + `oem settime`（PMIC RTC + `HKCLOCK1` 块写入 `FB_CLOCK_BLOCK`），或把 `/private/var/db/timed/com.apple.timed.plist`（`TMAutomaticTimeEnabled=1`，属主 266 `_timed`）注入持久化卷让 `timed` 走 Wi-Fi NTP。当前官方 kernel 无 `timed_prefs()`。
3. **蓝牙用户态残余告警**：`marconi-bt: Not a valid MAC address (all 00s)` / `_BTKCGetDataCopy returned -25300`，功能虽已可用，若要彻底干净可查 BT MAC 来源与 `com.hackios.bluetool` 注入。
4. **90Hz / CA 帧率、90Hz 与 Metal 共存**：`ca_fps=90 ca_vbl=1` 在官方 `itn-exp.bin` 里出现过，当前正式 cmdline 未开，可在 GPU 修复时一并评估。
