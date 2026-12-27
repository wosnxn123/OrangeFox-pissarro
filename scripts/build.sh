#!/usr/bin/env bash
# Run one stage per invocation from a clean device-tree checkout.
set -euo pipefail
cd "$(dirname "$0")/.."
work=${RUNNER_TEMP:-/tmp}/orangefox
src=$work/fox_12.1
export PATH="$work/bin:$PATH" LC_ALL=C.UTF-8
export CCACHE_DIR="${CCACHE_DIR:-$HOME/.cache/ccache}"

prepare() {
    export DEBIAN_FRONTEND=noninteractive
    apt-get update -q
    apt-get install -y --no-install-recommends \
        bc bison bsdextrautils build-essential ca-certificates ccache cpio curl file flex fontconfig \
        g++-multilib gawk gcc-multilib git git-lfs gnupg gperf imagemagick \
        lib32ncurses-dev lib32z1-dev libelf-dev libgl1-mesa-dev liblz4-dev liblzma-dev \
        libncurses-dev libncurses5 libssl-dev libx11-dev libxml2-dev libxml2-utils \
        lz4 lzop patch patchelf pngcrush \
        procps python-is-python3 rsync schedtool squashfs-tools unzip uuid-runtime \
        wget xxd xz-utils xsltproc zip zlib1g-dev zstd
}

sync_sources() {
    # repo looks for ~/.gitconfig itself, independently of GIT_CONFIG_GLOBAL.
    export HOME="$work/home"
    mkdir -p "$HOME" "$work/bin"
    curl -fsSL --retry 3 "${REPO_LAUNCHER:-https://storage.googleapis.com/git-repo-downloads/repo}" -o "$work/bin/repo"
    chmod +x "$work/bin/repo"
    git config --global user.name OrangeFox-CI
    git config --global user.email orangefox-ci@users.noreply.github.com
    if [[ -n ${AOSP_MIRROR:-} ]]; then
        git config --global "url.${AOSP_MIRROR}.insteadOf" https://android.googlesource.com/
    fi
    git clone --depth=1 https://gitlab.com/OrangeFox/sync.git "$work/sync"
    (cd "$work/sync" && ./orangefox_sync.sh --branch 12.1 --path "$src")

    local device=$src/device/xiaomi/pissarro project revision
    mkdir -p "$device"
    git archive HEAD -- '*.mk' system.prop vendorsetup.sh prebuilt recovery | tar -x -C "$device"
    {
        revision=$(git rev-parse HEAD)
        echo "device/xiaomi/pissarro $revision"
        python -c 'from scripts.boot import STOCK_SHA256; print("stock boot SHA256", STOCK_SHA256)'
        for project in ../sync .repo/manifests bootable/recovery vendor/recovery system/update_engine system/vold external/zstd; do
            revision=$(git -C "$src/$project" rev-parse HEAD)
            echo "$project $revision"
        done
    } | tee "$work/sources.txt"
    df -h "$src"
}

compile() (
    cd "$src"
    export FOX_BUILD_DEVICE=pissarro USE_CCACHE=true CCACHE_EXEC=/usr/bin/ccache
    ccache --max-size 4G --zero-stats
    local parallelism
    parallelism=${CNB_CPUS:-$(nproc)}
    echo "bootimage: -j$parallelism"
    # AOSP expects unset variables. fox_12.1 ends with an optional VTS file probe.
    set +eu
    # shellcheck source=/dev/null
    source build/envsetup.sh
    [[ $FOX_MANIFEST_ROOT == "$src" && $FOX_BUILD_TYPE == Unofficial ]] || exit 1
    lunch twrp_pissarro-eng || exit 1
    mka bootimage -j"$parallelism"
)

verify() {
    local out=$src/out/target/product/pissarro package image installer
    shopt -s nullglob
    local packages=("$out"/OrangeFox-*-Unofficial-pissarro.zip)
    if (( ${#packages[@]} != 1 )); then
        echo "Expected one OrangeFox ZIP, found ${#packages[@]}" >&2
        exit 1
    fi
    package=${packages[0]}
    image=${package%.zip}.img
    python scripts/boot.py verify-recovery "$image"
    unzip -tq "$package"
    installer=$(unzip -p "$package" META-INF/com/google/android/update-binary)
    grep -Fx 'FOX_AB_DEVICE="1"' <<< "$installer"
    grep -Fx 'FOX_VIRTUAL_AB_DEVICE="1"' <<< "$installer"
    unzip -p "$package" recovery.img | cmp - "$image"
    mkdir dist
    mv "$package" "$image" "$work/sources.txt" dist/
    (cd dist && sha256sum -- *.img *.zip sources.txt | tee SHA256SUMS)
}

SECONDS=0
case ${1:-} in
    prepare) prepare ;;
    sync) sync_sources ;;
    compile)
        trap 'ccache --show-stats' EXIT
        compile ;;
    verify) verify ;;
    *) echo "Usage: $0 {prepare|sync|compile|verify}" >&2; exit 2 ;;
esac
echo "$1: ${SECONDS}s"
