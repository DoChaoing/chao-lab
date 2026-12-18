#!/bin/sh
# Run this only with an isolated local Docker daemon and an unused port 6650.
set -eu
cd "$(dirname "$0")"
name="chao-lab-pulsar-$$"
image=apachepulsar/pulsar:4.0.14
python3 -c 'import pulsar'
docker run --rm -d --name "$name" -p 127.0.0.1:6650:6650 \
  -e 'PULSAR_MEM=-Xms256m -Xmx768m -XX:MaxDirectMemorySize=512m' \
  "$image" bin/pulsar standalone --advertised-address 127.0.0.1 --no-functions-worker >&2
trap 'docker stop -t 10 "$name" >/dev/null || true' EXIT
trap 'exit 1' INT TERM

# The admin listener may accept TCP before the broker can create a producer.
docker exec "$name" bash -c '
  for attempt in {1..90}; do
    if curl -fsS http://127.0.0.1:8080/admin/v2/brokers/health >/dev/null 2>&1; then exit 0; fi
    sleep 1
  done
  exit 1
' || { docker logs --tail 30 "$name" >&2; exit 1; }
python3 experiment.py
