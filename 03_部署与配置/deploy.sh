#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
root=$PWD
host_web=17070
host_bolt=17687
name=tugraph_homework1
mkdir -p .runtime/db .runtime/log .runtime/socket
chmod 700 .runtime .runtime/socket
image=tugraph/tugraph-runtime-centos7:4.5.2
if ! docker image inspect "$image" >/dev/null 2>&1; then
 echo "Required TuGraph image not loaded" >&2
 exit 1
fi
if ! docker inspect "$name" >/dev/null 2>&1; then
 code_mount="$root/04_实验代码/forward.py"
 docker run -d --name "$name" --network none --cpus=4 --memory=6g --restart unless-stopped \
   --mount "type=bind,src=$root/.runtime/db,dst=/var/lib/lgraph/data" \
   --mount "type=bind,src=$root/.runtime/log,dst=/var/log/lgraph_log" \
   --mount "type=bind,src=$root/.runtime/socket,dst=/sockets" \
   --mount "type=bind,src=$code_mount,dst=/forward.py,readonly" \
   --entrypoint /bin/bash "$image" -c '
 set -e
 py=$(command -v python3 || command -v python)
 "$py" /forward.py unix-to-tcp 7070 /sockets/web.sock &
 "$py" /forward.py unix-to-tcp 7687 /sockets/bolt.sock &
 exec lgraph_server --config /usr/local/etc/lgraph.json --host 127.0.0.1 --port 7070 --bolt_port 7687 --enable_rpc false --thread_limit 4
 '
else
 docker start "$name"
fi
for i in {1..25}; do
 if [[ -S .runtime/socket/web.sock && -S .runtime/socket/bolt.sock ]]; then break; fi
 sleep 1
done
[[ -S .runtime/socket/web.sock && -S .runtime/socket/bolt.sock ]]
for kind in web bolt; do
 port=$host_web
 [ "$kind" = web ] || port=$host_bolt
 if ! ss -Hln "sport = :$port" | grep -q .; then
  nohup python3 04_实验代码/forward.py tcp-to-unix "$port" ".runtime/socket/$kind.sock" \
    >".runtime/relay_$kind.log" 2>&1 </dev/null &
 fi
done
for i in {1..20}; do
 if curl --connect-timeout 2 --max-time 3 -fsS "http://127.0.0.1:$host_web/" -o .runtime/web_landing.html; then break; fi
 sleep 1
done
test -s .runtime/web_landing.html
docker inspect -f '{{.Config.Image}} {{.State.Status}} {{.HostConfig.NetworkMode}} {{.HostConfig.NanoCpus}} {{.HostConfig.Memory}}' "$name"
ss -Hln "sport = :$host_web or sport = :$host_bolt"

