import subprocess,requests,os
os.chdir('/content')
if os.path.exists("build.log"): print("Already booted"); raise SystemExit(0)
def bg(cmd,name):
 return subprocess.Popen(['bash','-ec',cmd],stdout=open(name,'w'),stderr=subprocess.STDOUT,start_new_session=True)
subprocess.run('tar xzf /wide.tgz',shell=True,check=True)
jobs=[bg('bash -e install.sh','build.log'),bg("python data.py","data.log")]
models=[('https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF/resolve/28a7093cc25bc151cc2b284c5570f12ce343fdcf/Ternary-Bonsai-2.5-27B-Q2_0.gguf', '84496171ca79d4d33fb45612a2afd8303ec494baf916281023b7dc9cb3b3b9fa')]
for url,sha in models[:1]:
 name=url.split('/')[-1]
 if name.startswith('Ternary'):
  print(name)
  bg(f'curl --retry 3 -fsSL "{url}" -o {name} && echo "{sha}  {name}" | sha256sum -c -',name+'.log')
for prefix,sha in [('','dd2231d2708a17d8f5e1b0455017d3cb7f446281607eaaece3935882e172a299'),('cudart-','57c1f0e468422671fd49f88eb4fe444b0272a5977db23f31374250f7f08e180b')]:
 f=prefix+'llama-b12387-bin-ubuntu-cuda-12.8-x64.tar.gz'
 bg(f'curl -fsSL --retry 3 https://github.com/ggml-org/llama.cpp/releases/download/b12387/{f} -o {f} && echo "{sha}  {f}" | sha256sum -c - && mkdir {prefix}lib && tar xzf {f} -C {prefix}lib',prefix+'lib.log')
bg("""mkdir -p emb
for f in tokenizer.json onnx/model_quantized.onnx; do curl -fsSL --retry 2 https://huggingface.co/Xenova/paraphrase-multilingual-MiniLM-L12-v2/resolve/main/$f -o emb/${f##*/}; done
sha256sum emb/*""","emb.log")
print(subprocess.getoutput('nvidia-smi --query-gpu=name,memory.total --format=csv; ls -l'))
p=bg("pip -q install --target /content/ms mini-swe-agent==2.4.6","pip.log")
