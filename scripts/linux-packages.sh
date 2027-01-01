#!/bin/sh
# Native package selection for the portable Josie core.
# No distro conversion, forced upgrades, repository changes or automatic installs.
set -eu
mode=${1:-plan}

family() {
    case "$1" in
        debian|ubuntu|linuxmint|pop|raspbian|kali) echo apt ;;
        fedora|rhel|centos|rocky|almalinux) echo dnf ;;
        alpine) echo apk ;;
        arch|manjaro|endeavouros) echo pacman ;;
        opensuse*|sles|sled|suse) echo zypper ;;
        *) echo unsupported ;;
    esac
}

packages() {
    case "$1" in
        apt) echo 'bash git python3 curl ca-certificates openssh-client' ;;
        dnf) echo 'bash git python3 curl ca-certificates openssh-clients' ;;
        apk) echo 'bash git python3 curl ca-certificates openssh-client' ;;
        pacman) echo 'bash git python curl ca-certificates openssh' ;;
        zypper) echo 'bash git python3 curl ca-certificates openssh' ;;
        *) return 2 ;;
    esac
}

if [ "${mode}" = self-test ]; then
    for pair in debian:apt ubuntu:apt linuxmint:apt fedora:dnf rocky:dnf alpine:apk arch:pacman manjaro:pacman opensuse-tumbleweed:zypper unknown:unsupported; do
        id=${pair%:*}
        expected=${pair#*:}
        [ "$(family "$id")" = "$expected" ] || exit 1
        if [ "$expected" != unsupported ]; then
            case "$(packages "$expected")" in *git*python*) ;; *) exit 1 ;; esac
        fi
        printf 'PASS: %s -> %s\n' "$id" "$expected"
    done
    exit 0
fi

[ "$(uname -s)" = Linux ] || { echo 'Native Linux host required for package selection.' >&2; exit 2; }
# Read the os-release data, not shell code.
release=/etc/os-release
[ -r "$release" ] || release=/usr/lib/os-release
[ -r "$release" ] || { echo 'Distribution metadata missing.' >&2; exit 2; }
id=$(sed -n 's/^ID=//p' "$release" | head -n 1 | tr -d "\"'")
like=$(sed -n 's/^ID_LIKE=//p' "$release" | head -n 1 | tr -d "\"'")
manager=$(family "$id")
if [ "$manager" = unsupported ]; then
    for relative in $like; do
        manager=$(family "$relative")
        [ "$manager" = unsupported ] || break
    done
fi
[ "$manager" != unsupported ] || { echo "Unknown distribution: $id. No package operations performed."; exit 2; }
case "$manager" in apt) exe=apt-get ;; *) exe=$manager ;; esac
printf 'Distribution: %s\nPackage manager: %s\n' "$id" "$exe"
command -v "$exe" >/dev/null 2>&1 || { echo 'Expected native package manager is unavailable.' >&2; exit 2; }
pkgs=$(packages "$manager")
printf 'Core package candidates: %s\n' "$pkgs"
# Only literal package mappings above enter the argument array.
# No eval; do not copy foreign packages or alter repositories.
set -- $pkgs
case "${mode}" in
    plan) echo 'Plan only. Package availability depends on configured repositories.' ;;
    check)
        for tool in bash git python3 curl ssh; do
            if command -v "$tool" >/dev/null 2>&1; then printf '%s: available\n' "$tool"; else printf '%s: missing\n' "$tool"; fi
        done
        command -v python3 >/dev/null 2>&1 && python3 -c 'import sqlite3; print("Python SQLite:", sqlite3.sqlite_version)'
        ;;
    install)
        [ -t 0 ] || { echo 'Interactive confirmation required.' >&2; exit 2; }
        if [ "$manager" = pacman ]; then
            echo 'Arch-family hosts require a current, consistently upgraded package database. Review system maintenance and install the listed packages with the native manager; no automatic upgrade is performed.' >&2
            exit 2
        fi
        printf 'Install the listed core packages using existing repositories? [y/N] '
        read -r answer
        case "$answer" in y|Y|yes|YES) ;; *) echo 'Cancelled.'; exit 0 ;; esac
        if [ "$(id -u)" != 0 ]; then
            command -v sudo >/dev/null || { echo 'Administrator must install these packages.' >&2; exit 2; }
            set -- sudo "$exe" install "$@"
        else
            set -- "$exe" install "$@"
        fi
        # apk uses add, not install.
        if [ "$manager" = apk ]; then
            set -- $(packages apk)
            if [ "$(id -u)" != 0 ]; then set -- sudo apk add "$@"; else set -- apk add "$@"; fi
        fi
        "$@"
        python3 -c 'import sqlite3; print("Python SQLite:", sqlite3.sqlite_version)'
        ;;
    *) echo 'Usage: linux-packages.sh plan|check|install|self-test' >&2; exit 2 ;;
esac
