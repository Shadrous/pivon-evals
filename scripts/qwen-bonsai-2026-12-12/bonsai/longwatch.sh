for i in {1..1500}; do
 date
 if colab download -s pivon-bonsai /records.tgz next.tgz >/dev/null 2>&1; then
  mv next.tgz records.tgz
  tar xOf records.tgz run.log|tail -2
  if tar xOf records.tgz run.log |grep -q '^done'; then break; fi
 else echo interrupted; fi
 sleep 35
done
