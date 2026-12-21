#!/bin/sh
set -eu
uv run agentcrash validate-benchmark --path benchmark
uv run agentcrash demo --offline
