#!/usr/bin/env bash
# estate-ci-monitor: instance liveness (corpse signature), runner heartbeat,
# registration drift. Telegram alerts via the fleet bot. 5-min timer.
FT=http://192.168.0.120:3000
D=/root/.config/estate-alerts
BOT=$(cat $D/bot); CHAT=$(cat $D/chat); TOK=$(cat $D/forgejo-token)
CANON="http://192.168.0.120:3000"
alert() { curl -s -m 10 "https://api.telegram.org/bot$BOT/sendMessage" -d chat_id="$CHAT" --data-urlencode "text=estate-ci: $1" >/dev/null; logger -t estate-ci-monitor "$1"; }
v=$(curl -s -m 10 $FT/api/v1/version)
case "$v" in
  '{"version"'*) : ;;
  *) alert "forgejo instance DOWN or corpse-like (api: $(printf %s "$v" | head -c 60))"; exit 1 ;;
esac
ro=$(curl -s -m 15 -H "Authorization: token $TOK" $FT/api/v1/admin/actions/runners)
parsed=$(printf %s "$ro" | python3 -c "
import json,sys
try:
    d=json.load(sys.stdin); e=d if isinstance(d,list) else d.get('entries',[])
    off=[r['name'] for r in e if str(r.get('status','')).lower() not in ('online','idle','active')]
    print(len(off), 'of', len(e))
except Exception as ex:
    print('parse-error', ex)")
if echo "$parsed" | grep -q '^0 of'; then :; else
  case "$parsed" in parse-error*) : ;; *) alert "runners offline: $parsed" ;; esac
fi
addr=$(python3 -c "import json;print(json.load(open('/var/lib/forgejo-runner/.runner')).get('address',''))" 2>/dev/null)
[ "$addr" != "$CANON" ] && [ -n "$addr" ] && alert "registration drift: runner registered to $addr (canonical $CANON)"
exit 0
