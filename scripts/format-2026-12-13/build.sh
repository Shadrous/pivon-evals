set -e
COPYFILE_DISABLE=1 tar czf wide.tgz before.tgz source.tgz env.sh install.sh
python3 remote.py new -s pivon-next --gpu L4
python3 remote.py upload -s pivon-next wide.tgz /wide.tgz
python3 remote.py exec -s pivon-next -f boot.py
