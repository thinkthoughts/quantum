#!/bin/sh
# Rehearse tools/deploy.py against a private nginx on port 8098, with today's 779-byte page live and sister.now beside it.
# sh tests/deploy_rehearsal.sh      Needs nginx, git, curl. Uses a temporary folder and committed files only.
set -u
R=$(cd "$(dirname "$0")/.." && pwd); T=$(mktemp -d); C=$(git -C "$R" rev-parse HEAD); bad=0; LIVE=64da582a3285b129c00a459c67b441b646552c26
git clone -q "$R" "$T/src"; mkdir -p "$T/quantum" "$T/sister/records" "$T/etc/sites" "$T/snippets"
git -C "$R" show $LIVE:index.html > "$T/quantum/index.html"; for f in index.html records.js records/index.json records/rlt-rl-001bd.json; do echo "<title>sister.now</title> $f" > "$T/sister/$f"; done
cat > "$T/etc/real.conf" <<X
server { listen 8098; server_name sister.now; root $T/sister; add_header X-Sister "1"; }
server {
    server_name quantum.sister.now; # the quantum site
    root $T/quantum; index index.html;
    location / { try_files \$uri \$uri/ =404; }
    listen 8098;
}
X
ln -s "$T/etc/real.conf" "$T/etc/sites/quantum"
cat > "$T/etc/nginx.conf" <<X
pid $T/pid; error_log $T/err; events {} http { types { text/html html; application/javascript js; text/css css; application/json json; } access_log off; client_body_temp_path $T/t1; proxy_temp_path $T/t2; fastcgi_temp_path $T/t3; uwsgi_temp_path $T/t4; scgi_temp_path $T/t5; include $T/etc/sites/*; }
X
chmod -R a+rX "$T"; N="nginx -c $T/etc/nginx.conf"; $N || exit 1
D() { a=$1; shift; python3 -I "$T/src/tools/deploy.py" $a --webroot "$T/quantum" --snippet "$T/snippets/quantum-headers.conf" --nginx "$N" --reload "$N -s reload" --scheme http --port :8098 "$@"; }
get() { curl -sS "$@" ; }
state() { (cd "$T" && find sister quantum etc snippets \( -type f -printf '%p %m %u ' -exec sha256sum {} \; \) -o \( -type l -printf '%p -> %l\n' \) | sed "s|$T||g" | sort); for h in sister.now quantum.sister.now; do get -D - -H "Host: $h" localhost:8098/ | grep -v '^Date'; done; }
check() { if [ "$2" = "$3" ]; then echo "ok    $1"; else echo "WRONG $1"; bad=1; fi; }
has() { case "$2" in *"$3"*) echo "ok    $1";; *) echo "WRONG $1: $2"; bad=1;; esac; }
heads() { curl -sI -H "Host: $1" "localhost:8098/$2" | grep -ciE '^(x-content|x-frame|referrer|permissions|content-sec)'; }
state > "$T/s0"
o=$(D plan --commit $C); has "plan reports" "$o" "PLAN ONLY"; state > "$T/s"; check "plan changes nothing" "$(cat "$T/s0")" "$(cat "$T/s")"
o=$(D install --commit $C --backup "$T/b1"); has "install" "$o" "DEPLOYED $C"
check "the new page is live" "$(get -H 'Host: quantum.sister.now' localhost:8098/ | sha256sum)" "$(git -C "$R" show $C:index.html | sha256sum)"
check "quantum has five headers" "$(heads quantum.sister.now '')" 5; check "so has a missing page" "$(heads quantum.sister.now none)" 5; check "sister has none of them" "$(heads sister.now '')" 0
o=$(D install --commit $C --backup "$T/b2"); has "a second install works" "$o" "DEPLOYED"; check "one include line" "$(grep -c 'include.*quantum-headers' "$T/etc/real.conf")" 1
o=$(D rollback --backup "$T/b2"); has "second rollback" "$o" "ROLLED BACK"; o=$(D rollback --backup "$T/b1"); has "first rollback" "$o" "as before the deployment"
sleep 1; state > "$T/s"; check "rollback restores everything" "$(cat "$T/s0")" "$(cat "$T/s")"
check "the 779-byte page is back" "$(get -H 'Host: quantum.sister.now' localhost:8098/ | tee "$T/back" | sha256sum | cut -c1-64) $(wc -c < "$T/back")" "92dd7da2cfcee14338690d016a99c82b95057560babe4aea94bdfdf18f32ef1b 779"
state > "$T/s1"
fail() { o=$(D install --commit $C --backup "$T/$2"); has "$1: stops" "$o" "$3"; sleep 1; state > "$T/s"; check "$1: earlier state is back" "$(cat "$T/s1")" "$(cat "$T/s")"; }
cp "$T/etc/real.conf" "$T/keep"
sed -i 's|location / {|location / { add_header X-Own 1;|' "$T/etc/real.conf"; $N -s reload; sleep 1; state > "$T/s1"; fail "headers hidden by a location block" f1 "previous deployment is back"
cp "$T/keep" "$T/etc/real.conf"; sed -i 's|server_name quantum.sister.now;|server_name quantum.sister.now sister.now;|; s|server_name sister.now;|server_name q3;|' "$T/etc/real.conf"; $N -s reload; sleep 1; state > "$T/s1"; fail "block shared with sister" f2 "shared with"
cp "$T/keep" "$T/etc/real.conf"; $N -s reload; sleep 1; state > "$T/s1"
sed -i 's|^NEEDED = .*|NEEDED = 2**60|' "$T/src/tools/deploy.py"; git -C "$T/src" update-index --assume-unchanged tools/deploy.py; fail "too little disk space" f3 "MiB free"; git -C "$T/src" update-index --no-assume-unchanged tools/deploy.py; git -C "$T/src" checkout -q tools/deploy.py
o=$(D install --commit $(echo $C | tr 0-9a-f 1-9a-f0) --backup "$T/f4"); has "another commit: stops" "$o" "another commit"
o=$(python3 -I "$T/src/tools/deploy.py" plan --webroot "$T/sister" --commit $C --nginx "$N" --scheme http --port :8098); has "sister's folder: stops" "$o" "belongs to another site"
D install --commit $C --backup "$T/b4" >/dev/null; echo x >> "$T/b4/files/index.html"; o=$(D rollback --backup "$T/b4"); has "altered backup: stops" "$o" "backup has changed"
$N -s stop; rm -rf "$T"; [ $bad = 0 ] && echo DEPLOY_REHEARSAL=PASS || { echo DEPLOY_REHEARSAL=FAIL; exit 1; }
