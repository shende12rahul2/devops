import os, json
OUT='/tmp/claude-0/s/590334595341/scratchpad/deck/project/slides/'
B={'jenkins':'3c428ba443ff23393aa8c1963ec58f97','docker':'5a66a80ab9d21e7a0412ed0e01c07450','git':'cbeb57c8a9328ea3bbca512b69b5fb50','nginx':'9ba15d71a8fabb41b401dfbd0713c273','react':'0f239b3320064d415c0433f0527614af','node':'6773777a4b97777644725b04979eb742','python':'14b82c44f8b2cdf3083a77ed7fd84c0b','postgres':'088cf9a20f730af24c70e41a2c3fb87a','mattermost':'fd7cd0fc3dff11f5a0265356eca3c949','flyway':'8459edef101f8fde2ad20dce010249bf','trivy':'018f36766ddaad4c5769d1a09dddb584','fastapi':'8102e1865641f36d28a60029eaf8bfa4','express':'6508ce6d41dc0b841403e2b2ce71dcf8'}
NAMES={'jenkins':'Jenkins','docker':'Docker','git':'Git','nginx':'nginx','react':'React','node':'Node.js','python':'Python','postgres':'PostgreSQL','mattermost':'Mattermost','flyway':'Flyway','trivy':'Trivy','fastapi':'FastAPI','express':'Express'}
# stage colours
VI='#5B4BDB'; OR='#C2410C'; BL='#1C64C4'; TE='#0B7A6F'; SL='#475569'; GR='#177A43'; CY='#0E7490'; AM='#9A6200'; RD='#B42318'
def L(n,px=64):
    s=px+32
    return f'<div class="lg" style="width:{s}px;height:{s}px;"><img src="/_blob/{B[n]}" alt="{NAMES[n]} logo" style="width:{px}px;height:{px}px;"></div>'
def TXT(t,s=96,color=SL):
    return f'<div class="lg" style="width:{s}px;height:{s}px;font-family:\'JetBrains Mono\',monospace;font-weight:700;font-size:26px;color:{color};">{t}</div>'
def step(n,color,icon,title,desc):
    return f'<div class="fs"><div class="badge" style="background:{color};">{n}</div>{icon}<h3>{title}</h3><p>{desc}</p></div>'
ARR='<div class="fa"></div>'
slides={}
def S(id,html,cls=''):
    c=f' class="{cls}"' if cls else ''
    slides[id]=f'<section id="{id}"{c}>\n{html.strip()}\n</section>\n'
def head(eb,h): return f'<p class="eyebrow">{eb}</p>\n<h2>{h}</h2>\n'
def aside(t): return f'\n<aside>{t}</aside>'

# 1 cover
S('cover', f'''<p class="eyebrow">Delivery flow · tested on a real server</p>
<h1>Secops-matrix: from laptop to production</h1>
<p class="lead">One reusable Jenkins pipeline, Forgejo for the source and the merge gate, Docker Compose deploys over SSH, and release notes in Mattermost.</p>
<div class="logos" style="margin-top:56px;">{L('git',56)}{L('jenkins',56)}{L('docker',56)}{L('nginx',56)}{L('react',56)}{L('node',56)}{L('python',56)}{L('postgres',56)}{L('mattermost',56)}</div>'''+aside('The deck follows one change from a developer’s laptop to a running container, then through staging and prod.'),'dark')

# 2 map
S('map', head('Start here','The whole flow: seven steps, one direction')+f'''<div class="flow">
{step(1,VI,L('git',64),'Laptop','branch, code, hooks')}{ARR}{step(2,OR,L('git',64),'Forgejo','PR, gate, merge')}{ARR}{step(3,BL,L('jenkins',64),'CI','scan, test, build')}{ARR}{step(4,TE,L('docker',64),'Registry','image, SBOM, sign')}{ARR}{step(5,SL,L('git',64),'Deploy repo','new tag committed')}{ARR}{step(6,GR,L('docker',64),'Server','migrate, start, check')}{ARR}{step(7,CY,L('mattermost',64),'Notify','release note posted')}
</div>
<div class="row mt" style="margin-top:36px;">
<div class="bar" style="background:{VI};width:440px;">You<span class="bar sub" style="padding:0;">steps 1 and 2</span></div>
<div class="bar" style="background:{GR};flex:1;">Automatic on every merge to main: lands on dev<span class="bar sub" style="padding:0;">steps 3 to 7, no clicks</span></div>
</div>
<div class="bar mt" style="background:{AM};margin-top:20px;">Then by hand: promote to staging, promote to prod with approval<span class="bar sub" style="padding:0;">the same tested image tags move forward, nothing is rebuilt</span></div>'''+aside('Read left to right. Steps 3 to 7 are fully automatic for dev. Staging and prod are deliberate.'))

# 3 laptop
lap=''.join(f'<div class="li"><div class="badge" style="background:{VI};">{i}</div><div>{t}</div></div>' for i,t in enumerate([
 'Clone the repo, then <span class="tool" style="margin:0;">git switch -c feature/x</span>',
 'Run it locally with Docker Compose',
 'Code, with tests next to it',
 'Commit: hooks check secrets, lint, tests, message',
 'Push the branch and open a pull request'],1))
S('laptop', head('The developer’s day','Working on a laptop, then handing over')+f'''<div class="row" style="align-items:stretch;">
<div class="zone" style="border-color:{VI};width:800px;"><div class="zt" style="color:{VI};">{L('git',40)} Laptop</div>{lap}</div>
<div class="fa" style="flex:none;width:56px;margin-top:230px;"></div>
<div class="zone" style="border-color:{OR};width:380px;"><div class="zt" style="color:{OR};">{L('git',40)} Forgejo</div><p class="t28">Pre-merge gate runs the same hooks. A teammate reviews.</p></div>
<div class="fa" style="flex:none;width:56px;margin-top:230px;"></div>
<div class="zone" style="border-color:{BL};width:380px;"><div class="zt" style="color:{BL};">{L('jenkins',40)} Jenkins</div><p class="t28">Builds and scans the branch. It never publishes or deploys it.</p></div>
</div>
<div class="note mt" style="margin-top:28px;"><b>Why:</b> a problem found on the laptop costs seconds; the same problem found on a server costs a deploy. Nothing leaves a branch until it is merged to main.</div>'''+aside('Running the stack locally with Compose is the recommended habit; it is not part of what we tested on the server.'))

# 4 ladder
def block(h,color,name,lines,logo=None):
    ls=''.join(f'<p style="font-size:26px;line-height:1.3;margin:0 0 8px;color:#FFFFFF;">{l}</p>' for l in lines)
    return f'<div style="width:396px;height:{h}px;background:{color};border-radius:18px 18px 0 0;padding:22px 26px;box-sizing:border-box;color:#fff;"><div style="font-family:\'Space Grotesk\',Arial,sans-serif;font-size:44px;font-weight:700;margin-bottom:10px;">{name}</div>{ls}</div>'
S('ladder', head('Environments','Code reaches dev by itself, then moves up the ladder')+f'''<div style="display:flex;gap:24px;align-items:flex-end;height:500px;">
{block(290,BL,'main',['Merge to main starts CI','Image built once, tagged'])}
{block(370,GR,'dev',['Automatic after CI','Smoke and health checks','Port 8081'])}
{block(450,AM,'staging',['Promote job, by hand','Copies the dev tags','Port 8082'])}
{block(500,RD,'prod',['Promote job plus approval from release-managers','Not deployed in the lab'])}
</div>
<div class="note" style="margin-top:20px;"><b>Same bytes all the way up:</b> promotion copies image tags between env files. Prod runs exactly what staging tested.</div>'''+aside('The prod gate is designed but was not exercised in the lab.'))

# 5 arch
def node(n,t,d,color='#FFFFFF',tc='#0F1B2D',lg=None):
    return f'<div style="background:{color};border:2px solid #D5DAE1;border-radius:20px;padding:18px 22px;display:flex;gap:18px;align-items:center;box-sizing:border-box;">{lg}<div><div style="font-family:\'Space Grotesk\',Arial,sans-serif;font-size:34px;font-weight:700;color:{tc};">{t}</div><div style="font-size:24px;line-height:1.25;color:{tc};opacity:.85;">{d}</div></div></div>'
S('arch', head('The app','Five services behind one public port')+f'''<div class="row" style="align-items:center;gap:0;">
<div style="width:230px;flex:none;text-align:center;"><div class="lg" style="width:130px;height:130px;margin:0 auto 10px;font-size:64px;">🌐</div><div class="t28" style="font-weight:600;">Browser</div></div>
<div class="fa" style="flex:none;width:70px;margin-top:0;"></div>
<div style="width:400px;flex:none;">{node('','nginx','only published port, :8081 on dev',TE,'#FFFFFF',L('nginx',48))}</div>
<div class="fa" style="flex:none;width:70px;margin-top:0;"></div>
<div style="width:430px;flex:none;display:flex;flex-direction:column;gap:20px;">{node('','frontend','React, served by nginx',lg=L('react',48))}{node('','node-api','Express, system of record',lg=L('node',48))}</div>
<div class="fa" style="flex:none;width:60px;margin-top:0;"></div>
<div style="width:430px;flex:none;display:flex;flex-direction:column;gap:20px;">{node('','python-api','FastAPI risk scoring',lg=L('python',48))}{node('','postgres','private, schema by Flyway',lg=L('postgres',48))}</div>
</div>
<div class="row mt" style="margin-top:34px;"><div class="card" style="border-top-color:{TE};"><p><span class="tool">/</span> the frontend</p></div><div class="card" style="border-top-color:{TE};"><p><span class="tool">/api/</span> node-api</p></div><div class="card" style="border-top-color:{TE};"><p><span class="tool">/risk-engine/</span> python-api</p></div></div>
<div class="note" style="margin-top:24px;"><b>Why:</b> one public port keeps the attack surface small; Postgres has no route from outside.</div>'''+aside('A new finding goes browser, nginx, node-api; node-api asks python-api for the score and stores the row in postgres.'))

# 6 repos
def rtile(n,role,color,logo):
    return f'<div class="tile" style="width:396px;height:190px;border-top:8px solid {color};display:flex;gap:18px;align-items:center;">{logo}<div><h3>{n}</h3><span class="ph" style="background:{color};margin:6px 0 0;">{role}</span></div></div>'
S('repos', head('Rules of the road · repos','Seven repos: one per component, one for the pipeline, one for deployment')+f'''<div style="display:flex;flex-wrap:wrap;gap:24px;">
{rtile('frontend','APP',BL,L('react',48))}{rtile('node-api','APP',BL,L('node',48))}{rtile('python-api','APP',BL,L('python',48))}{rtile('nginx-proxy','APP',BL,L('nginx',48))}
{rtile('db','APP',BL,L('flyway',48))}{rtile('shared-library','PIPELINE',OR,L('jenkins',48))}{rtile('deploy','WHAT RUNS',GR,L('docker',48))}
<div class="tile" style="width:396px;height:190px;background:#E4F2EF;border-color:#0B7A6F;"><p class="t26" style="color:#14323A;">All seven live on Forgejo, named <b>secops-matrix-…</b></p></div>
</div>
<div class="note mt" style="margin-top:28px;"><b>Why separate:</b> each team ships its own repo without touching the rest, and the deploy repo is the single reviewable record of what runs where.</div>'''+aside('Each component repo has the same two-line Jenkinsfile. Only the deploy repo knows which version runs where.'))

# 7 structure
S('structure', head('Structure','How the repos sit side by side')+f'''<div class="row" style="align-items:stretch;">
<div class="code" style="flex:1.25;"><p>secops-matrix/</p><p>├─ <span class="hi">secops-matrix-frontend</span>/     <span class="dim">React + nginx</span></p><p>├─ <span class="hi">secops-matrix-node-api</span>/     <span class="dim">Express</span></p><p>├─ <span class="hi">secops-matrix-python-api</span>/   <span class="dim">FastAPI</span></p><p>├─ <span class="hi">secops-matrix-nginx-proxy</span>/  <span class="dim">edge proxy</span></p><p>├─ <span class="hi">secops-matrix-db</span>/           <span class="dim">Flyway SQL</span></p><p>├─ <span class="or">secops-matrix-deploy</span>/       <span class="dim">what runs where</span></p><p>└─ <span class="or">jenkins-shared-library</span>/    <span class="dim">the pipeline</span></p></div>
<div style="flex:1;display:flex;flex-direction:column;gap:18px;">
<div class="card" style="border-top-color:{BL};"><h3>Five app repos</h3><p>same top-level files, so anyone can find things anywhere</p></div>
<div class="card" style="border-top-color:{OR};"><h3>Library</h3><p>the code Jenkins runs</p></div>
<div class="card" style="border-top-color:{GR};"><h3>Deploy</h3><p>compose file, tags, scripts</p></div>
</div></div>'''+aside('Names match the Jenkins multibranch jobs and the image names in the registry.'))

# 8 layout
S('layout', head('Structure','Inside a component repo, and inside the deploy repo')+f'''<div class="row">
<div class="code" style="flex:1;"><p class="dim"># secops-matrix-python-api</p><p>app/ tests/</p><p><span class="hi">Dockerfile</span></p><p><span class="hi">Jenkinsfile</span> <span class="dim">2 lines</span></p><p>.pre-commit-config.yaml</p><p>.forgejo/workflows/<span class="hi">pre-merge.yml</span></p><p>scripts/ <span class="dim">hook helpers</span></p><p>requirements*.txt</p></div>
<div class="code" style="flex:1;"><p class="dim"># secops-matrix-deploy</p><p><span class="or">docker-compose.yml</span></p><p>envs/ <span class="or">dev.env staging.env prod.env</span></p><p>scripts/ <span class="dim">deploy rollback remote</span></p><p>test/test_deploy.sh</p><p><span class="hi">Jenkinsfile</span> <span class="dim">deploy job</span></p><p>.forgejo/workflows/</p><p>.pre-commit-config.yaml</p></div>
</div>
<div class="note mt" style="margin-top:28px;"><b>Why:</b> environment values never live in app code, only image tags in envs/. The Jenkinsfile is tiny so there is nothing to copy or drift.</div>'''+aside('node-api, frontend, nginx-proxy and db look the same, with src or migrations instead of app.'))

# 9 branching (git graph)
mainy=250; feat=100; fixy=380
S('branching', head('Rules of the road · branches','Trunk-based: short branches, one protected main')+f'''<div style="position:relative;height:450px;">
<div class="lane" style="left:0;top:{mainy}px;width:1664px;background:{TE};"></div>
<div class="lbl" style="left:0;top:{mainy+22}px;color:{TE};">main · protected, always releasable</div>
<div class="dot" style="left:60px;top:{mainy-11}px;"></div>
<div class="vline" style="left:274px;top:{feat}px;height:{mainy-feat}px;background:{VI};"></div>
<div class="lane" style="left:274px;top:{feat-4}px;width:420px;background:{VI};"></div>
<div class="vline" style="left:690px;top:{feat}px;height:{mainy-feat}px;background:{VI};"></div>
<div class="dot" style="left:360px;top:{feat-11}px;border-color:{VI};"></div><div class="dot" style="left:480px;top:{feat-11}px;border-color:{VI};"></div>
<div class="lbl" style="left:274px;top:{feat-62}px;color:{VI};">feature/risk-weighting</div>
<div class="dot" style="left:677px;top:{mainy-11}px;width:44px;height:44px;border-radius:22px;background:{TE};border-color:{TE};margin-left:-7px;margin-top:-7px;"></div>
<div class="lbl" style="left:716px;top:{mainy-70}px;color:{TE};">PR merged</div>
<div class="vline" style="left:960px;top:{mainy}px;height:{fixy-mainy}px;background:{OR};"></div>
<div class="lane" style="left:960px;top:{fixy-4}px;width:330px;background:{OR};"></div>
<div class="vline" style="left:1286px;top:{mainy}px;height:{fixy-mainy}px;background:{OR};"></div>
<div class="dot" style="left:1090px;top:{fixy-11}px;border-color:{OR};"></div>
<div class="lbl" style="left:960px;top:{fixy+22}px;color:{OR};">fix/empty-matrix</div>
<div class="dot" style="left:1273px;top:{mainy-11}px;width:44px;height:44px;border-radius:22px;background:{TE};border-color:{TE};margin-left:-7px;margin-top:-7px;"></div>
<div class="lbl" style="left:1306px;top:{mainy-70}px;color:{TE};">PR merged</div>
<div class="bar" style="position:absolute;right:0;top:0;background:{GR};font-size:26px;">every merge → CI → dev</div>
</div>
<div class="row" style="margin-top:8px;">
<div class="card" style="border-top-color:{VI};"><p>Protect main on the host: PR, one review, green checks, no force push</p></div>
<div class="card" style="border-top-color:{OR};"><p>Hotfix: same path, just faster</p></div>
<div class="card" style="border-top-color:{GR};"><p>Environments are folders of tags, not branches</p></div>
</div>'''+aside('Branch protection is a recommended setting on the Git host and is not configured in the lab. Feature branches build and test but never push or deploy.'))

# 10 forgejo lanes
def pill(t,c): return f'<div class="bar" style="background:{c};font-size:26px;padding:14px 22px;text-align:center;">{t}</div>'
S('forgejo', head('Source host','Forgejo gates the merge, Jenkins does the heavy work')+f'''<div style="display:flex;align-items:center;gap:20px;margin-bottom:24px;">
<div style="width:230px;flex:none;">{L('git',48)}<div style="font-size:30px;font-weight:700;color:{OR};margin-top:8px;">Forgejo Actions<br><span style="font-size:24px;font-weight:400;color:#4A5568;">seconds</span></div></div>
{pill('pre-commit hooks',OR)}{pill('secrets check',OR)}{pill('commit message format',OR)}<div style="font-size:30px;font-weight:700;color:{OR};">✓ required to merge</div></div>
<div style="display:flex;align-items:center;gap:20px;">
<div style="width:230px;flex:none;">{L('jenkins',48)}<div style="font-size:30px;font-weight:700;color:{BL};margin-top:8px;">Jenkins<br><span style="font-size:24px;font-weight:400;color:#4A5568;">minutes</span></div></div>
{pill('tests',BL)}{pill('SAST + SCA',BL)}{pill('build',BL)}{pill('image scan',BL)}<div style="font-size:30px;font-weight:700;color:{BL};">✓ status on the PR</div></div>
<div class="warnbox mt" style="margin-top:34px;"><b>If Forgejo Actions is not good enough:</b> set <span class="tool" style="margin:0;">preCommit: true</span> and Jenkins runs the same hooks first, so Jenkins alone covers everything.</div>
<div class="note mt" style="margin-top:16px;"><b>Not run yet:</b> the workflow and the Jenkins to Forgejo link need a real Forgejo with a docker runner.</div>'''+aside('Template is templates/forgejo/pre-merge.yml in the shared library, and a copy sits in all six repos.'))

# 11 commit
def chk(t,d,c): return f'<div class="tile" style="border-top:8px solid {c};"><h3>{t}</h3><p>{d}</p></div>'
S('commit', head('Step 1 · laptop','Commit: cheap checks before code leaves the machine')+f'''<div class="row">
<div style="flex:1.1;"><div class="code"><p><span class="dim">$</span> git commit -m <span class="hi">"feat(risk): add weighting"</span></p><p class="dim">secrets scan ... ok</p><p class="dim">lint ......... ok</p><p class="dim">tests ........ ok</p><p class="dim">message ...... ok</p></div><div style="margin-top:20px;"><span class="tool">pre-commit</span><span class="tool">conventional commits</span></div></div>
<div style="flex:1;display:grid;grid-template-columns:1fr 1fr;gap:18px;">{chk('Secrets','a pushed key is a leaked key',VI)}{chk('Lint','seconds, not a CI run',VI)}{chk('Tests','fast unit tests only',VI)}{chk('Message','feeds the release note',VI)}</div>
</div>
<div class="note mt" style="margin-top:30px;"><b>Why:</b> hooks can be skipped on a laptop, so Forgejo and Jenkins repeat every check.</div>'''+aside('Hooks are advice on the laptop; CI is the enforcement.'))

# 12 ci chevrons
def chevs(items,color,first=True):
    out=''
    for i,t in enumerate(items):
        cls='chev first' if (i==0 and first) else 'chev'
        out+=f'<div class="{cls}" style="background:{color};flex:1;margin-left:{0 if i==0 else -14}px;">{t}</div>'
    return out
S('ci', head('Step 3 · Jenkins CI','Pipeline stages, in order')+f'''<p class="label" style="font-size:26px;font-weight:600;color:{BL};margin-bottom:10px;">EVERY BRANCH AND PR</p>
<div style="display:flex;">{chevs(['Checkout','Secrets','Tests','Security checks','Build','Image scan'],BL)}</div>
<p class="label" style="font-size:26px;font-weight:600;color:{GR};margin:34px 0 10px;">MAIN ONLY</p>
<div style="display:flex;">{chevs(['SBOM, push, sign','Bump tag','Deploy to dev','DAST scan','Notify'],GR)}</div>
<div class="row mt" style="margin-top:34px;"><div class="card" style="border-top-color:{BL};"><h3>Cheap first</h3><p>a bad commit fails in seconds</p></div><div class="card" style="border-top-color:{BL};"><h3>Scan what runs</h3><p>the built image, not just the source</p></div><div class="card" style="border-top-color:{GR};"><h3>Branches never ship</h3><p>publish and deploy are main only</p></div></div>'''+aside('Image tag is the git sha plus the build number, so any container maps to one commit.'))

# 13 devsecops tiles
def sec(ph,pc,t,tools,d):
    tl=''.join(f'<span class="tool">{x}</span>' for x in tools)
    return f'<div class="tile" style="width:396px;height:262px;"><span class="ph" style="background:{pc};">{ph}</span><h3>{t}</h3><div>{tl}</div><p>{d}</p></div>'
S('devsecops', head('Step 3 · DevSecOps','Every security check, grouped by where it runs')+f'''<div style="display:flex;flex-wrap:wrap;gap:24px;">
{sec('CODE',VI,'Secrets',['gitleaks'],'keys and tokens')}{sec('CODE',VI,'SAST',['semgrep'],'insecure code patterns')}{sec('CODE',VI,'SCA',['trivy','osv'],'known CVEs in libraries')}{sec('CODE',VI,'Licences',['trivy'],'policy conflicts')}
{sec('BUILD',BL,'IaC + Dockerfile',['hadolint','trivy'],'root user, bad practice')}{sec('BUILD',BL,'Image scan',['trivy'],'OS and package CVEs')}{sec('BUILD',BL,'SBOM + sign',['syft','cosign'],'inventory and provenance')}{sec('RUN',GR,'DAST',['OWASP ZAP'],'issues in the live dev site')}
</div>
<div class="note mt" style="margin-top:24px;"><b>Gates:</b> CVE checks follow failOnVuln (report-only today). The new stages have not run in the lab yet.</div>'''+aside('Source checks run in parallel; DAST needs a live site so it runs after the dev deploy.'))

# 14 supply
S('supply', head('Step 4 · registry','Supply chain: know what you ship, prove who built it')+f'''<div class="flow">
{step(1,BL,TXT('tag',96,BL),'Immutable tag','git sha plus build number, e.g. 3f9a1c2e-12')}{ARR}{step(2,TE,L('docker',64),'Image built','scanned before it ships')}{ARR}{step(3,TE,TXT('syft',96,TE),'SBOM','list of every package')}{ARR}{step(4,TE,TXT('cosign',96,TE),'Signature','who built it')}{ARR}{step(5,GR,L('docker',64),'Registry','pushed on main only')}
</div>
<div class="row mt" style="margin-top:36px;"><div class="card" style="border-top-color:{TE};"><h3>Verified once</h3><p>We checked a python-api image signature with the public key.</p></div><div class="card" style="border-top-color:{AM};"><h3>Lab shortcut</h3><p>The transparency log was off because the sandbox could not reach it. Keep it on in production.</p></div></div>
<div class="note" style="margin-top:24px;"><b>Why:</b> a reusable tag cannot be trusted; the private key stays in Jenkins credentials.</div>'''+aside('This is the part auditors ask about.'))

# 15 cd
S('cd', head('Step 5 · deploy repo and CD','CI only edits a tag, Jenkins does the deploy')+f'''<div class="row" style="align-items:flex-start;">
<div class="code" style="width:760px;flex:none;"><p class="dim"># secops-matrix-deploy/envs/dev.env</p><p>FRONTEND_TAG=<span class="hi">9b791715-7</span></p><p>NODE_API_TAG=<span class="hi">a072b139-7</span></p><p>PYTHON_API_TAG=<span class="or">9e5c799f-13</span> <span class="dim">← CI edits this</span></p><p>NGINX_PROXY_TAG=<span class="hi">21bf9fe6-4</span></p><p>DB_MIGRATIONS_TAG=<span class="hi">ad82a216-6</span></p></div>
<div style="flex:1;">
<div class="li"><div class="badge" style="background:{BL};">1</div><div>CI commits the new tag line</div></div>
<div class="li"><div class="badge" style="background:{BL};">2</div><div>CI starts the deploy job for dev</div></div>
<div class="li"><div class="badge" style="background:{GR};">3</div><div>Job copies files to the server over SSH</div></div>
<div class="li"><div class="badge" style="background:{GR};">4</div><div>deploy.sh runs on the host</div></div>
<div class="logos" style="margin-top:20px;">{L('jenkins',48)}{L('git',48)}{L('docker',48)}</div>
</div></div>
<div class="note mt" style="margin-top:30px;"><b>Why:</b> git is the record of what runs, SSH needs no extra platform, and the same script works by hand in an emergency.</div>'''+aside('The remote-deploy script is used by Jenkins and by a human, so the manual path is always tested.'))

# 16 deploy.sh
S('deploy', head('Step 6 · the server','deploy.sh: every step checked, any failure rolls back')+f'''<div class="flow">
{step(1,GR,L('docker',64),'Pull','new images')}{ARR}{step(2,GR,L('postgres',64),'Database','wait until healthy')}{ARR}{step(3,GR,L('flyway',64),'Migrate','Flyway')}{ARR}{step(4,GR,L('docker',64),'Start','compose up, wait')}{ARR}{step(5,GR,TXT('3×',96,GR),'Health','deep checks')}
</div>
<div class="row mt" style="margin-top:40px;">
<div class="card" style="border-top-color:{GR};"><div class="tag" style="color:{GR};">ALL GREEN</div><h3>New known-good release</h3><p>release.env is copied to good.env.</p></div>
<div class="card" style="border-top-color:{RD};"><div class="tag" style="color:{RD};">ANY STEP FAILS</div><h3>Restore good.env</h3><p>Containers return to the last healthy release and the Jenkins job fails.</p></div></div>
<div class="note mt" style="margin-top:26px;"><b>Lesson:</b> an early check only hit /healthz and passed with python-api down, so health now probes three URLs. Migrations are not undone, so keep them backward-compatible.</div>'''+aside('Proved with a deliberately crashing image: the site stayed up on the old release.'))

# 17 promote
def envbox(name,color,tags,sub):
    lines=''.join(f'<p style="font-size:24px;line-height:1.6;">{t}</p>' for t in tags)
    return f'<div style="flex:1;"><div class="bar" style="background:{color};border-radius:14px 14px 0 0;">{name}<span class="bar sub" style="padding:0;">{sub}</span></div><div class="code" style="border-radius:0 0 18px 18px;padding:16px 14px;">{lines}</div></div>'
tg=lambda a:['FRONTEND_TAG='+a[0],'NODE_API_TAG='+a[1],'PYTHON_API_TAG='+a[2],'NGINX_PROXY_TAG='+a[3],'DB_MIGRATIONS_TAG='+a[4]]
t_dev=['9b791715-7','a072b139-7','9e5c799f-13','21bf9fe6-4','ad82a216-6']
S('promote', head('Environments','Promotion copies tags, then runs the same deploy')+f'''<div class="row" style="align-items:center;gap:0;">
{envbox('dev',GR,[x.replace('_TAG=','_TAG=') for x in tg(t_dev)],'automatic on merge')}
<div style="width:150px;flex:none;text-align:center;"><div class="fa" style="margin:0 0 8px;min-width:0;"></div><p style="font-size:24px;line-height:1.2;">promote job</p></div>
{envbox('staging',AM,tg(t_dev),'by hand')}
<div style="width:150px;flex:none;text-align:center;"><div class="fa" style="margin:0 0 8px;min-width:0;background:{RD};"></div><p style="font-size:24px;line-height:1.2;">+ approval</p></div>
{envbox('prod',RD,tg(t_dev),'release-managers')}
</div>
<div class="row mt" style="margin-top:30px;"><div class="card" style="border-top-color:{AM};"><p>Secrets live in a secrets.env on each host, never in git</p></div><div class="card" style="border-top-color:{RD};"><p>Prod approval gate is built but was not exercised yet</p></div></div>'''+aside('Values shown are the dev tags; staging and prod take them over at promotion.'))

# 18 notify
def evt(t,c): return f'<div class="bar" style="background:{c};font-size:26px;flex:1;text-align:center;">{t}</div>'
S('notify', head('Step 7 · Mattermost','Release notes land in the team channel by themselves')+f'''<div class="row" style="align-items:center;">
<div style="width:230px;flex:none;text-align:center;">{L('jenkins',64)}<div class="fa" style="margin:20px 0 20px 20px;width:170px;flex:none;"></div>{L('mattermost',64)}</div>
<div style="flex:1;"><div class="mm"><p class="who">jenkins · Mattermost</p><p class="ttl">:rocket: python-api 9e5c799f-12 is live on dev</p><p class="body"><b>Features</b> add severity weighting (a1b2c3d, Dev One)<br><b>Fixes</b> handle empty matrix (e4f5a6b, Dev Two)<br><b>Other</b> bump FastAPI (c7d8e9f)<br>Build #12</p></div></div>
</div>
<div class="row mt" style="margin-top:30px;">{evt('CI success on main',GR)}{evt('CI failure on main',RD)}{evt('deploy success',GR)}{evt('deploy failure',RD)}</div>
<div class="note" style="margin-top:22px;"><b>Notes come from commits</b> since the last good build. It never blocks a build. Webhook credential: mattermost-webhook. Tested with a stand-in listener, not a real server.</div>'''+aside('Both message types were received by the stand-in in exactly this shape.'))

# 19 secrets
def sz(t,c,items,lg):
    li=''.join(f'<p class="t28" style="margin-bottom:8px;">🔒 {i}</p>' for i in items)
    return f'<div class="zone" style="border-color:{c};flex:1;"><div class="zt" style="color:{c};">{lg} {t}</div>{li}</div>'
S('secrets', head('Secrets and access','Who holds which key')+f'''<div class="row" style="align-items:stretch;">
{sz('Jenkins',BL,['deploy SSH key','cosign signing key','registry login','Mattermost webhook'],L('jenkins',40))}
{sz('Server',GR,['secrets.env per environment','database passwords','key-only SSH user'],L('docker',40))}
{sz('Forgejo',OR,['no secrets at all','code and tags only','hooks and gitleaks keep it so'],L('git',40))}
</div>
<div class="note mt" style="margin-top:30px;"><b>Why:</b> separate places mean one leak is not a full compromise. Rotate the deploy key and webhook on a schedule, and never paste a secret into chat.</div>'''+aside('The lab admin password was generated locally and typed by the user.'))

# 20 recover
def rrow(trig,act,res,c):
    return f'<div style="display:flex;align-items:stretch;gap:0;margin-bottom:18px;"><div class="bar" style="background:{c};width:480px;flex:none;border-radius:14px 0 0 14px;">{trig}</div><div class="tile" style="flex:1;border-radius:0 14px 14px 0;display:flex;align-items:center;gap:30px;"><div class="t28" style="font-weight:600;width:420px;">{act}</div><div class="t26 mute">{res}</div></div></div>'
S('recover', head('When things go wrong','Three ways back to a working site')+rrow('Deploy fails','deploy.sh restores good.env','automatic; site stays up',GR)+rrow('Bug found after deploy','run rollback.sh','restores the last known-good release',AM)+rrow('Bad tag in git','revert the deploy-repo commit','then re-run the deploy job',SL)+f'''<div class="warnbox" style="margin-top:12px;"><b>Not undone:</b> database migrations. Write them so the old app version still works with the new schema.</div>'''+aside('The automatic and rollback.sh paths were run on this server; the git revert was not.'))

# 21 proof
def stat(big,t,d): return f'<div class="card" style="border-top-color:#2EC4B6;"><div class="big">{big}</div><h3>{t}</h3><p>{d}</p></div>'
S('proof', head('Proof · run on this server','What was actually executed')+f'''<div class="row">{stat('5 / 5','Components in CI','all passed in Jenkins and deployed to dev')}{stat('✓','Image signed','cosign verify accepted the signature')}{stat('dev → staging','Promoted','dev :8081, staging :8082')}</div>
<div class="row mt" style="margin-top:24px;">{stat('auto','Rollback','a crashing image was reverted, site stayed up')}{stat('2','Mattermost posts','release note and deploy result, via a stand-in')}{stat('2 lines','Jenkinsfile','every repo uses the library at v1')}</div>'''+aside('The server is this sandbox machine: Jenkins, a local registry and an SSH deploy user ran here.'),'dark')

# 22 bugs
def bug(a,b): return f'<div style="display:flex;align-items:center;gap:20px;margin-bottom:14px;"><div class="tile" style="width:700px;border-left:10px solid {RD};padding:14px 22px;"><p class="t26" style="color:#0F1B2D;">{a}</p></div><div class="fa" style="flex:none;width:60px;margin:0;min-width:0;"></div><div class="tile" style="flex:1;border-left:10px solid {GR};padding:14px 22px;"><p class="t26" style="color:#0F1B2D;">{b}</p></div></div>'
S('bugs', head('Proof · defects the run found','Real problems, caught by running the real flow')+bug('Stock nginx default.conf shadowed ours','removed in the Dockerfile')+bug('/healthz passed with python-api down','health now probes 3 URLs')+bug('Rollback covered only health timeouts','every step now rolls back')+bug('pytest could not import app','pytest.ini added')+bug('starlette had 3 HIGH CVEs','FastAPI bumped')+bug('Rollback re-applied the failed tag','restored env is sourced first'),)

# 23 reuse
def tt(n,t): return f'<div class="tile" style="display:flex;align-items:center;gap:16px;padding:14px 20px;">{L(n,40)}<h3 style="margin:0;">{t}</h3></div>'
S('reuse', head('Reuse','Another project gets the whole pipeline in two lines')+f'''<div class="row">
<div class="code" style="flex:1.2;"><p class="dim">// Jenkinsfile in any new repo</p><p><span class="hi">@Library</span>('secops-shared-lib@v1') _</p><p><span class="hi">standardPipeline</span>(name: 'billing-api',</p><p>                 type: 'node')</p></div>
<div style="flex:1;display:grid;grid-template-columns:1fr 1fr;gap:16px;">{tt('python','python')}{tt('node','node')}{tt('react','react')}{tt('postgres','db')}</div></div>
<div class="row mt" style="margin-top:30px;"><div class="card" style="border-top-color:{TE};"><h3>Pin a tag</h3><p>@v1 so a library change cannot break all projects at once</p></div><div class="card" style="border-top-color:{TE};"><h3>Same stages</h3><p>security checks are not optional per team</p></div><div class="card" style="border-top-color:{TE};"><h3>Options</h3><p>failOnVuln, blockCritical, preCommit, dastUrl</p></div></div>'''+aside('type picks the test command; everything else is shared.'))

# 24 library
def hl(t,d): return f'<div class="tile" style="padding:12px 20px;"><span class="tool" style="margin:0 12px 0 0;">{t}</span><span class="t26 mute">{d}</span></div>'
S('library', head('Reuse · the library','How a Jenkinsfile becomes a full pipeline')+f'''<div class="row" style="align-items:center;gap:0;">
<div class="code" style="width:420px;flex:none;"><p class="dim">Jenkinsfile</p><p>@Library(</p><p> 'secops-shared-lib@v1') _</p><p>standardPipeline(...)</p></div>
<div class="fa" style="flex:none;width:60px;margin:0;"></div>
<div style="width:380px;flex:none;" class="bar"><div style="background:{OR};margin:-16px -26px;padding:34px 26px;border-radius:14px;text-align:center;font-size:32px;">standardPipeline<span class="bar sub" style="padding:0;">builds every stage</span></div></div>
<div class="fa" style="flex:none;width:60px;margin:0;"></div>
<div style="flex:1;display:flex;flex-direction:column;gap:12px;">{hl('langTest','tests per language')}{hl('publishImage','SBOM, push, sign')}{hl('bumpTag','edit the deploy repo')}{hl('releaseNotes','from commits')}{hl('notifyMattermost','post it')}</div>
</div>
<div class="note mt" style="margin-top:26px;"><b>Set up once in Jenkins:</b> Global Pipeline Libraries, name secops-shared-lib, default version v1, source Git. deployPipeline and deployCompose power the deploy job. Never edit v1 in place: test as @v1.1-rc, then move the tag.</div>'''+aside('Each file in vars/ becomes a global step named after the file.'))

# 25 onboard
def ob(n,t,d): return f'<div class="tile" style="width:536px;height:190px;"><div style="display:flex;align-items:center;gap:14px;margin-bottom:8px;"><div class="badge" style="background:{TE};">{n}</div><h3 style="margin:0;">{t}</h3></div><p>{d}</p></div>'
S('onboard', head('Reuse · onboarding','Adding a new project takes six steps')+f'''<div style="display:flex;flex-wrap:wrap;gap:28px;">
{ob(1,'Create the repo','Dockerfile and tests')}{ob(2,'Add Jenkinsfile','two lines at @v1, plus the Forgejo pre-merge workflow')}{ob(3,'Add the Jenkins job','one multibranch entry in the config')}
{ob(4,'Add to deploy repo','a *_TAG line and a compose service')}{ob(5,'Protect main','PR, review, required checks')}{ob(6,'Merge to main','watch it reach dev')}
</div>
<div class="note mt" style="margin-top:28px;"><b>Why:</b> Jenkins config is code (JCasC), so a new project is a reviewed pull request, not a click-through.</div>''')

# 26 options
def orow(o,dv,u): return f'<tr><td><span class="tool" style="margin:0;">{o}</span></td><td>{dv}</td><td>{u}</td></tr>'
S('options', head('Reuse · options','Settings a project can change')+f'''<table class="tbl"><tr><th>Option</th><th>Default</th><th>Use it when</th></tr>
{orow('name','required','image and service name')}{orow('type','required','python, node, react or db tests')}{orow('failOnVuln','true','false for report-only scans')}{orow('preCommit','false','Jenkins should run the hooks too')}{orow('dastUrl','empty','scan the running dev site')}{orow('autoDeployEnv','dev','which env main deploys to')}</table>
<div class="note mt" style="margin-top:24px;"><b>Why:</b> loosening a default is one visible line in the Jenkinsfile. Check the library README for the full list.</div>''')

# 27 prereq
def pr(c,t,d,lg): return f'<div class="tile" style="width:536px;height:200px;border-top:8px solid {c};display:flex;gap:18px;align-items:center;">{lg}<div><h3>{t}</h3><p>{d}</p></div></div>'
S('prereq', head('Before you start','What a real rollout needs')+f'''<div style="display:flex;flex-wrap:wrap;gap:28px;">
{pr(BL,'Jenkins','plugins, Docker on agents, library registered',L('jenkins',48))}{pr(GR,'Server','Docker Compose, key-only deploy user',L('docker',48))}{pr(TE,'Registry','your own, with TLS and a service account',L('docker',48))}
{pr(OR,'Forgejo','branch protection and a docker runner',L('git',48))}{pr(CY,'Mattermost','incoming webhook as mattermost-webhook',L('mattermost',48))}{pr(SL,'Network','scanner, registry and plugin hosts reachable',TXT('net',80))}
</div>''')

# 28 decisions
def dec(t,why,cost,c): return f'<div class="card" style="border-top-color:{c};"><h3>{t}</h3><p><b style="color:{GR};">Why</b> {why}</p><p style="margin-top:8px;"><b style="color:{RD};">Cost</b> {cost}</p></div>'
S('decisions', head('Decisions','Choices we made, and what we gave up')+f'''<div class="row">{dec('Compose over Argo or Kubernetes','simple to run and debug by hand','one host, no autoscaling',BL)}{dec('Separate deploy repo','one audited record of what runs','one more repo and a tag bump',GR)}</div>
<div class="row mt" style="margin-top:24px;">{dec('Report-only image scans','base-image CVEs should not block unrelated work','must schedule a base-image refresh',AM)}{dec('Trunk-based branching','small changes, fast feedback','needs strong CI and a protected main',VI)}</div>''')

# 29 status
def stl(c,items): return ''.join(f'<p class="t28" style="margin-bottom:12px;"><span style="color:{c};font-weight:700;">{ic}</span> {t}</p>' for ic,t in items)
S('status', head('Status','Done, and still open')+f'''<div class="row" style="align-items:stretch;"><div class="card" style="border-top-color:#2EC4B6;"><h3 style="margin-bottom:18px;">Done and run</h3>{stl('#2EC4B6',[('✓','5 components through CI'),('✓','signing and tag bump'),('✓','SSH deploy and promote'),('✓','auto rollback'),('✓','release-note posts')])}</div>
<div class="card" style="border-top-color:#F59E42;"><h3 style="margin-bottom:18px;">Still open</h3>{stl('#F59E42',[('○','prod approval gate'),('○','real Semgrep rules and transparency log'),('○','real Mattermost and Forgejo'),('○','new DevSecOps stages, not run yet'),('○','base-image CVEs: frontend 17, nginx ~78, python-api 7')])}</div></div>''','dark')

exec(open('/tmp/claude-0/s/590334595341/scratchpad/gen/review.py').read())
exec(open('/tmp/claude-0/s/590334595341/scratchpad/gen/round2.py').read())
exec(open('/tmp/claude-0/s/590334595341/scratchpad/gen/round3.py').read())
for k,v in slides.items(): open(OUT+k+'.html','w').write(v)
order=['cover','d1','map','laptop','ladder','arch','d2','repos','branching','forgejo','d3','ci','devsecops','exceptions','d4','deploy','promote','notify','secrets','recover','ops','d5','corrections','fixes','reuse','library','onboard','d6','decisions','status','next']
assert set(order)==set(slides),set(order)^set(slides)
d=json.load(open(OUT+'../deck.json'))
d['order']=order
d['sections']={'s1':{'description':'The big picture','start':'d1'},'s2':{'description':'Structure and rules','start':'d2'},'s3':{'description':'The pipeline','start':'d3'},'s4':{'description':'Deploy and operate','start':'d4'},'s5':{'description':'Review and reuse','start':'d5'},'s6':{'description':'Decisions and next steps','start':'d6'}}
json.dump(d,open(OUT+'../deck.json','w'),indent=2)
# remove stale slide files
for f in os.listdir(OUT):
    if f[:-5] not in slides: os.remove(OUT+f); print('removed',f)
print(len(slides))
