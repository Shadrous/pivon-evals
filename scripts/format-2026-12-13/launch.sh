set -e
COPYFILE_DISABLE=1 tar czf scripts.tgz worker.py fileset.py run.sh snap.py schedule.sh
python3 remote.py upload -s pivon-next scripts.tgz /scripts.tgz
python3 remote.py exec -s pivon-next -f start.py
