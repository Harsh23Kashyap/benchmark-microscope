"""Build a budget review around checked saved measurements."""
from pathlib import Path
import subprocess,tempfile,shutil,json,hashlib,base64,sys
R=Path(__file__).resolve().parents[1];S=R/'site-v2'
if S.exists():shutil.rmtree(S)
S.mkdir()
with tempfile.TemporaryDirectory(prefix='budget-original-') as directory:
 t=Path(directory)
 for name in subprocess.check_output(['git','ls-files','-z'],cwd=R).decode().split('\0'):
  if not name or name.startswith(('ui-src/','experiments/budget-review-v2/')):continue
  p=t/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(subprocess.check_output(['git','show','HEAD:'+name],cwd=R))
 subprocess.run([sys.executable,'website/build.py'],cwd=t,check=True)
 shutil.copytree(t/'website/dist',S/'original')
 (S/'original/.nojekyll').unlink(missing_ok=True)
 shutil.copytree(t/'website/fonts',S/'fonts')
summary_bytes=(R/'results/summary.json').read_bytes();summary=json.loads(summary_bytes)
data={'schema':1,'summary':{'comparisons':summary['comparisons'],'primary':summary['primary']},'summary_sha256':hashlib.sha256(summary_bytes).hexdigest(),'protocol_sha256':hashlib.sha256((R/'PROTOCOL.md').read_bytes()).hexdigest()}
raw=(json.dumps(data,separators=(',',':'),allow_nan=False)+'\n').encode();(S/'data.json').write_bytes(raw)
sha=hashlib.sha256(raw).hexdigest();js=(R/'ui-src/review.mjs').read_bytes();integrity='sha256-'+base64.b64encode(hashlib.sha256(js).digest()).decode()
html=(R/'ui-src/template.html').read_text().replace('<!--CSS-->',(R/'website/style.css').read_text()+(R/'ui-src/review.css').read_text()).replace('<!--EDITOR-->',(R/'website/editor.html').read_text()).replace('EVIDENCE_SHA',sha).replace('REVIEW_INTEGRITY',integrity)
(S/'index.html').write_text(html);(S/'review.mjs').write_bytes(js)
shutil.copy(R/'ui-src/budget-model.mjs',S/'budget-model.mjs')
print('Built90 saved budget comparison rows; SHA',sha)
