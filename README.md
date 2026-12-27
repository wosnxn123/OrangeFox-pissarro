# OrangeFox Recovery — Redmi Note 11 Pro 国行（pissarro）

[下载最新正式版](../../releases/latest) · [全部版本](../../releases) · [GitHub Actions](../../actions/workflows/orangefox.yml)

本仓库发布 **非官方** OrangeFox，仅针对国行 Redmi Note 11 Pro（`pissarro`，天玑 920 / MT6877）。正式版指本仓库的 GitHub Release，不代表 OrangeFox 官方认证。请按设备代号核对，不适用于同名的 `veux`、`viva` 等机型。

## 启动修复与实测范围

`pissarro-2.1` 在再次进入 Recovery 时出现过长时间停在 Logo 的情况。日志显示 Boot Control 服务反复退出：旧版 MTK 实现和通用实现会参与加载，而 MTK 1.2 又缺少 `libmtk_bsg.so`。新版补齐依赖，只保留一个 MTK 1.2 实现和一个 1.2 服务。通过继承同时提供 1.0、1.1、1.2 接口。保留原有上滑锁屏和图案解密设置。

| 验证环境 | 结果 |
| --- | --- |
| 旧版 `pissarro-2.1` 首次使用 | 实机反馈可进入界面、用图案解密、安装内核 ZIP 并回到系统；并非重复启动测试通过。 |
| 已卡住的旧版 Recovery，内存中替换 HAL 组合 | 服务恢复，`bootctl` 可读到两个槽、当前和活动槽均为 A、快照状态 `none`，界面越过 Logo 到达锁屏。未改写手机分区。 |
| 新版发布镜像 | 云端校验镜像内容和 ZIP。仍需实机确认冷启动、连续两次进入 Recovery、锁屏上滑、图案解密、刷包和系统回启。 |

## 选择文件与备份

这是 Virtual A/B 设备，Recovery 位于 `boot`，**没有独立的 `recovery` 分区**。开始前请确认 bootloader 已解锁、当前槽位、系统版本和设备代号。备份个人数据及两槽各自的 `boot`，并准备好与当前系统匹配的恢复镜像。没有恢复方案时不要刷写。

- **ZIP**：供兼容的自定义 Recovery 安装，不是 fastboot 包。上游安装器提取 OrangeFox ramdisk，分别解包、重打包并写回 **`boot_a` 和 `boot_b`**。它不是仅更新当前槽，可能移除 root、影响内核补丁。需要保留另一槽原状时不要使用 ZIP。
- **IMG**：与 ZIP 中的 `recovery.img` 逐字节一致，是含本仓库内核和 DTB 的完整启动镜像，不是原厂 boot。直接写入会替换目标槽的内核和 ramdisk，可能导致系统无法启动。不要将同一 IMG 写入两个槽。设备树设置了 `TW_NO_FASTBOOT_BOOT`，不要依赖临时引导。
- **`SHA256SUMS` / `sources.txt`**：分别记录文件校验和与源码提交。下载全部文件后，可在文件目录执行 `sha256sum -c SHA256SUMS`；Windows 下也可用 `Get-FileHash .\OrangeFox-*.img, .\OrangeFox-*.zip -Algorithm SHA256` 逐项比对。

如再次卡在 Logo，请在重启前通过 ADB 保存 `adb pull /tmp/recovery.log` 和 `adb logcat -d > logcat.log`，记录版本、内核、槽位及复现步骤。分享日志前去除个人信息，勿提交密码或解锁图案。

## 构建和校验

在 [Actions](../../actions/workflows/orangefox.yml) 选择 **Run workflow**，分支 `main`。GitHub 托管的 Ubuntu 运行器执行 `lunch twrp_pissarro-eng`、`mka bootimage`。校验镜像、Boot HAL、ZIP 完整性及内嵌镜像一致性后，默认发布为 Latest 正式版。取消勾选发布选项则只生成 Actions 产物。

基于 [OrangeFox 设备树](https://gitlab.com/OrangeFox/device/pissarro/-/tree/60a3ef6a6b2185f170705927369901ee76ccb268) 和 [官方同步工具](https://gitlab.com/OrangeFox/sync)。`fox_12.1` 是适配分支，不是版本号。每次构建同步 [Recovery](https://gitlab.com/OrangeFox/bootable/Recovery/-/tree/fox_12.1) 和 [vendor](https://gitlab.com/OrangeFox/vendor/recovery/-/tree/main)，实际版本号由上游提供。

- `prebuilt/kernel` 和 `prebuilt/dtb.img` 来自国行 `V816.0.24.0.TKTCNXM` 的 `boot.img`，原镜像 SHA-256 为 `98b43551b481b22ff477774393c34a40c9df95239824eba36a21da9bafa98c3c`。仓库不包含完整原厂 boot 或原厂 ramdisk。
- [`libmtk_bsg.so`](https://github.com/ShazuxD/redmi_pissarro_dump/blob/67cc7f08f1bd2474160e461b1ea89e8642cf20cc/boot/ramdisk/system/lib64/libmtk_bsg.so) 来自同机型公开固件，已比对与上述国行版本逐字节一致，SHA-256 为 `d70e1418381b26719c46b203a74a9e5e2b7cb19a290ec269728eca83a096c21d`。

在仓库根目录使用 Python 3.9 或更新版本：

```sh
# 从指定版本的原厂镜像重新提取内核和 DTB
python scripts/boot.py extract ../boot.img
# 检查启动头、分区大小、加载地址和组件哈希
python scripts/boot.py verify ../boot.img
# 检查上述内容，并校验本仓库新版本的 ramdisk、服务、接口及依赖
python scripts/boot.py verify-recovery path/to/OrangeFox.img
```
