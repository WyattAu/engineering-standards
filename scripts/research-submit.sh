#!/usr/bin/env bash
# research-submit.sh: the research VM split (QUANT-WORKSHOP-ROADMAP Q9-1).
#
# Interactive work stays local. Batch research goes to hosting01 and comes
# back through a per-job queue directory. The split rule:
#
#   interactive, under ~2 minutes, single core   -> stay local
#   2 to 5 minutes                               -> local unless it fans out
#   over ~5 minutes, or multi-core / memory-heavy -> submit remotely
#   (grids, Monte Carlo sweeps, and training runs are remote by definition)
#
# Transport: repo-backed work travels by git push + ssh pull (the AGENTS
# compute-offloading rule) so the remote tree is exactly one commit; data
# and dirty working trees travel by rsync.
#
# Layout:
#   ${RESEARCH_HOME:-~/.local/share/research}/queue/<job>/    local record
#   ${RESEARCH_HOME:-~/.local/share/research}/results/<job>/  fetched artifacts
#   hosting01:/var/tmp/research/<job>/                        remote workdir
#
# Usage:
#   research-submit.sh submit [--name JOB] [--repo DIR] [--data PATH]...
#                             [--sync auto|rsync|git] [--host USER@HOST]
#                             [--dry-run] -- CMD...
#   research-submit.sh status [--porcelain]
#   research-submit.sh fetch [--force] JOB
#   research-submit.sh clean [--days N] [--dry-run] [--remote]
#   research-submit.sh self-test
#
# `--host local` runs the whole queue on this machine instead of hosting01
# (same code paths, used to test the lifecycle offline).
#
# Environment: RESEARCH_HOME, RESEARCH_HOST, RESEARCH_REMOTE_ROOT,
#              RESEARCH_SSH_KEY.
#
# Exit: 0 success, 1 operational failure, 2 usage error.

set -euo pipefail

RESEARCH_HOME=${RESEARCH_HOME:-$HOME/.local/share/research}
QUEUE_DIR=$RESEARCH_HOME/queue
RESULTS_DIR=$RESEARCH_HOME/results
HOST=${RESEARCH_HOST:-root@192.168.0.120}
REMOTE_ROOT=${RESEARCH_REMOTE_ROOT:-/var/tmp/research}
SSH_KEY=${RESEARCH_SSH_KEY:-$HOME/.config/opencode/keys/hosting01-deploy-ed25519}

SSH_OPTS=(-o BatchMode=yes -o ConnectTimeout=8 -o StrictHostKeyChecking=accept-new)
if [ -f "$SSH_KEY" ]; then
  SSH_OPTS=(-i "$SSH_KEY" "${SSH_OPTS[@]}")
fi
# The rsync transport string; the key path is expected to have no spaces.
RSYNC_SSH="ssh ${SSH_OPTS[*]}"

die()  { printf 'research-submit: %s\n' "$1" >&2; exit 2; }
fail() { printf 'research-submit: %s\n' "$1" >&2; exit 1; }
warn() { printf 'research-submit: warning: %s\n' "$1" >&2; }

usage() {
  sed -n '/^# Usage:/,/^# Exit:/p' "$0" | sed 's/^# \{0,1\}//'
}

now_iso() { date -u +%Y-%m-%dT%H:%M:%SZ; }

# Job names become remote directory names: keep them to a safe alphabet.
sanitize() {
  printf '%s' "$1" | tr -c 'A-Za-z0-9._-' '-' | sed 's/-\{2,\}/-/g; s/^-//; s/-$//'
}

# Remote paths are embedded in single-quoted ssh commands.
assert_no_quote() {
  case $1 in
    *"'"*) die "single quote in path is not supported: $1" ;;
  esac
}

remote_exec() { # remote_exec HOST COMMAND
  if [ "$1" = local ]; then bash -c "$2"; else ssh "${SSH_OPTS[@]}" "$1" "$2"; fi
}

remote_path() { # remote_path HOST PATH -> rsync destination
  if [ "$1" = local ]; then printf '%s' "$2"; else printf '%s:%s' "$1" "$2"; fi
}

# The probe is the state machine: it reads a job directory and prints
# name<TAB>state<TAB>pid<TAB>exit. State precedence is exit marker, then a
# live pid, then a log without a marker (the process died unrecorded),
# then nothing (queued, never started).
PROBE_SH=$(cat <<'EOF'
root=$1
for d in "$root"/*/; do
  [ -d "$d" ] || continue
  n=${d%/}; n=${n##*/}
  pid=""
  [ -s "$d/pid" ] && pid=$(cat "$d/pid")
  ec=""; have_ec=0
  if [ -f "$d/exit_code" ]; then ec=$(cat "$d/exit_code"); have_ec=1; fi
  if [ "$have_ec" = 1 ]; then
    if [ "$ec" = 0 ]; then st=done; else st=failed; fi
  elif [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null; then
    st=running
  elif [ -f "$d/log" ]; then
    st=failed
  else
    st=queued
  fi
  printf '%s\t%s\t%s\t%s\n' "$n" "$st" "$pid" "$ec"
done
EOF
)

probe_root() { bash -s -- "$1" <<< "$PROBE_SH"; }

probe_host() { # probe_host HOST
  assert_no_quote "$REMOTE_ROOT"
  if [ "$1" = local ]; then
    bash -s -- "$REMOTE_ROOT" <<< "$PROBE_SH"
  else
    ssh "${SSH_OPTS[@]}" "$1" "bash -s -- '$REMOTE_ROOT'" <<< "$PROBE_SH"
  fi
}

job_state() { # job_state HOST JOB -> prints state or nothing
  local out
  out=$(probe_host "$1" 2>/dev/null) || return 0
  awk -F '\t' -v j="$2" '$1 == j { print $2 }' <<< "$out"
}

format_age() { # seconds -> 12s / 5m / 3h / 2d
  local s=$1
  if   [ "$s" -lt 60 ];    then printf '%ss' "$s"
  elif [ "$s" -lt 3600 ];  then printf '%sm' "$((s / 60))"
  elif [ "$s" -lt 86400 ]; then printf '%sh' "$((s / 3600))"
  else                         printf '%sd' "$((s / 86400))"
  fi
}

job_age_seconds() { # job_age_seconds JOBDIR
  local epoch now
  epoch=$(cat "$1/created_epoch" 2>/dev/null || stat -c %Y "$1")
  now=$(date +%s)
  printf '%s' "$(( now - epoch ))"
}

# ---------------------------------------------------------------- submit

cmd_submit() {
  local name="" repo=$PWD sync=auto host=$HOST dry=0
  local -a data=()
  while [ $# -gt 0 ]; do
    case $1 in
      --name) [ $# -ge 2 ] || die "--name needs a value"; name=$2; shift 2 ;;
      --repo) [ $# -ge 2 ] || die "--repo needs a value"; repo=$2; shift 2 ;;
      --data) [ $# -ge 2 ] || die "--data needs a value"; data+=("$2"); shift 2 ;;
      --sync) [ $# -ge 2 ] || die "--sync needs a value"; sync=$2; shift 2 ;;
      --host) [ $# -ge 2 ] || die "--host needs a value"; host=$2; shift 2 ;;
      --dry-run) dry=1; shift ;;
      --) shift; break ;;
      -*) die "submit: unknown option $1" ;;
      *) break ;;
    esac
  done
  [ $# -gt 0 ] || die "submit needs a command: submit [opts] -- CMD..."
  local cmd="$*"

  [ -d "$repo" ] || die "repo dir not found: $repo"
  repo=$(cd "$repo" && pwd)

  local repo_root="" commit="" branch="" url=""
  if repo_root=$(git -C "$repo" rev-parse --show-toplevel 2>/dev/null); then
    commit=$(git -C "$repo_root" rev-parse HEAD)
    branch=$(git -C "$repo_root" rev-parse --abbrev-ref HEAD)
    url=$(git -C "$repo_root" remote get-url origin 2>/dev/null || true)
  fi

  [ -n "$name" ] || name="job-$(date -u +%Y%m%d-%H%M%S)"
  name=$(sanitize "$name")
  [ -n "$name" ] || die "job name is empty after sanitizing"
  local jobdir=$QUEUE_DIR/$name
  [ -e "$jobdir" ] && die "job already exists: $name"

  if [ "$sync" = auto ]; then
    if [ -n "$url" ] && [ -n "$repo_root" ] && [ "$branch" != HEAD ] \
       && [ -z "$(git -C "$repo_root" status --porcelain)" ]; then
      sync=git
    else
      sync=rsync
    fi
  fi
  [ "$sync" = git ] && { [ -n "$url" ] && [ -n "$repo_root" ] || die "git sync needs a git repo with an origin remote"; }
  [ "$sync" = rsync ] || [ "$sync" = git ] || die "sync must be auto, rsync, or git"

  local rdir=$REMOTE_ROOT/$name
  local workdir
  if [ "$sync" = git ] && [ "$host" != local ]; then
    workdir=/root/src/$(basename "$repo_root")
  else
    workdir=$rdir/src
  fi
  assert_no_quote "$rdir"
  assert_no_quote "$workdir"

  if [ $dry -eq 1 ]; then
    printf 'job:      %s\nhost:     %s\nsync:     %s\nremote:   %s\nworkdir:  %s\nrepo:     %s\ncommit:   %s\ncommand:  %s\n' \
      "$name" "$host" "$sync" "$rdir" "$workdir" "${repo_root:-none}" "${commit:-none}" "$cmd"
    return 0
  fi

  mkdir -p "$jobdir"
  printf '%s\n' "$cmd" > "$jobdir/cmd"
  now_iso > "$jobdir/created"
  date +%s > "$jobdir/created_epoch"
  printf '%s\n' "$host" > "$jobdir/host"
  printf '%s\n' "$sync" > "$jobdir/sync"
  printf '%s\n' "$rdir" > "$jobdir/remote_dir"
  printf 'repo=%s commit=%s branch=%s remote=%s\n' \
    "${repo_root:-none}" "${commit:-none}" "${branch:-none}" "${url:-none}" > "$jobdir/origin"

  # The runner writes its own pid (setsid may fork), the exit marker, and
  # the log; the output directory is exported as RESEARCH_OUT.
  cat > "$jobdir/run.sh" <<'RUN'
#!/usr/bin/env bash
# generated by research-submit.sh: run one queued research job
JOBDIR=$(cd "$(dirname "$0")" && pwd)
echo $$ > "$JOBDIR/pid"
mkdir -p "$JOBDIR/output"
cd "$1" || { echo 127 > "$JOBDIR/exit_code"; exit 127; }
export RESEARCH_OUT="$JOBDIR/output"
export RESEARCH_JOBDIR="$JOBDIR"
bash -c "$(cat "$JOBDIR/cmd")" > "$JOBDIR/log" 2>&1
echo $? > "$JOBDIR/exit_code"
RUN
  chmod +x "$jobdir/run.sh"

  remote_exec "$host" "mkdir -p '$rdir'" || fail "cannot reach $host"

  if [ "$sync" = git ]; then
    git -C "$repo_root" push origin "HEAD:$branch" >/dev/null 2>&1 \
      || fail "git push failed (is $branch pushed?)"
    remote_exec "$host" "if [ -d '$workdir/.git' ]; then git -C '$workdir' fetch -q origin && git -C '$workdir' checkout -q '$commit'; else git clone -q '$url' '$workdir' && git -C '$workdir' checkout -q '$commit'; fi" \
      || fail "remote checkout of $commit failed"
  else
    remote_exec "$host" "mkdir -p '$rdir/src'"
    rsync -az -e "$RSYNC_SSH" \
      --exclude .git --exclude target --exclude node_modules --exclude dist \
      --exclude build --exclude .venv --exclude venv --exclude __pycache__ \
      --exclude .mypy_cache --exclude .pytest_cache --exclude .ruff_cache \
      "$repo/" "$(remote_path "$host" "$rdir/src/")" || fail "rsync of the source tree failed"
  fi

  local p
  for p in "${data[@]}"; do
    [ -e "$p" ] || die "data path not found: $p"
    remote_exec "$host" "mkdir -p '$rdir/data'"
    rsync -az -e "$RSYNC_SSH" "$p" "$(remote_path "$host" "$rdir/data/")" || fail "rsync of data $p failed"
  done

  rsync -az -e "$RSYNC_SSH" "$jobdir/cmd" "$jobdir/run.sh" "$(remote_path "$host" "$rdir/")" \
    || fail "rsync of the job files failed"

  local launch pid
  launch="cd '$rdir' && { setsid nohup bash run.sh '$workdir' >/dev/null 2>&1 </dev/null & } ; i=0; while [ ! -s pid ] && [ \$i -lt 50 ]; do sleep 0.1; i=\$((i+1)); done; cat pid 2>/dev/null || true"
  pid=$(remote_exec "$host" "$launch") || fail "launch failed"
  printf '%s\n' "$pid" > "$jobdir/pid"
  printf 'submitted %s -> %s:%s (pid %s)\n' "$name" "$host" "$rdir" "${pid:-?}"
}

# ---------------------------------------------------------------- status

cmd_status() {
  local porcelain=0
  while [ $# -gt 0 ]; do
    case $1 in
      --porcelain) porcelain=1; shift ;;
      *) die "status: unknown argument $1" ;;
    esac
  done

  if [ ! -d "$QUEUE_DIR" ]; then
    printf 'no jobs under %s\n' "$QUEUE_DIR"
    return 0
  fi

  local d n h
  declare -A HOSTS=() PROBEOUT=() RSTATE=() RPID=() REXIT=()
  for d in "$QUEUE_DIR"/*/; do
    [ -d "$d" ] || continue
    n=$(basename "$d")
    h=$(cat "$d/host" 2>/dev/null || printf '%s' "$HOST")
    HOSTS[$h]=1
  done
  for h in "${!HOSTS[@]}"; do
    if out=$(probe_host "$h" 2>/dev/null); then
      PROBEOUT[$h]=$out
    else
      PROBEOUT[$h]=""
      warn "host unreachable: $h"
    fi
    while IFS=$'\t' read -r n st pid ec; do
      [ -n "${n:-}" ] || continue
      RSTATE[$n]=$st; RPID[$n]=$pid; REXIT[$n]=$ec
    done <<< "${PROBEOUT[$h]}"
  done

  [ $porcelain -eq 1 ] || printf '%-30s %-9s %-6s %-8s %s\n' JOB STATE AGE PID EXIT
  local st pid ec age rdir
  for d in "$QUEUE_DIR"/*/; do
    [ -d "$d" ] || continue
    n=$(basename "$d")
    age=$(format_age "$(job_age_seconds "$d")")
    if [ -n "${RSTATE[$n]:-}" ]; then
      st=${RSTATE[$n]}; pid=${RPID[$n]:-}; ec=${REXIT[$n]:-}
    else
      st=unknown; pid=$(cat "$d/pid" 2>/dev/null || true); ec=""
    fi
    if [ $porcelain -eq 1 ]; then
      printf '%s\t%s\t%s\t%s\t%s\n' "$n" "$st" "$pid" "$ec" "$age"
    else
      printf '%-30s %-9s %-6s %-8s %s\n' "$n" "$st" "$age" "${pid:--}" "${ec:--}"
      if [ "$st" = running ]; then
        h=$(cat "$d/host" 2>/dev/null || printf '%s' "$HOST")
        rdir=$(cat "$d/remote_dir" 2>/dev/null || printf '%s' "$REMOTE_ROOT/$n")
        ssh "${SSH_OPTS[@]}" "$h" "tail -n 5 '$rdir/log' 2>/dev/null || true" | sed 's/^/    | /'
      fi
    fi
  done
}

# ---------------------------------------------------------------- fetch

cmd_fetch() {
  local force=0 job=""
  while [ $# -gt 0 ]; do
    case $1 in
      --force) force=1; shift ;;
      -*) die "fetch: unknown option $1" ;;
      *) job=$1; shift ;;
    esac
  done
  [ -n "$job" ] || die "fetch needs a job name"

  local jobdir=$QUEUE_DIR/$job
  [ -d "$jobdir" ] || die "unknown job: $job"
  local host rdir st dest tmp
  host=$(cat "$jobdir/host" 2>/dev/null || printf '%s' "$HOST")
  rdir=$(cat "$jobdir/remote_dir" 2>/dev/null || printf '%s' "$REMOTE_ROOT/$job")
  st=$(job_state "$host" "$job")
  case $st in
    done|failed) ;;
    *) [ $force -eq 1 ] || die "job $job is ${st:-unknown}; use --force to pull anyway" ;;
  esac

  dest=$RESULTS_DIR/$job
  tmp=$RESULTS_DIR/.$job.tmp
  rm -rf "$tmp"
  mkdir -p "$tmp"
  rsync -az -e "$RSYNC_SSH" \
    --include 'output/***' --include 'log' --include 'exit_code' \
    --include 'cmd' --include 'run.sh' --include 'pid' --exclude '*' \
    "$(remote_path "$host" "$rdir/")" "$tmp/" || fail "fetch failed"
  now_iso > "$tmp/fetched_at"
  rm -rf "$dest"
  mv "$tmp" "$dest"
  printf 'fetched %s -> %s\n' "$job" "$dest"
}

# ---------------------------------------------------------------- clean

cmd_clean() {
  local days=14 dry=0 remote=0
  while [ $# -gt 0 ]; do
    case $1 in
      --days) [ $# -ge 2 ] || die "--days needs a value"; days=$2; shift 2 ;;
      --dry-run) dry=1; shift ;;
      --remote) remote=1; shift ;;
      *) die "clean: unknown argument $1" ;;
    esac
  done
  case $days in ''|*[!0-9]*) die "--days must be a number" ;; esac

  local now cutoff d job epoch age_s st host rdir
  now=$(date +%s)
  cutoff=$(( days * 86400 ))

  if [ -d "$QUEUE_DIR" ]; then
    for d in "$QUEUE_DIR"/*/; do
      [ -d "$d" ] || continue
      job=$(basename "$d")
      epoch=$(cat "$d/created_epoch" 2>/dev/null || stat -c %Y "$d")
      age_s=$(( now - epoch ))
      [ "$age_s" -gt "$cutoff" ] || continue
      if [ ! -d "$RESULTS_DIR/$job" ]; then
        host=$(cat "$d/host" 2>/dev/null || printf '%s' "$HOST")
        st=$(job_state "$host" "$job")
        case $st in
          done|failed) ;;
          *) printf 'skip %s: state %s\n' "$job" "${st:-unknown}"; continue ;;
        esac
      fi
      if [ $dry -eq 1 ]; then
        printf 'would remove queue/%s\n' "$job"
      else
        rm -rf "$d"
        printf 'removed queue/%s\n' "$job"
      fi
      if [ $remote -eq 1 ] && [ -d "$RESULTS_DIR/$job" ]; then
        rdir=$(cat "$d/remote_dir" 2>/dev/null || printf '%s' "$REMOTE_ROOT/$job")
        host=$(cat "$d/host" 2>/dev/null || printf '%s' "$HOST")
        # only a fetched job's remote workdir is safe to delete
        if [ $dry -eq 1 ]; then
          printf 'would remove %s:%s\n' "$host" "$rdir"
        else
          remote_exec "$host" "rm -rf '$rdir'" && printf 'removed %s:%s\n' "$host" "$rdir"
        fi
      fi
    done
  fi

  if [ -d "$RESULTS_DIR" ]; then
    for d in "$RESULTS_DIR"/*/; do
      [ -d "$d" ] || continue
      epoch=$(stat -c %Y "$d")
      [ $(( now - epoch )) -gt "$cutoff" ] || continue
      if [ $dry -eq 1 ]; then
        printf 'would remove results/%s\n' "$(basename "$d")"
      else
        rm -rf "$d"
        printf 'removed results/%s\n' "$(basename "$d")"
      fi
    done
  fi
}

# ---------------------------------------------------------------- self-test

cmd_self_test() (
  local tmp
  tmp=$(mktemp -d)
  trap 'rm -rf "$tmp"' EXIT

  # A dead pid: start something, kill it, reap it.
  local dead
  sleep 30 & dead=$!
  kill "$dead" 2>/dev/null || true
  wait "$dead" 2>/dev/null || true

  mkdir -p "$tmp/1-done" "$tmp/2-failed" "$tmp/3-lost" "$tmp/4-queued" "$tmp/5-running"
  printf 'ok\n' > "$tmp/1-done/log";        printf '0\n' > "$tmp/1-done/exit_code"; printf '%s\n' "$dead" > "$tmp/1-done/pid"
  printf 'boom\n' > "$tmp/2-failed/log";    printf '3\n' > "$tmp/2-failed/exit_code"
  printf 'died\n' > "$tmp/3-lost/log";      printf '%s\n' "$dead" > "$tmp/3-lost/pid"
  printf '%s\n' "$$" > "$tmp/5-running/pid"

  local expected got
  expected=$(printf '1-done\tdone\t0\n2-failed\tfailed\t3\n3-lost\tfailed\t\n4-queued\tqueued\t\n5-running\trunning\t')
  got=$(probe_root "$tmp" | cut -f1,2,4)

  if [ "$expected" != "$got" ]; then
    printf 'self-test FAILED\n--- expected\n%s\n--- got\n%s\n' "$expected" "$got" >&2
    return 1
  fi
  printf 'self-test: 5 fixtures (done, failed, lost, queued, running) -> OK\n'
)

# ---------------------------------------------------------------- dispatch

case ${1:-} in
  submit)    shift; cmd_submit "$@" ;;
  status)    shift; cmd_status "$@" ;;
  fetch)     shift; cmd_fetch "$@" ;;
  clean)     shift; cmd_clean "$@" ;;
  self-test) shift; cmd_self_test "$@" ;;
  -h|--help|"") usage ;;
  *) usage >&2; exit 2 ;;
esac
