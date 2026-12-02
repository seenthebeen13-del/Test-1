#!/usr/bin/env bash
cd "$(dirname "$0")/../.." && exec /opt/sv/bin/python -m factory.cloud.up "$@"
