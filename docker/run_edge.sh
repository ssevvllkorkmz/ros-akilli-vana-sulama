#!/usr/bin/env bash
# Bir parsel uç düğümünü ayrı konteynerde çalıştırır (dağıtıklık kanıtı).
# Kullanım: ./docker/run_edge.sh [parcel_id] [ROS_MASTER_URI]
#   ör.   ./docker/run_edge.sh parcel_4 http://192.168.1.20:11311
set -e
REPO_DIR="$(cd "$(dirname "$0")/.." && pwd)"
PARCEL="${1:-parcel_4}"
MASTER="${2:-http://localhost:11311}"

docker build -f "$REPO_DIR/docker/Dockerfile.edge" -t akilli-vana-edge "$REPO_DIR"
docker run --rm -it --net=host \
  -e PARCEL="$PARCEL" -e ROS_MASTER_URI="$MASTER" \
  --name "edge-$PARCEL" akilli-vana-edge
