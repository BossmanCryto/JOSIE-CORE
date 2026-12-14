#!/bin/sh
# Read-only development inventory. Does not install packages or execute discovered programs.
set -eu
printf '%s\n' '=== JOSIE language and development inventory ==='
uname -sm
df -h .
available=0
missing=0
printf '\n=== shell ===\n'
for tool in sh ash bash dash zsh fish ksh mksh csh tcsh yash nu xonsh pwsh; do
    if path=$(command -v "$tool" 2>/dev/null); then
        printf 'AVAILABLE %-18s %s\n' "$tool" "$path"
        available=$((available+1))
    else
        printf 'NOT FOUND %s\n' "$tool"
        missing=$((missing+1))
    fi
done
printf '\n=== interpreters ===\n'
for tool in python python3 pypy3 micropython ruby mruby perl raku php lua lua5.4 luajit tclsh wish; do
    if path=$(command -v "$tool" 2>/dev/null); then
        printf 'AVAILABLE %-18s %s\n' "$tool" "$path"
        available=$((available+1))
    else
        printf 'NOT FOUND %s\n' "$tool"
        missing=$((missing+1))
    fi
done
printf '\n=== web ===\n'
for tool in node npm npx deno bun tsc tsx esbuild vite webpack pnpm yarn; do
    if path=$(command -v "$tool" 2>/dev/null); then
        printf 'AVAILABLE %-18s %s\n' "$tool" "$path"
        available=$((available+1))
    else
        printf 'NOT FOUND %s\n' "$tool"
        missing=$((missing+1))
    fi
done
printf '\n=== native ===\n'
for tool in cc c++ gcc g++ clang clang++ clangd rustc cargo go zig nim nimble crystal swift swiftc odin v vale; do
    if path=$(command -v "$tool" 2>/dev/null); then
        printf 'AVAILABLE %-18s %s\n' "$tool" "$path"
        available=$((available+1))
    else
        printf 'NOT FOUND %s\n' "$tool"
        missing=$((missing+1))
    fi
done
printf '\n=== jvm ===\n'
for tool in java javac jshell kotlin kotlinc scala scalac sbt clojure lein groovy groovyc gradle mvn; do
    if path=$(command -v "$tool" 2>/dev/null); then
        printf 'AVAILABLE %-18s %s\n' "$tool" "$path"
        available=$((available+1))
    else
        printf 'NOT FOUND %s\n' "$tool"
        missing=$((missing+1))
    fi
done
printf '\n=== functional ===\n'
for tool in ghc ghci cabal stack ocaml ocamlc ocamlopt dune opam racket raco guile sbcl clisp ecl chezscheme elixir mix erl erlc gleam; do
    if path=$(command -v "$tool" 2>/dev/null); then
        printf 'AVAILABLE %-18s %s\n' "$tool" "$path"
        available=$((available+1))
    else
        printf 'NOT FOUND %s\n' "$tool"
        missing=$((missing+1))
    fi
done
printf '\n=== science ===\n'
for tool in julia R Rscript octave gfortran flang gnatmake fpc cobc ghdl yosys; do
    if path=$(command -v "$tool" 2>/dev/null); then
        printf 'AVAILABLE %-18s %s\n' "$tool" "$path"
        available=$((available+1))
    else
        printf 'NOT FOUND %s\n' "$tool"
        missing=$((missing+1))
    fi
done
printf '\n=== other ===\n'
for tool in dotnet csc fsi mono mcs dart flutter haxe neko vlang dmd ldc2 dub d8 qjs; do
    if path=$(command -v "$tool" 2>/dev/null); then
        printf 'AVAILABLE %-18s %s\n' "$tool" "$path"
        available=$((available+1))
    else
        printf 'NOT FOUND %s\n' "$tool"
        missing=$((missing+1))
    fi
done
printf '\n=== data ===\n'
for tool in sqlite3 psql mysql mariadb duckdb jq yq xmllint; do
    if path=$(command -v "$tool" 2>/dev/null); then
        printf 'AVAILABLE %-18s %s\n' "$tool" "$path"
        available=$((available+1))
    else
        printf 'NOT FOUND %s\n' "$tool"
        missing=$((missing+1))
    fi
done
printf '\n=== build ===\n'
for tool in make gmake cmake ninja meson bazel just task autoconf automake pkg-config; do
    if path=$(command -v "$tool" 2>/dev/null); then
        printf 'AVAILABLE %-18s %s\n' "$tool" "$path"
        available=$((available+1))
    else
        printf 'NOT FOUND %s\n' "$tool"
        missing=$((missing+1))
    fi
done
printf '\n=== quality ===\n'
for tool in shellcheck shfmt ruff black mypy pytest eslint prettier clang-format cargo-fmt rustfmt golangci-lint; do
    if path=$(command -v "$tool" 2>/dev/null); then
        printf 'AVAILABLE %-18s %s\n' "$tool" "$path"
        available=$((available+1))
    else
        printf 'NOT FOUND %s\n' "$tool"
        missing=$((missing+1))
    fi
done
printf '\n=== development ===\n'
for tool in git gh curl wget rg grep sed awk diff patch openssl ssh scp sftp tmux screen bwrap strace gdb lldb file readelf objdump nm; do
    if path=$(command -v "$tool" 2>/dev/null); then
        printf 'AVAILABLE %-18s %s\n' "$tool" "$path"
        available=$((available+1))
    else
        printf 'NOT FOUND %s\n' "$tool"
        missing=$((missing+1))
    fi
done
printf '\nAvailable: %s | Missing: %s\n' "$available" "$missing"
printf '%s\n' 'Inventory only; missing tools are not automatically installed.'
