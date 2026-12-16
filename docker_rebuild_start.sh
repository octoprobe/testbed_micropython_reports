#!/usr/bin/env bash
#
# Update the reports server:
#   1. git pull
#   2. Rebuild the docker image. 'pip install' is ALWAYS run, even if 'git pull'
#      did not change any file: this pulls the latest 'testbed_micropython@main'.
#   3. Restart the container.
#   4. Rebuild the latest reports using 'mptest reports' in the NEW container.
#
# Usage:
#   ./docker_rebuild_start.sh [COUNT]
#     COUNT: How many reports to rebuild. Default: 1000. 0: Skip.
#
set -euo pipefail

COUNT=${1:-1000}

cd "$(dirname "$0")"

git pull

# A changing CACHE_BUST invalidates the docker cache from 'ARG CACHE_BUST' on:
# 'apt-get' stays cached, 'pip install' is run again.
docker compose build --build-arg CACHE_BUST="$(date +%s)"

# Replaces the running container by one from the new image.
# '--wait': Returns when the container is running.
docker compose up -d --force-recreate --remove-orphans --wait

if [ "${COUNT}" -gt 0 ]; then
    # Runs in the new (just restarted) container, using the new code.
    docker compose exec web \
        mptest reports --dir-reports=/server/reports --count="${COUNT}"
fi

docker compose ps
