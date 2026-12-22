#!/usr/bin/env bash
#
# Run on the local computer: Calls 'docker_rebuild_start.sh' on the reports server.
#
# The server uses 'origin/main': Push 'testbed_micropython' and
# 'testbed_micropython_reports' first.
#
# Usage:
#   ./docker_rebuild_start_remote.sh
#
set -euo pipefail

# '-t': Show the progress of docker, ctrl-C stops the remote script.
ssh -t www-data@www.maerki.com /home/www/docker-octoprobe/docker_rebuild_start.sh
