#!/usr/bin/env bash
# Copies this case's synthetic fixture into the run directory.
set -eu
cp -R "$(dirname "$0")/files/." .
