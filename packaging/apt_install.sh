#!/bin/sh
# Installs Ubuntu packages on a GitHub runner, trying again when apt fails, for the workflows in .github/workflows:
#
#   sh packaging/apt_install.sh [apt-get install options] PACKAGE...
#
# It takes out Microsoft's apt source first (it returns 403 at times, and nothing here needs it). Then it runs
# apt-get update and apt-get install up to APT_TRIES times (3), waiting longer each time. 7.4.0's first release run
# failed because one runner's apt-get update printed nothing and then no package could be found. When a try fails,
# it lists the apt sources, so the log shows why.
set -u
TRIES=${APT_TRIES:-3}
SOURCES=${APT_SOURCES:-/etc/apt/sources.list.d}
sudo grep -ls packages.microsoft.com "$SOURCES"/* 2>/dev/null | xargs -r sudo rm -f || true
try=1
while :; do
  if sudo apt-get update && sudo DEBIAN_FRONTEND=noninteractive apt-get install -y "$@"; then
    exit 0
  fi
  echo "apt sources now:"
  ls -l /etc/apt/sources.list "$SOURCES" 2>&1 || true
  if [ "$try" -ge "$TRIES" ]; then
    echo "::error::apt-get failed $TRIES times."
    exit 1
  fi
  echo "::warning::apt-get failed (try $try of $TRIES); trying again."
  sleep $((try * 30))
  try=$((try + 1))
done
