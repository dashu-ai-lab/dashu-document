#!/usr/bin/env bash
set -euo pipefail

usage() {
  printf '%s\n' 'Usage: bash dashu-ai-document/deployment/run-local.sh <command>' \
    '       bash dashu-ai-document/deployment/run-local.sh managed-signin --resume <runtime-dir>' \
    'Commands: up, smoke, managed-signin, managed-signin-check, local-oidc, identity-managed, identity-managed-task, identity-password, identity-password-task, control-identity, control-managed, control, control-target, identity, governance.' \
    'identity-password-task: isolated password task admission; requires candidate 022, task BFF key and separately pinned Governance peer (not Worker execution).' \
    'identity-managed-task: opt-in local sign-in and task origin registration; requires the isolated migration and separate service peers.' \
    'managed-signin: supervise the complete local login stack; managed-signin-check starts and stops it for validation.' \
    'local-oidc, identity-managed and control-identity: real local sign-in only; require private local configuration.' \
    'up: start three loopback development APIs and keep them running in the foreground.' \
    'smoke: deploy, check probes and isolated v2 workflows, then stop all started APIs.' \
    'Other commands run one development API in the foreground, on loopback only.' \
    'control-managed: verified identity and real Governance task routes; requires configured TLS and issuer.' \
    'control and control-target are explicitly selected development fixtures, not managed backends.' \
    'Defaults: control 127.0.0.1:8081; identity 127.0.0.1:8083; governance 127.0.0.1:8092.'
}

if [[ $# -eq 1 && ( $1 == --help || $1 == -h ) ]]; then
  usage
  exit 0
fi
if [[ $# -ne 1 && ! ( $# -eq 3 && $1 == managed-signin && $2 == --resume && -n $3 ) ]]; then
  usage >&2
  exit 2
fi

deployment_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
root=$(cd -- "$deployment_dir/../.." && pwd -P)
services="$root/dashu-ai-services"

run_go() {
  local module="$services/$1"
  shift
  if [[ ! -f "$module/go.mod" ]]; then
    printf 'Missing service module: %s/go.mod\n' "$module" >&2
    exit 2
  fi
  exec go -C "$module" run "$@"
}
case "$1" in
  up|smoke)
    exec python3 "$deployment_dir/local-stack.py" "$1"
    ;;
  managed-signin)
    shift
    exec python3 "$deployment_dir/managed-signin.py" "$@"
    ;;
  managed-signin-check)
    exec python3 "$deployment_dir/managed-signin.py" --check
    ;;
  local-oidc)
    exec node "$deployment_dir/local-oidc/server.mjs"
    ;;
  identity-managed|identity-managed-task)
    : "${IDENTITY_PUBLIC_ORIGIN:?Set the local Identity HTTPS origin}"
    : "${IDENTITY_LOCAL_LISTEN:=127.0.0.1:18083}"
    if [[ $IDENTITY_PUBLIC_ORIGIN != "https://$IDENTITY_LOCAL_LISTEN" ]]; then
      printf '%s\n' 'Local Identity HTTPS origin must match the loopback listener.' >&2
      exit 2
    fi
    if [[ $1 == identity-managed-task ]]; then
      run_go access/dashu-identity ./cmd/identity-api -listen "$IDENTITY_LOCAL_LISTEN" \
        -enable-local-oidc-login -enable-session-exchange -enable-platform-verification \
        -enable-task-bff-credentials -enable-task-login-origins
    else
      run_go access/dashu-identity ./cmd/identity-api -listen "$IDENTITY_LOCAL_LISTEN" \
        -enable-local-oidc-login -enable-session-exchange -enable-platform-verification
    fi
    ;;
  identity-password|identity-password-task)
    : "${IDENTITY_PUBLIC_ORIGIN:?Set the local Identity HTTPS origin}"
    : "${IDENTITY_LOCAL_LISTEN:=127.0.0.1:55441}"
    if [[ $IDENTITY_PUBLIC_ORIGIN != "https://$IDENTITY_LOCAL_LISTEN" ]]; then
      printf '%s\n' 'Local Identity HTTPS origin must match the loopback listener.' >&2
      exit 2
    fi
    if [[ $1 == identity-password-task ]]; then
      run_go access/dashu-identity ./cmd/identity-api -listen "$IDENTITY_LOCAL_LISTEN" \
        -enable-local-password-login -enable-platform-verification -enable-task-bff-credentials -enable-task-login-origins
    else
      run_go access/dashu-identity ./cmd/identity-api -listen "$IDENTITY_LOCAL_LISTEN" \
        -enable-local-password-login -enable-platform-verification
    fi
    ;;
  control-identity)
    if [[ ${CONTROL_IDENTITY_ENVIRONMENT_REF-} != local-managed ]]; then
      printf '%s\n' 'control-identity requires CONTROL_IDENTITY_ENVIRONMENT_REF=local-managed.' >&2
      exit 2
    fi
    export CONTROL_MODE=identity-pilot
    export CONTROL_LISTEN_PORT=${CONTROL_LISTEN_PORT:-18081}
    run_go access/dashu-control-plane ./cmd/control-plane-api
    ;;
  control-managed)
    export CONTROL_MODE=task-bff-pilot
    run_go access/dashu-control-plane ./cmd/control-plane-api
    ;;
  control|control-target)
    if [[ -n ${CONTROL_DATABASE_URL+x} ]]; then
      printf '%s\n' 'Remove CONTROL_DATABASE_URL: the control plane does not use a database.' >&2
      exit 2
    fi
    for name in CONTROL_OWNER_TOKEN CONTROL_REVIEWER_TOKEN CONTROL_PUBLISHER_TOKEN; do
      role_value=${!name-}
      if [[ ${#role_value} -lt 24 ]]; then
        printf '%s requires a separate development token of at least 24 characters.\n' "$name" >&2
        exit 2
      fi
    done
    if [[ $1 == control-target ]]; then
      export CONTROL_MODE=local-target
    else
      export CONTROL_MODE=local-demo
    fi
    run_go access/dashu-control-plane ./cmd/control-plane-api
    ;;
  identity)
    run_go access/dashu-identity ./cmd/identity-api -listen 127.0.0.1:8083
    ;;
  governance)
    run_go governance/dashu-governance ./cmd/governance-api -local -addr 127.0.0.1:8092
    ;;
  *)
    usage >&2
    exit 2
    ;;
esac
