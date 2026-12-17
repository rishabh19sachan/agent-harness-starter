#!/usr/bin/env bash
# One-shot verification: unit tests, docker sandbox, isolation, real model.
# Usage: ./scripts/verify.sh            (auto-detects model at LLM_BASE_URL)
#        LLM_MODEL=my-model ./scripts/verify.sh
set -u
cd "$(dirname "$0")/.."

export LLM_BASE_URL="${LLM_BASE_URL:-http://localhost:11434/v1}"
export LLM_API_KEY="${LLM_API_KEY:-none}"
PASS=0; FAIL=0; SKIP=0
result() { if [ "$2" = PASS ]; then PASS=$((PASS+1)); elif [ "$2" = SKIP ]; then SKIP=$((SKIP+1)); else FAIL=$((FAIL+1)); fi; printf '%-34s %s\n' "$1" "$2"; }

echo "== 0. Unit tests"
python3 -m unittest discover -s tests >/tmp/verify0.log 2>&1 && result "0 unit tests" PASS || result "0 unit tests" FAIL

if ! docker info >/dev/null 2>&1; then
  result "A docker sandbox (mock LLM)" SKIP; result "B sandbox isolation" SKIP
  echo "   docker not usable (daemon down or user not in docker group)"
else
  docker image inspect python:3.12-slim >/dev/null 2>&1 || docker pull -q python:3.12-slim >/dev/null

  echo "== A. Docker sandbox with mock LLM"
  rm -rf workspace
  python3 main.py --sandbox docker >/tmp/verifyA.log 2>&1
  grep -q "status=succeeded" /tmp/verifyA.log && result "A docker sandbox (mock LLM)" PASS || result "A docker sandbox (mock LLM)" FAIL

  echo "== B. Sandbox isolation"
  python3 - >/tmp/verifyB.log 2>&1 <<'EOF'
import sys; sys.path.insert(0, ".")
from harness.sandbox import Sandbox
s = Sandbox("workspace", mode="docker")
net = s.run("python3 -c \"import urllib.request; urllib.request.urlopen('https://pypi.org', timeout=5)\"")
fs = s.run("touch /etc/x")
sys.exit(0 if not net.startswith("exit=0") and not fs.startswith("exit=0") else 1)
EOF
  [ $? -eq 0 ] && result "B sandbox isolation (net+rootfs)" PASS || result "B sandbox isolation (net+rootfs)" FAIL
fi

echo "== C. Real model at $LLM_BASE_URL"
if [ -z "${LLM_MODEL:-}" ]; then
  LLM_MODEL=$(curl -s -m 5 -H "Authorization: Bearer $LLM_API_KEY" "$LLM_BASE_URL/models" \
    | python3 -c "import sys,json; print(json.load(sys.stdin)['data'][0]['id'])" 2>/dev/null)
fi
if [ -z "${LLM_MODEL:-}" ]; then
  result "C real model" SKIP; echo "   no model found at $LLM_BASE_URL (set LLM_BASE_URL / LLM_MODEL)"
else
  export LLM_MODEL; echo "   model: $LLM_MODEL"
  SBX=local; docker info >/dev/null 2>&1 && SBX=docker
  rm -rf workspace
  python3 main.py --llm openai --sandbox "$SBX" --approval deny >/tmp/verifyC.log 2>&1
  grep -q "status=succeeded" /tmp/verifyC.log && result "C real model ($SBX sandbox)" PASS || result "C real model ($SBX sandbox)" FAIL
fi

echo; echo "PASS=$PASS FAIL=$FAIL SKIP=$SKIP   (logs: /tmp/verify{0,A,B,C}.log)"
[ "$FAIL" -eq 0 ]
