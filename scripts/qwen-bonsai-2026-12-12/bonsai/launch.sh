set -e
COPYFILE_DISABLE=1 tar czf scripts.tgz replay.json parquet.py twins.py worker.py mini.py tasks.py fileset.py suite.py run.sh snap.py schedule.sh
python3 remote.py upload -s pivon-bonsai scripts.tgz /scripts.tgz
python3 remote.py exec -s pivon-bonsai -f start.py
