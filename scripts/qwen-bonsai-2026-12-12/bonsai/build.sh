set -e
COPYFILE_DISABLE=1 tar czf wide.tgz source.tgz env.sh install.sh data.py
python3 remote.py new -s pivon-bonsai --gpu A100
python3 remote.py upload -s pivon-bonsai wide.tgz /wide.tgz
python3 remote.py exec -s pivon-bonsai -f boot.py
