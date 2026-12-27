<div align="center">

# OrangeFox Recovery · pissarro

**Redmi Note 11 Pro 国行** · `21091116C` · `MT6877` · Virtual A/B

[![GitHub Actions](https://github.com/wosnxn123/OrangeFox-pissarro/actions/workflows/orangefox.yml/badge.svg?branch=main)](https://github.com/wosnxn123/OrangeFox-pissarro/actions/workflows/orangefox.yml)

[**下载最新正式版**](https://github.com/wosnxn123/OrangeFox-pissarro/releases/latest) · [历史版本](https://github.com/wosnxn123/OrangeFox-pissarro/releases) · [自行构建](#自行构建) · [反馈问题](https://github.com/wosnxn123/OrangeFox-pissarro/issues)

</div>

> [!WARNING]
> **非官方构建，只面向设备代号 `pissarro`。** 同名的 `veux`、`viva` 不适用。此机型没有独立的 `recovery` 分区。刷写前请确认已解锁 bootloader、核对当前槽位，备份个人数据和两槽各自的 `boot`，并准备与当前系统匹配的恢复镜像。

## 下载哪个文件？

| 文件 | 用途与影响 |
| :--- | :--- |
| **`.zip`** | 用兼容的自定义 Recovery 安装。安装器会将 OrangeFox ramdisk 分别打入 **`boot_a` 和 `boot_b`**，可能移除 root 或影响内核补丁。如果需要保留另一槽原状，请勿使用。 |
| **`.img`** | 完整启动镜像，与 ZIP 内的 `recovery.img` 逐字节相同。直接写入 `boot` 会替换目标槽的内核和 ramdisk，可能无法启动。**不要把同一 IMG 写入两槽**，也不要依赖 `fastboot boot` 临时引导。 |
| `SHA256SUMS` · `sources.txt` | 文件校验和与本次构建的源码版本。它们不是刷机包。 |

<details>
<summary><strong>下载后校验</strong></summary>

将同一次发布的四个文件放到一个空目录。Linux 下运行 `sha256sum -c SHA256SUMS`，三项均应显示 `OK`。Windows PowerShell 下运行：

```powershell
Get-FileHash .\OrangeFox-*.img, .\OrangeFox-*.zip, .\sources.txt -Algorithm SHA256
Get-Content .\SHA256SUMS
```

逐项比对文件名和哈希；有差异就不要刷写。

</details>

## 启动修复与实测范围

`pissarro-2.1` 曾在再次进入 Recovery 时卡在 Logo。日志显示 Boot Control 服务反复退出。新版移除了竞争实现，补齐 `libmtk_bsg.so`，只运行一个 **MTK 1.2** 服务，同时提供 1.0、1.1、1.2 接口。锁屏上滑和图案解密设置不变。

- **旧版首次启动**：用户实测图案解密、安装内核 ZIP、返回系统可用。
- **修复方案的实机验证**：在已卡住的 Recovery 内存中替换组件后，界面越过 Logo 到达锁屏。`bootctl` 读到两个槽位，当前槽和活动槽均为 A，快照状态为 `none`。未改写分区。
- **新版完整镜像待实测**：冷启动、连续两次进入 Recovery、上滑解锁、图案解密、刷包和返回系统。GitHub 正式发布不等于这些项目已通过。

如再次卡住，重启前用 `adb pull /tmp/recovery.log` 和 `adb logcat -d > logcat.log` 保存日志。反馈时附版本、内核、槽位和复现步骤；请先去除个人信息，勿上传密码或图案。

## 自行构建

| 平台 | 入口 | 产物 |
| :--- | :--- | :--- |
| [GitHub Actions](https://github.com/wosnxn123/OrangeFox-pissarro/actions/workflows/orangefox.yml) | **Run workflow** → `main`。只想试编时取消 `publish` | 保留 7 天的构建产物；仅 `main` 勾选发布时更新 Latest |
| [CNB 云原生构建](https://cnb.cool/Snowflake-2025/OrangeFox-pissarro/-/build/logs) | 在 [CNB 镜像仓库](https://cnb.cool/Snowflake-2025/OrangeFox-pissarro) 选 `main`，手动运行 [web_trigger 或 api_trigger](.cnb.yml) | 申请 64 核，校验后作为本次提交的附件保留 7 天；不更新 GitHub Release |

两条流水线共用 [`scripts/build.sh`](scripts/build.sh)。每次从上游同步 `fox_12.1`，执行 `lunch twrp_pissarro-eng` 和 `mka bootimage`。`fox_12.1` 是适配分支，版本号由上游决定。**只缓存最多 4 GB 的 C/C++ 编译结果**，不复用旧镜像。首次构建要填充缓存；命中率与耗时见构建日志。CNB 只手动触发，按[实际核时](https://docs.cnb.cool/zh/pricing.html)计量。

发布前检查启动头、分区大小、内核与 DTB 哈希、ramdisk 内唯一的 Boot HAL 实现和依赖、三版接口、VINTF 声明、ZIP 完整性、A/B 安装标志和内嵌镜像一致性。

<details>
<summary><strong>编译成功、发布失败时如何补发？</strong></summary>

正常编译请留空 `publish_run`。若构建期间 `main` 更新了工作流，GitHub 可能拒绝为旧提交创建 Release。无需重新编译或扩大流水线权限：

1. 在原运行页面确认 `build` 成功，复制地址中 `/runs/` 后的数字 ID，记下构建提交、运行编号和最近一次尝试序号。
2. 在 GitHub 上为该提交创建轻量标签 `pissarro-运行编号.尝试序号`；已存在时只核对指向，不要移动标签。
3. 在产物过期前从 `main` 运行工作流，勾选 `publish`，将原运行 ID 填入 `publish_run`。流水线核对原构建、标签、`sources.txt` 和校验和后发布。

</details>

<details>
<summary><strong>设备文件来源与本地复核</strong></summary>

- [原始设备树](https://gitlab.com/OrangeFox/device/pissarro/-/tree/60a3ef6a6b2185f170705927369901ee76ccb268) · [同步工具](https://gitlab.com/OrangeFox/sync) · [Recovery](https://gitlab.com/OrangeFox/bootable/Recovery/-/tree/fox_12.1) · [vendor](https://gitlab.com/OrangeFox/vendor/recovery/-/tree/main)
- `prebuilt/kernel` 和 `prebuilt/dtb.img` 提取自国行 `V816.0.24.0.TKTCNXM`。仓库不包含完整原厂 `boot.img` 或原厂 ramdisk。原厂镜像 SHA-256：`98b43551b481b22ff477774393c34a40c9df95239824eba36a21da9bafa98c3c`。
- [`libmtk_bsg.so`](https://github.com/ShazuxD/redmi_pissarro_dump/blob/67cc7f08f1bd2474160e461b1ea89e8642cf20cc/boot/ramdisk/system/lib64/libmtk_bsg.so) 来自同机型公开固件，已与上述国行版本逐字节比对。SHA-256：`d70e1418381b26719c46b203a74a9e5e2b7cb19a290ec269728eca83a096c21d`。

在仓库根目录使用 Python 3.9 或更新版本：

```sh
# 检查原厂镜像的启动头和组件
python scripts/boot.py verify ../boot.img
# 仅在需要更新 prebuilt 时，核对完整原厂镜像哈希后提取
python scripts/boot.py extract ../boot.img
# 检查本项目发布的新版 OrangeFox 镜像（含 Boot HAL）
python scripts/boot.py verify-recovery path/to/OrangeFox.img
```

</details>
