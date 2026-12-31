# RMX3366_HackiOS

**realme GT 大师探索版（RMX3366，Snapdragon 870 / SM8250 / kona）** 的 HackiOS 移植工程记录：
UFS 持久化（`/private/var` 落盘）、QCA6390 Wi-Fi、QCA6390 蓝牙、系统时间、常驻运行，以及 Adreno 650 GPU / Metal 的探索记录。

> 本仓库只包含**自研脚本、文档、补丁流程、日志摘录与排障结论**，**不包含任何 Apple 专有系统镜像（IPSW / rootfs / dyld_shared_cache / kext）或高通私有固件（Modem / Wi-Fi / BT / ADSP）**。
> 仅供个人学习与操作系统移植研究使用，严禁商用。

---

## 1. 最终已验证状态（2026-12-30，真机确认）

| 功能 | 状态 | 说明 |
|---|---|---|
| 启动到桌面、触控 | ✅ | 官方 `itn-exp` 内核对 S6SY792 的正确解析：16 位小端坐标、8640×19200、`ldoc11` 3008mV、`event[7]&0x3F` |
| UFS `darwin` 分区持久化 `/private/var` | ✅ | `var_store` 双槽归档；恢复 6469 目录 / 2615 文件 / 180MB，继续写 generation 33；`ufs: 230 writes into darwin, 908369920 bytes, read back the same; 0 refused` |
| Wi-Fi（QCA6390 over PCIe 0） | ✅ | `wifi: THE RADIO IS UP`，扫到 5 个 AP，可连网 |
| 蓝牙（QCA6390） | ✅ | `bt: THE CONTROLLER IS UP (QCA6390 SoC 0x400a0200, patch 0xd2b)`，可打开、可搜设备 |
| 系统时间 | ✅ | 0 条 `1970-01-01`，6147+ 条 `2026-12-30` |
| 常驻运行 | ✅ | 无 `loader_return_after`；`syssleep=0` 防休眠挂死；`getvar:result` = `OKAYrunning` |
| GPU / Metal 原生合成 | ❌ WIP | 当前 `gpu=1 gl=1` 走 Mesa freedreno 软件 GL；iOS 16.5 上做过 b1~b242 的 Metal 迭代实验（日志在 `docs/HISTORY.md` 与日志摘录中） |

**最终 cmdline（单行，377B）**：
```
epoch=<当前unix秒> sb_delay=8 bootcpu=4 cpus=8 cs_enforcement_disable=1 board=instantnoodle
board_gpu_zap=0x8e21a000 gpu=1 gl=1 adsp=1 adsp_mem=0x91b00000 sound=4
buttons_volup_vin=1 buttons_voldown_pullup=1
wifi=1 wifi_bdf_native=1 wifi_rails=smpa6:950,smpa4:1800,smpa5:1900,smpc8:1350
bt=1 bt_ldo=ldoa16 bt_ldo_mv=3024
ufs=2 ufs_write=1 var_store=1 var_save_every=25 syssleep=0
```

---

## 2. 设备与启动链事实

- MCU：SM8250（kona），Adreno 650（`board_gpu_zap=0x8e21a000`，**不是** 一加 8 的 `0x8681a000`，也不是 redwood 的 `0x8b71a000`）。
- Wi-Fi/BT：QCA6390 over PCIe 0，与一加 8 同型号、`qcom,phy-sequence` 99 组逐字节一致；但本机 RPMh cmd_db **没有 `smpf2`**，正确供电轨为 `smpa6:950,smpa4:1800,smpa5:1900,smpc8:1350`。
- 触控：Synaptics S6SY792，I2C `0x48`，坐标 16 位小端、满量程 8640×19200，`event[7] & 0x3F`。
- 单槽 `boot` + `recovery`；loader 固定走 `recovery` 分区（`fastboot boot` 被 ABL 拦截）。
- USB PID：`0xD00D` = ABL Fastboot（`getvar:product` → `OKAYkona`），`0x4EE0` = xnuloader。
- carved GPT：`darwin` first LBA `25374720`、last `30617594`、`5242875` blocks、4KB block、APFS type GUID `ef57347c-0000-11aa-aa11-00306543ecac`、unique GUID `fd6854ad-24aa-4fc3-94fe-290116858d68`；写保护起点 `BLOCK_WRITE_FIRST = 2042368`；`var_store` 双槽位于 `darwin` 内 `2097152..3145727`。
- cmdline 上限：`BOOT_LINE_LENGTH = 608`，loader 前缀约 50B，payload cmdline 宜 ≤480 字符。

---

## 3. 关键突破与根因链

### 3.1 UFS 持久化：`ufs=2` + UEFI `UFSDxe` 邮箱（不要用内核原生 doorbell）

- **正确架构**：`ufs=2 ufs_native=0`，loader CPU0 通过 UEFI `UFSDxe` 的 `BlockIo->ReadBlocks/WriteBlocks` 服务内核邮箱请求。内核原生 UFS doorbell（`UTRLDBR=1`）在 kona 上会导致硬件级整机复位。
- **注入**：内层 DXE FV 本来有 `PartitionDxe`/`DiskIoDxe`/`SmemDxe`，只缺 `UFSDxe`。注入 alioth `UFSDxe`（FFS GUID `0D35CD8E-97EA-4F9A-96AF-0F0D89F76567`），DEPEX 改 `PUSH gSMEM; END` = `02D0C7E5F439D2CB47AACD7F66EF76323808`。**保持外层 `XNUP`/`loader.efi` 与官方逐字节一致**，只改内层 LZMA FV。
- **v6 踩坑**：`0x9d34` 的 SCSI Test Unit Ready 对 Device W-LUN `0xD0` 必失败（Sense `70 00 02 40 ... 04 02`，NOT READY / INITIALIZING COMMAND REQUIRED）；RPMB `0xC4` 同样。
- **v7/v8 踩坑**：`tbnz w20,#7` 让所有 W-LUN 跳过 TUR，连带跳过 `0xa928`（写 `bNumberLU`）与 `0xa328`（写 LUN 位图），导致 LUN 循环次数 0、`no partition information`。
- **v15 正解**：**恢复 `0x8f28` 原始 `cmp w20, #0xd0; b.eq #0x8f40`**，让只对 `0xd0` 调用的 `0x9e70(ctx,1)` 正常执行——它构造 **START STOP UNIT（CDB `0x1B`，byte4 `0x10` = Power Condition Active）**，把 UFS 逻辑单元从 NOT READY 激活到 Active；仅 NOP 掉 `0x8e28`/`0x8e84` 之后 13 个 `cbnz w0, #0x8ef4` 失败跳转（`0x8f3c`~`0x9008`），使必然失败的 TUR 不中断上电。随后读出 `"EFI PART"`、PartitionInfo 句柄 82 个、BlockIo 句柄 88 个。
- **插桩经验**：诊断代码放 UFSDxe `.diag` PE 节或 `.text/.data` 尾部零填充区，运行时 `ImageBase + RVA` 间接跳转；AArch64 AAPCS `x0`–`x18` caller-saved，跨 UEFI 调用变量必须放 `x19`–`x28`/栈。v12 因 `x13` 被踩报 `Synchronous Exception at 0x99DE5B40`；v13 因 Python 切片 `c1[:-4]` 误删 `sub x20,x20,x12` 报 `ELR=FAR=0xA9F8`。**禁止用列表切片删代码行，必须显式重写并回读断言。**

### 3.2 `var_store` sysctl 拼写 bug

官方预编译 ramdisk `/bin/var_store` 写的是 `kern.hakios.var_save` / `kern.hakios.var_busy`（少 `c`），内核节点是 `kern.hackios.*` → `ENOENT`。用源码 `var_store.c` 交叉编译替换 `/bin/var_store` 后打通。官方 `init` 只支持 `var_store` 归档模式，不含 `var_data=hfs` 分支。

### 3.3 Wi-Fi 与持久化完全不冲突

- `board=instantnoodle` 默认 `wifi` 相关的共享供电轨按一加 8 写成 `smpa6/smpf2/smpa5/smpc8`，但本机 cmd_db 无 `smpf2` → `wifi: normal startup ended (5)`（EIO）→ `UNCLEAN PCIe DMA OWNERSHIP`。
- 正确轨：`wifi_rails=smpa6:950,smpa4:1800,smpa5:1900,smpc8:1350`。
- `UNCLEAN PCIe DMA OWNERSHIP; loader return halted, cold recovery required` 是 `hk_wifi.c` 的 `pci_diag_halt()`：**运行异常结束**（供电轨失败 / PCIe 初始化中途 `oem stop` / panic）时故意不交还 loader 的保护动作，不是 Wi-Fi 与 UFS 持久化的冲突。正常起量 + 自然结束时 Wi-Fi 干净下电、loader 正常返回、`var_store` 正常最终保存。
- **铁律**：带 `wifi=1` 时绝不在 PCIe 初始化中途 `oem stop`；QCA6390 Wi-Fi/BT 共享 `wifi_rails`，即使 `wifi=0` 也不能删该参数，否则蓝牙上电失败发热卡死。
- `fw/mac`：本地管理单播 `02:07:cf:0a:7f:4c`（非出厂 MAC）。

### 3.4 蓝牙

`bt=1 bt_ldo=ldoa16 bt_ldo_mv=3024`，ramdisk `fw/` 需带 `htbtfw20.tlv`、`htnv20.bin`（以及 Wi-Fi 的 `amss.bin`、`m3.bin`、`12wlan.b0c`、`qca6390-bdwlan.elf`）。

### 3.5 时间（1970-01-01）

- 内核**无 RTC 驱动**（`GenericARMPE.cpp:findBootEpoch()`）：时间只来自 cmdline `epoch=` 或 `/chosen:boot-epoch`。
- 反汇编 `loader_logfix.efi`：`firmware_epoch()` 只读 UEFI `GetTime()`，本机 UEFI 无日期时钟 → `boot-epoch` 恒不写（`0xa1004db4 cbz x8` 跳过）。新版 upstream loader 才带 PMIC RTC + `HKCLOCK1` 偏移兜底与 `oem settime`。
- `var_store` 只归档 `/private/var` 文件，不含时钟偏移块。
- 修法：每次刷入用主机当前 `int(time.time())` 动态注入 `epoch=`（`scripts/inject_epoch.py`）。

### 3.6 黑屏 / 转圈 / 按钮无反应

| 现象 | 根因 | 修法 |
|---|---|---|
| 黑屏转圈菊花 | 测试参数 `loader_return_after=120` 到期，内核已交还 loader，屏幕停在最后一帧（BUGS.md B3） | 正式 payload 删掉 `loader_return_after` |
| 开机约 25 秒后黑屏、按键无反应，`getvar:result` = `OKAYhung`，日志 `THE KERNEL HUNG on core 400: no sign of life for 50 seconds` | `board=instantnoodle` 默认允许系统休眠，空闲约 25s 进入睡眠路径挂死，10s 心跳停跳，loader watchdog 50s 后收回内核（带 `loader_return_after` 的测试因 `mdp_shots` 默认 2000ms 刷屏没触发休眠） | **必须 `syssleep=0`**（upstream Daily 配置同样如此） |

---

## 4. 构建 / 复现步骤（概要）

### 4.1 所需私有文件（本仓库不提供）

- 官方 iOS 16.5 IPSW 与 `itn-exp.bin` 内核/ramdisk 包（用于取 kernel、ramdisk 树与 `var_store`）
- 手机 `/vendor/firmware_mnt/image` 的 QCA6390 固件：`amss.bin`、`m3.bin`、`12wlan.b0c`、`qca6390-bdwlan.elf`、`htbtfw20.tlv`、`htnv20.bin`
- 系统卷 `system.apfs.001/.002`
- WSL Ubuntu 与 `xnu-clang` 工具链（`/root/work/instantnoodle-xnu/xnu-deps/host/bin/xnu-clang`）

### 4.2 重建 `var_store` ramdisk（WSL）

```bash
# 1) 编译修复拼写的 var_store
XC=/root/work/instantnoodle-xnu/xnu-deps/host/bin/xnu-clang
CC="$XC -arch arm64 -Os -static -nostdlib -ffreestanding -fno-stack-protector -fno-builtin"
$CC -I"$U/libmini" -Wl,-e,_start -Wl,-pagezero_size,0x100000000 -o var_store \
    "$U/src/var_store.c" mini.o start.o

# 2) 解包原 payload_rd.img 到 /root/work/rd_extract，替换 /bin/var_store 与新增 /fw/mac
#    3) 重建 APFS ramdisk
cd tools/apfs && python3 mkapfs.py -z --plain fw -o rd_fixed.apfs hackios=/root/work/rd_extract
```

### 4.3 派生 payload（XNUP 容器，magic `0x50554E58`）

条目固定 `kernel` / `ramdisk` / `cmdline`，`16B 名 + <len,res> + 数据 + 16 字节对齐`：

1. `scripts/mk_wifi_persist_payload.py`：官方内核 + `rd_wifi.apfs` + Wi-Fi 参数
2. `scripts/mk_wifi_bt_payload.py`：加 `bt=1 bt_ldo=ldoa16 bt_ldo_mv=3024`
3. `scripts/mk_final_payload.py`：删 `loader_return_after`
4. `scripts/mk_syssleep_fix.py`：追加 `syssleep=0`
5. `scripts/inject_epoch.py`：刷入前动态加 `epoch=<当前秒>`

### 4.4 一键刷入（Windows）

```bash
python scripts/persistent_ios.py
```

流程：刷新 epoch → `0xD00D` 时用 `scripts/flash_recovery_usb.py`（pyusb 64KiB 分块，绕开 Windows `fastboot.exe` 121 超时卡端点）刷 `loader-ufs15.img` 到 `recovery` → `reboot-recovery` → 等 `0x4EE0` → `oem ramdisk` → 下载 2.7GB `system.apfs` + payload → `oem run` → 抓实时日志。
**注意**：`loader-ufs15.img` 本身不随仓库分发（二进制注入产物），可用 `scripts/build_v15.py` + `scripts/verify_v15.py` 复盘构建。

---

## 5. 脚本索引（`scripts/`，500 个文件）

| 类别 | 关键脚本 |
|---|---|
| 一键/通信 | `persistent_ios.py`、`inject_epoch.py`、`flash_recovery_usb.py`、`fb_libusb.py`、`send_cmd_once.py`、`collect_wifi_run_log.py` |
| loader/UFSDxe | `build_v9_clean.py` ~ `build_v15.py`、`verify_v15.py`、`test_ufsv15_live.py`、`dis_ufs.py`、`check_loader_parts.py` |
| payload/ramdisk | `mk_wifi_persist_payload.py`、`mk_wifi_bt_payload.py`、`mk_final_payload.py`、`mk_syssleep_fix.py`、`build_fixed_varstore.sh`、`build_wifi_ramdisk.sh`、`verify_wifi_ramdisk.py`、`verify_wifi_payload.py` |
| 触控 | `fix_touch16_and_build.sh`、`apply_touch_and_build.sh`、`check_touch_coord.sh` |
| 诊断 | `check_epoch_ref.py`、`run_vs2.py`、`handoff_inventory.py`、大量反汇编/符号辅助脚本 |
| GPU/Metal（iOS 16.5 实验） | `metal_ios.py`、`mk_metal_payload.py`、`wsl_build_hkmetal.sh`、`wsl_build_system_metal.sh` 等 |

## 6. 日志证据（`logs/`）

- `epoch_ok_live_excerpt.txt`：时间修复（`2026-12-30 13:2x`，无 1970）+ Wi-Fi/BT/var_store 同时正常
- `syssleep0_check.txt`：`syssleep=0` 后心跳跨过 25s 休眠窗口与 50s watchdog
- `wifi_persist_b2_live_excerpt.txt` / `wifi_persist_bt1_live_excerpt.txt`：Wi-Fi、蓝牙、持久化并存
- `vs3_b1_live_excerpt.txt`：UFS 持久化双轮（`var_store` 槽位与 generation、`0 refused`）
- `hung_diag_log.txt`：黑屏根因（`THE KERNEL HUNG ... no sign of life for 50 seconds`）

完整原始日志因体积（单文件 1.3MB × 数百个）未全部提交，关键逐字结论已整理进 `docs/HISTORY.md`（275KB）与 `docs/RMX3366_HackiOS_交接文档.md`。

## 7. 踩坑速查表

| 现象 | 真因 | 正确做法 |
|---|---|---|
| 后续 fastboot 命令超时 | `read_stream()` 漏读 upload 末尾 `OKAY` | 补 `tail = self._read_reply()` |
| `flash recovery` 121 超时后失联 | ABL 卡半截 `download:`，主机侧清不掉 | pyusb 分块刷；已卡死长按电源强制关机重进 Fastboot |
| `no partition information` | 跳过 TUR 连带跳过 `0xa928`/`0xa328` | 不跳 `0x8f28`，只 NOP 失败分支 |
| `ufs_error_log: 28b` / NOT READY 04/02 | W-LUN TUR 失败；且 `0x9e70` 上电被一起跳过 | 保留 `0x9e70` START STOP UNIT Active |
| `Synchronous Exception 0x99DE5B40` | `x13` caller-saved 被 `ConnectController` 踩 | x19–x28/栈 + 静态活性检查 |
| `ELR=FAR=0xA9F8` | 切片误删 `sub x20,x20,x12` | 显式重写代码洞 |
| `var_store: ... No such file or directory` | `/bin/var_store` 拼错 `kern.hakios.*` | 重编 `var_store.c` 替换 |
| 触控失效/坐标乱跳 | 自编译内核缺 S6SY792 16 位小端补丁 | 用官方内核 |
| Wi-Fi `normal startup ended (5)` + `no fw/mac` | 缺 `wifi_rails` + `fw/mac` | 补四轨与本地管理 MAC |
| `UNCLEAN PCIe DMA OWNERSHIP` | 异常结束保护停机 | 带 Wi-Fi 不中途 `oem stop`，自然结束 |
| 蓝牙发热卡死 | 删了共享 `wifi_rails` | 保留 `wifi_rails` + `bt_ldo=ldoa16` |
| 转圈菊花 | `loader_return_after` 到期 | 正式版删掉 |
| 25s 后黑屏、按键无反应、`OKAYhung` | 系统休眠挂死，watchdog 收回内核 | `syssleep=0` |
| 每次开机 1970 | 无 RTC 驱动 + UEFI 无日期时钟 + 删了 `epoch=` | 每次动态注入 `epoch=` |

## 8. 致谢与参考

- 上游 HackiOS 项目与 `work/upstream/`（未随仓库分发）中的设计文档、`storage.md`、`wifi.md`、`gpu.md`、`power.md` 等
- 参考项目 [`lxsc-zk/cmi-ios27`](https://github.com/lxsc-zk/cmi-ios27)（小米 10 Pro 的 iOS 27.3 移植，仅链接不复制）
- 历史项目文档见 `docs/HISTORY.md`

## 9. 许可

本仓库自研脚本与文档采用 MIT License（见 `LICENSE`）；Apple、Qualcomm、OnePlus、realme 等各自知识产权归其所有者。
