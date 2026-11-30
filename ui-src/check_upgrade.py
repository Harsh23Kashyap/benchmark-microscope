from pathlib import Path
import json,hashlib,subprocess
R=Path(__file__).resolve().parents[1];s=json.loads((R/'experiments/budget-review-v2/original-file-seals.json').read_text())
for f,h in s['files'].items():
 assert hashlib.sha256((R/f).read_bytes()).hexdigest()==h,f
 assert hashlib.sha256(subprocess.check_output(['git','show','HEAD:'+f],cwd=R)).hexdigest()==s['git_blobs'][f],f
assert len(json.loads((R/'results/summary.json').read_text())['comparisons'])==90
print('All67 original local/Git files preserved;90 saved comparison rows.')
