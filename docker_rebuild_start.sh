#!/usr/bin/env bash
#
# Update the reports server:
#   1. git fetch, git reset --hard origin/main
#      ATTENTION: Local changes of tracked files are lost!
#   2. Rebuild the docker image. 'pip install' is ALWAYS run, even if 'git reset'
#      did not change any file: this pulls the latest 'testbed_micropython@main'.
#   3. Restart the container.
#   4. Remove 'uptodate' of all reports: The webserver recreates a report
#      the next time it is opened, see app/main.py.
#
# Usage:
#   ./docker_rebuild_start.sh
#
set -euo pipefail

cd "$(dirname "$0")"

# Not 'git pull': This fails after a force push or if there are local changes.
# '--hard': Without it, the files in the working directory would not be updated.
git fetch origin
git reset --hard origin/main

# A changing CACHE_BUST invalidates the docker cache from 'ARG CACHE_BUST' on:
# 'apt-get' stays cached, 'pip install' is run again.
docker compose build --build-arg CACHE_BUST="$(date +%s)"

# Replaces the running container by one from the new image.
# '--wait': Returns when the container is running.
docker compose up -d --force-recreate --remove-orphans --wait

# After the restart: The reports have to be recreated by the new code.
rm -f reports/*/uptodate

docker compose ps
