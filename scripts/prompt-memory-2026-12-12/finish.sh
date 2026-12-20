set -e
python3 analyze.py . "$1"
python3 compare.py "$1"
python3 export.py
python3 finalize.py > validation.txt
