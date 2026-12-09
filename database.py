from psycopg2 import pool, extras
from itertools import repeat, chain
from pathlib import Path
import jsonlines
import json
import os

connection_pool = pool.SimpleConnectionPool(1, 10, os.getenv("DB_DSN"))

conn = connection_pool.getconn()
cur = conn.cursor()

cur.execute("DROP TABLE IF EXISTS participants")
cur.execute(
    """
CREATE TABLE participants (
  competition_id TEXT,
  teams VARCHAR[]
)
"""
)


def loaderFn(path):
    try:
        with path.open() as handle:
            return (path, json.load(handle))
    except:
        return None


for path, competition in filter(
    None, map(loaderFn, sorted(Path("data/participants").glob("*.json")))
):
    print(path)
    data = list(
        map(
            lambda teams, competition_id: (competition_id, teams),
            competition["teams"],
            repeat(competition["competition_id"]),
        )
    )
    extras.execute_values(cur, "INSERT INTO participants VALUES %s", data)

cur.execute("DROP TABLE IF EXISTS registration")
cur.execute(
    """
CREATE TABLE registration (
  competition_id TEXT,
  label TEXT,
  slots INTEGER
)
"""
)

for path, competition in filter(
    None, map(loaderFn, sorted(Path("data/participants").glob("*.json")))
):
    data = [
        (
            competition["competition_id"],
            slot.get("label"),
            # some sources count past their quota, there is never less than 0 left
            max(0, slot["amount"]),
        )
        for slot in competition.get("slots", [])
    ]
    if data:
        extras.execute_values(cur, "INSERT INTO registration VALUES %s", data)

cur.execute("DROP TABLE IF EXISTS participants_history")
cur.execute(
    """
CREATE TABLE participants_history (
  competition_id TEXT,
  day DATE,
  count INTEGER
)
"""
)

# the number of registered participants at the end of each day, from the
# counts the collector appends to data/participants/counts.jsonl
counts = {}
with jsonlines.open(Path("data/participants/counts.jsonl")) as reader:
    for record in reader:
        if record.get("count") is None:
            continue
        # the last count of a day wins
        key = (record["competition"], record["date"][:10])
        if key not in counts or counts[key][0] <= record["date"]:
            counts[key] = (record["date"], record["count"])
extras.execute_values(
    cur,
    "INSERT INTO participants_history VALUES %s",
    [
        (competition_id, day, count)
        for (competition_id, day), (_, count) in counts.items()
    ],
)

cur.execute("DROP TABLE IF EXISTS results")
cur.execute(
    """
CREATE TABLE results (
  competition_id TEXT,
  duration TEXT,
  type TEXT,
  names VARCHAR[],
  ranks JSON
)
"""
)


def computeRank(record):
    def mapper(item):
        (type, rank) = item
        return [{"type": type, "rank": rank, "label": record.get(type)}]

    return list(chain.from_iterable(map(mapper, record.get("rank", {}).items())))


for path in sorted(
    filter(lambda path: path.stat().st_size > 1, Path("data/results").glob("*.jsonl"))
):
    print(path)
    with jsonlines.open(path.resolve()) as reader:
        data = list(
            map(
                lambda record: (
                    record["competition_id"],
                    record["duration"],
                    record["type"],
                    record["names"],
                    json.dumps(computeRank(record)),
                ),
                reader,
            )
        )
        extras.execute_values(cur, "INSERT INTO results VALUES %s", data)

conn.commit()

cur.close()
connection_pool.closeall()
