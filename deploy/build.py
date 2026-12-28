"""Build a minimal deployment outside the repo, excluding local models and secrets."""
from pathlib import Path
from shutil import copyfile
import json, sys

root = Path(__file__).resolve().parents[1]
target = Path(sys.argv[1]).resolve()
if target == root or root in target.parents:
    raise SystemExit('Choose a separate staging directory.')
public = target/'public'
for folder in (public, target/'api', target/'trustmesh'):
    folder.mkdir(exist_ok=True, parents=True)
for file in [root/'app.py',root/'requirements.txt',*root.glob('trustmesh/*.py')]:
    copyfile(file, target/file.relative_to(root))
copyfile(root/'deploy/index.py',target/'api/index.py')
copyfile(root/'deploy/cloud.js',public/'cloud.js')
for file in [root/'fictional-penguins.csv', root/'assets/studio.jpg', root/'assets/manrope.woff2',*root.glob('*.css')]:
    copyfile(file,public/file.name)
rewrites=[]
for name in ('holdout','streams','summary','validation','outages','learning'):
    copyfile(root/'evidence'/(name+'.json'),public/(name+'.json'))
    rewrites.append(dict(source='/'+name,destination='/'+name+'.json'))
(target/'vercel.json').write_text(json.dumps(dict(framework=None,rewrites=rewrites,functions={'api/index.py':{'includeFiles':'trustmesh/**','maxDuration':30}})))
for file in [root/'console.html',*root.glob('*.js')]:
    s=file.read_text(encoding='utf8')
    if file.name=='console.html':
        s=s.replace('<script defer src="/mesh.js">','<script defer src="/cloud.js"></script><script defer src="/mesh.js">')
        s=s.replace('Local agent network','Hosted demo').replace('Changes stay on this computer.','Use made-up data only.').replace('Runs on this computer','Runs on Vercel')
        s=s.replace('Processed on this computer. Use a file you have permission to analyze. Closing clears the workspace.', 'Uploads go to Vercel for analysis. Use fictional data only. <a href="/fictional-penguins.csv" download>Download sample CSV</a>')
        s=s.replace('5 MB and 50,000 rows','1 MB and 50,000 rows · 10 questions per file')
        s=s.replace('Basic analysis · Qwen is offline. Calculations and SQL checks still run here.','Hosted demo · Rule-based questions and SQL checks. Run locally for Qwen.')
    if file.name=='glass.js':
        s=s.replace("a.href='/'+path;a.download='trustmesh-'+path+'.json';a.click();",
                    "hostedDownload(path).catch(()=>alert('Download unavailable. Please retry.'));")
    if file.name=='mesh.js':
        start=s.index("    const res=await fetch('/'+path")
        s=s[:start]+'    const data=await salesRequest(path,body,mark);\n'+s[s.index('    if(mark===generation)',start):]
    if file.name=='dataset.js':
        s=s[:s.index('  function post(')]+'  const post=fileRequest;\n'+s[s.index('  function cancel()'):]
        s=s.replace('5242880','1048576').replace('5 MB','1 MB')
    s=s.replace('Running locally.', 'Running on Vercel.').replace('local server','server')
    s=s.replace("fetch('/proof/'+btn.dataset.proof,", "fetch(cloudAPI('/proof/'+btn.dataset.proof),")
    s=s.replace("fetch('/trial/'+regime+'/'+seed,", "fetch(cloudAPI('/trial/'+regime+'/'+seed),")
    s=s.replace("const path='/replay/'+layout+'/'+key;", "const path=cloudAPI('/replay/'+layout+'/'+key);")
    (public/('index.html' if file.name=='console.html' else file.name)).write_text(s,encoding='utf8')
