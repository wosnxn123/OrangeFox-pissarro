#!/usr/bin/env bash
# Compile as an unprivileged user, without CNB's repository credentials.
set -eu
exec runuser -u builder -- env -i HOME=/home/builder USER=builder LOGNAME=builder \
    PATH=/usr/local/bin:/usr/bin:/bin RUNNER_TEMP="$PWD/.build" \
    CNB_CPUS="$CNB_CPUS" CCACHE_DIR="$CCACHE_DIR" \
    REPO_LAUNCHER="$REPO_LAUNCHER" REPO_URL="$REPO_URL" AOSP_MIRROR="$AOSP_MIRROR" \
    bash scripts/build.sh "$1"
