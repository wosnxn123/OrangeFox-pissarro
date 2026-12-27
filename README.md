# OrangeFox Recovery — Redmi Note 11 Pro 国行（pissarro）

**非官方构建，未经实机验证。** 仅面向 MT6877 / Dimensity 920 的 `pissarro`。不要仅凭“Note 11 Pro”商品名刷入；不适用于 `veux`、`viva` 等其他机型。

基于 [OrangeFox 官方设备树](https://gitlab.com/OrangeFox/device/pissarro/-/tree/60a3ef6a6b2185f170705927369901ee76ccb268) 和 [官方同步工具](https://gitlab.com/OrangeFox/sync)。保留原作者的设备适配，改用国行内核、DTB 和新版构建配置。`fox_12.1` 是该设备的构建分支，不是 OrangeFox 版本号。每次构建同步 [Recovery](https://gitlab.com/OrangeFox/bootable/Recovery/-/tree/fox_12.1) 和 [vendor](https://gitlab.com/OrangeFox/vendor/recovery/-/tree/main) 最新代码，版本由上游提供。

## 构建和下载

在 [Actions](../../actions/workflows/orangefox.yml) 选择 **Run workflow**，分支 `main`。默认在 GitHub 托管的 Ubuntu 运行器上执行 `lunch twrp_pissarro-eng`、`mka bootimage`，通过镜像及安装包校验后发布到 [Releases](../../releases) 的预发布版。取消勾选发布选项可只保留 Actions 产物。

- `OrangeFox-*.zip` 是上游安装包，供兼容的自定义 Recovery 使用，不是 fastboot 包。
- `OrangeFox-*.img` 是 ZIP 中的 `recovery.img`，按 **boot-as-recovery** 布局编译，不是原厂启动镜像。
- `SHA256SUMS` 用于校验下载；`sources.txt` 记录本次使用的源码提交。

此机为 Virtual A/B，Recovery 位于分槽的 `boot`，没有独立的 `recovery` 分区。设备树设置了 `TW_NO_FASTBOOT_BOOT`，不要假定能临时引导。直接写入 `boot` 可能使系统无法正常启动或覆盖现有 root。首次尝试前确认设备代号、当前槽、已解锁的 bootloader，备份个人数据及当前系统匹配的原始 boot，并准备好恢复方式。不要同时覆盖两个槽。触控、解密、安装和系统回启均需实机验证。

## 镜像来源

`prebuilt/kernel` 和 `prebuilt/dtb.img` 来自国行 `V816.0.24.0.TKTCNXM` 的 `boot.img`，SHA-256 为 `98b43551b481b22ff477774393c34a40c9df95239824eba36a21da9bafa98c3c`。仓库不包含完整原厂 boot 或原厂 ramdisk。已有这份镜像时，在仓库根目录运行 `python scripts/boot.py extract ../boot.img` 可重建两个预编译文件。使用 `python scripts/boot.py verify <镜像路径>` 可检查启动头、分区大小、地址和组件哈希；这不能证明设备一定能启动。
