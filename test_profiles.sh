#!/usr/bin/env bash
# Robust test runner for rapid-fire profiles
cd /Users/tacoda/tacoda/rapid-fire

START=${1:-1}
END=${2:-10}
WAIT_START=${3:-10}

PASS=0; FAIL=0; FAILED=""

for i in $(seq $START $END); do
    PROF_DIR=$(ls -d profiles/$(printf "%02d" $i)-* 2>/dev/null | head -1)
    [ -z "$PROF_DIR" ] && continue
    PROF_NAME=$(basename "$PROF_DIR")

    # Kill any existing engine
    timeout 3 iii kill --port 49134 >/dev/null 2>&1 || true
    timeout 3 iii kill --orphans >/dev/null 2>&1 || true
    sleep 1

    ./switch $i > /dev/null 2>&1
    iii compose --up > /tmp/iii_test_$i.log 2>&1 &

    # Wait for engine with retry (two rounds: slow builds like cargo get a second, longer chance)
    READY=0
    for round in 1 2; do
      ROUND_WAIT=$WAIT_START; [ $round -eq 2 ] && ROUND_WAIT=$((WAIT_START * 2))
      for attempt in $(seq 1 $ROUND_WAIT); do
        sleep 1
        RESULT=$(timeout 3 iii call engine::functions::list --json '{}' 2>&1)
        if echo "$RESULT" | python3 -c "import sys,json; d=json.load(sys.stdin); sys.exit(0 if d.get('functions') else 1)" 2>/dev/null; then
            READY=1
            break
        fi
      done
      [ "$READY" = "1" ] && break
      # engine may have died (e.g. build still running) — restart compose once
      if [ $round -eq 1 ]; then
        timeout 3 iii kill --port 49134 >/dev/null 2>&1 || true
        sleep 1
        iii compose --up >> /tmp/iii_test_$i.log 2>&1 &
      fi
    done

    if [ "$READY" = "1" ]; then
        # Count registered functions
        FUNCS=$(echo "$RESULT" | python3 -c "import sys,json; d=json.load(sys.stdin); print(len(d.get('functions',[])))" 2>/dev/null)
        echo "  PASS: $PROF_NAME ($FUNCS functions registered)"
        PASS=$((PASS + 1))
    else
        echo "  FAIL: $PROF_NAME (engine not ready after ${WAIT_START}s)"
        FAIL=$((FAIL + 1))
        FAILED="$FAILED $PROF_NAME"
    fi

    timeout 3 iii kill --port 49134 >/dev/null 2>&1 || true
    sleep 1
done

echo ""
echo "Results: $PASS passed, $FAIL failed"
[ -n "$FAILED" ] && echo "Failed:$FAILED"
