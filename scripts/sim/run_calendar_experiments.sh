#!/usr/bin/env bash
# Reruns every calendar experiment and rewrites docs/experiments/data/.
#
#   GODOT=/path/to/godot_console.exe bash scripts/sim/run_calendar_experiments.sh
#
# Env: GAMES (default 100) game seeds of LIVES_PER_GAME (20) lives per run,
# split over SHARDS (10) parallel processes; SURPRISE_SEEDS (500).
# Shard CSVs go to RAW (default .godot/calendar_experiments, gitignored).
# The ROLL_ON_DAY arm flips ScheduleWriters.SURPRISE_MODE for one run and
# restores the file on exit.
set -euo pipefail
cd "$(dirname "$0")/../.."

G=${GODOT:?set GODOT to the Godot 4.8 console executable}
GAMES=${GAMES:-100}
LIVES_PER_GAME=${LIVES_PER_GAME:-20}
SHARDS=${SHARDS:-10}
SURPRISE_SEEDS=${SURPRISE_SEEDS:-500}
RAW=${RAW:-.godot/calendar_experiments}
DATA=docs/experiments/data
SCENE=res://scenes/sim/CalendarExperiments.tscn
WRITERS=scripts/core/ScheduleWriters.gd

rm -rf "$RAW"
mkdir -p "$RAW"
RAW_ABS=$(cd "$RAW" && pwd -W 2>/dev/null || pwd)

# Godot's stdout goes to a file: a pipe slows the run many times over.
sim() { "$G" --headless --quiet --path . "$SCENE" --quit-after 5 -- "$@" >> "$RAW/godot.log" 2>&1; }

# shards TAG ARGS...: GAMES game seeds split over SHARDS processes.
shards() {
	local tag=$1; shift
	local per=$(( GAMES / SHARDS ))
	for i in $(seq 0 $(( SHARDS - 1 ))); do
		sim --mode=lives --games=$per --lives-per-game=$LIVES_PER_GAME --seed=$(( 1 + i * per )) \
			--out="$RAW_ABS/${tag}_s$i" "$@" &
	done
	wait
}

start=$(date +%s)
shards daily --policy=daily
shards weekly --policy=weekly
for order in resolve_before_tick age_after_resolve evolution_before_resolve week_before_resolve; do
	shards "order_$order" --order=$order
done
echo "lives runs: $(( $(date +%s) - start )) s"

surprise() {
	local mode=$1 per=$(( SURPRISE_SEEDS / SHARDS ))
	for i in $(seq 0 $(( SHARDS - 1 ))); do
		sim --mode=surprise --games=$per --seed=$(( 1 + i * per )) --out="$RAW_ABS/surprise_${mode}_s$i" &
	done
	wait
}
start=$(date +%s)
surprise PREROLL_SEASON
cp "$WRITERS" "$RAW/ScheduleWriters.gd.bak"
trap 'cp "$RAW/ScheduleWriters.gd.bak" "$WRITERS"' EXIT
sed -i 's/^const SURPRISE_MODE := SurpriseMode\.PREROLL_SEASON$/const SURPRISE_MODE := SurpriseMode.ROLL_ON_DAY/' "$WRITERS"
grep -q '^const SURPRISE_MODE := SurpriseMode.ROLL_ON_DAY$' "$WRITERS"
surprise ROLL_ON_DAY
cp "$RAW/ScheduleWriters.gd.bak" "$WRITERS"
echo "surprise runs: $(( $(date +%s) - start )) s"

sim --mode=summarize --in="$RAW_ABS" --out=res://$DATA/calendar_experiments.md \
	--merge=daily,weekly --merge-dir=res://$DATA
echo "summary: $DATA/calendar_experiments.md"
