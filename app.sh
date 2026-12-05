#!/usr/bin/env bash
# Bash-backed local web dashboard. Requires socat and jq.
set -u

ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
HOST=${HOST:-127.0.0.1}
PORT=${PORT:-8000}

json_snapshot() {
  local cpu1 idle1 cpu2 idle2 total_delta idle_delta cpu_percent
  read -r _ user nice system idle iowait irq softirq steal _ _ < /proc/stat
  cpu1=$((user + nice + system + idle + iowait + irq + softirq + steal)); idle1=$((idle + iowait))
  sleep 0.12
  read -r _ user nice system idle iowait irq softirq steal _ _ < /proc/stat
  cpu2=$((user + nice + system + idle + iowait + irq + softirq + steal)); idle2=$((idle + iowait))
  total_delta=$((cpu2 - cpu1)); idle_delta=$((idle2 - idle1))
  cpu_percent=0
  (( total_delta > 0 )) && cpu_percent=$(awk -v t="$total_delta" -v i="$idle_delta" 'BEGIN { printf "%.1f", (t-i)*100/t }')

  local mem_total mem_available mem_used mem_percent disk_total disk_used disk_free disk_percent
  mem_total=$(awk '/^MemTotal:/ {print $2*1024}' /proc/meminfo)
  mem_available=$(awk '/^MemAvailable:/ {print $2*1024}' /proc/meminfo)
  mem_used=$((mem_total - mem_available))
  mem_percent=$(awk -v u="$mem_used" -v t="$mem_total" 'BEGIN { if(t) printf "%.1f",u*100/t; else print 0 }')
  read -r disk_total disk_used disk_free < <(df -B1 --output=size,used,avail / | tail -n 1)
  disk_percent=$(awk -v u="$disk_used" -v t="$disk_total" 'BEGIN { if(t) printf "%.1f",u*100/t; else print 0 }')

  local load uptime_s uptime host cores network processes timestamp
  load=$(awk '{printf "[%s,%s,%s]",$1,$2,$3}' /proc/loadavg)
  uptime_s=${SECONDS:-0}
  uptime_s=$(cut -d. -f1 /proc/uptime)
  uptime=$(awk -v s="$uptime_s" 'BEGIN { d=int(s/86400); h=int(s%86400/3600); m=int(s%3600/60); if(d) printf "%dd ",d; printf "%dh %dm",h,m }')
  host=$(hostname); cores=$(getconf _NPROCESSORS_ONLN 2>/dev/null || echo 1)
  network=$(awk 'NR>2 {gsub(/:/,"",$1); if($1!="lo") {rx+=$2; tx+=$10; f="/sys/class/net/"$1"/operstate"; if ((getline s < f)>0 && s=="up") {if(n++) names=names ","; names=names "\""$1"\""}}} END {printf "{\"received\":%d,\"transmitted\":%d,\"interfaces\":[%s]}",rx,tx,names}' /proc/net/dev)
  processes=$(ps -eo comm=,pcpu=,pmem= --sort=-pcpu | head -n 5 | jq -Rn '[inputs | split(" ") | map(select(length > 0)) | select(length >= 3) | {name:.[0],cpu:(.[1]|tonumber),memory:(.[2]|tonumber)}]')
  timestamp=$(date -u +%Y-%m-%dT%H:%M:%SZ)
  jq -cn --arg hostname "$host" --arg uptime "$uptime" --argjson cores "$cores" \
    --argjson cpu "$cpu_percent" --argjson load "$load" \
    --argjson mt "$mem_total" --argjson mu "$mem_used" --argjson ma "$mem_available" --argjson mp "$mem_percent" \
    --argjson dt "$disk_total" --argjson du "$disk_used" --argjson df "$disk_free" --argjson dp "$disk_percent" \
    --argjson network "$network" --argjson processes "$processes" --arg timestamp "$timestamp" \
    '{hostname:$hostname,uptime:$uptime,cpu:{percent:$cpu,cores:$cores,load:$load},memory:{total:$mt,used:$mu,available:$ma,percent:$mp},disk:{total:$dt,used:$du,available:$df,percent:$dp,mount:"/"},network:$network,processes:$processes,timestamp:$timestamp}'
}

serve_request() {
  local request path file mime body
  IFS= read -r request || return
  path=$(awk '{print $2}' <<< "$request" | cut -d'?' -f1)
  while IFS= read -r line && [[ $line != $'\r' && -n $line ]]; do :; done
  if [[ $path == /api/health ]]; then
    body=$(json_snapshot) || { printf 'HTTP/1.1 500 Internal Server Error\r\nConnection: close\r\n\r\n'; return; }
    printf 'HTTP/1.1 200 OK\r\nContent-Type: application/json; charset=utf-8\r\nCache-Control: no-store\r\nContent-Length: %s\r\nConnection: close\r\n\r\n%s' "${#body}" "$body"
    return
  fi
  [[ $path == / ]] && path=/index.html
  case "$path" in /index.html|/app.js|/styles.css) file="$ROOT$path" ;; *) printf 'HTTP/1.1 404 Not Found\r\nConnection: close\r\nContent-Length: 0\r\n\r\n'; return ;; esac
  [[ -f $file ]] || { printf 'HTTP/1.1 404 Not Found\r\nConnection: close\r\nContent-Length: 0\r\n\r\n'; return; }
  case "$file" in *.html) mime='text/html; charset=utf-8' ;; *.js) mime='text/javascript; charset=utf-8' ;; *.css) mime='text/css; charset=utf-8' ;; esac
  printf 'HTTP/1.1 200 OK\r\nContent-Type: %s\r\nConnection: close\r\n\r\n' "$mime"
  cat -- "$file"
}

if [[ ${1:-} == --api ]]; then
  json_snapshot
elif [[ ${1:-} == --serve ]]; then
  command -v socat >/dev/null || { echo 'Missing dependency: socat' >&2; exit 1; }
  command -v jq >/dev/null || { echo 'Missing dependency: jq' >&2; exit 1; }
  echo "Linux System Health Monitor: http://${HOST}:${PORT}"
  exec socat "TCP-LISTEN:${PORT},bind=${HOST},reuseaddr,fork" "EXEC:${ROOT}/app.sh --request"
elif [[ ${1:-} == --request ]]; then
  command -v jq >/dev/null || exit 1
  serve_request
else
  echo 'Usage: ./app.sh --serve | --api' >&2
  exit 2
fi
