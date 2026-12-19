B.update({'forgejo':'1ef27e33274924881b490f6b9665bfd8','registry':'898a3d368832dd2b6a60f30eb30a6390','linux':'a2df368f2942192cd4ec2ec63a15f518','renovate':'5fc2c4d6e744a8f8e079f68255c719f6','prometheus':'a9f15f7b68941e1de22ebe1384d01511','grafana':'d1c1d3d3757e58766ae865e6091df07f'})
NAMES.update({'forgejo':'Forgejo','registry':'Container registry','linux':'Linux server','renovate':'Renovate','prometheus':'Prometheus','grafana':'Grafana'})
SV='#A21CAF'   # server / deploy steps (green is reserved for the dev environment)
for k in ('structure','options','commit','supply','cd','proof','bugs','prereq','layout'): slides.pop(k,None)

# map: distinct logos, server colour
S('map', head('Start here','The whole flow: seven steps, one direction')+f'''<div class="flow">
{step(1,VI,L('git',64),'Laptop','branch, code, hooks')}{ARR}{step(2,OR,L('forgejo',64),'Forgejo','PR, gate, merge')}{ARR}{step(3,BL,L('jenkins',64),'CI','scan, test, build')}{ARR}{step(4,TE,L('registry',64),'Registry','image, SBOM, sign')}{ARR}{step(5,SL,L('git',64),'Deploy repo','new tag committed')}{ARR}{step(6,SV,L('linux',64),'Server','verify, migrate, check')}{ARR}{step(7,CY,L('mattermost',64),'Notify','release note posted')}
</div>
<div class="row mt" style="margin-top:36px;">
<div class="bar" style="background:{VI};width:440px;">You<span class="bar sub" style="padding:0;">steps 1 and 2</span></div>
<div class="bar" style="background:{GR};flex:1;">Automatic on every merge to main: lands on dev<span class="bar sub" style="padding:0;">steps 3 to 7, no clicks</span></div>
</div>
<div class="bar mt" style="background:{AM};margin-top:20px;">Then by hand: promote to staging, then to prod with approval<span class="bar sub" style="padding:0;">the same tested image tags move forward, nothing is rebuilt</span></div>'''+aside('Read left to right. Steps 3 to 7 are fully automatic for dev. Staging and prod are deliberate. Colours stay the same on every later slide: green always means dev.'))

# laptop: includes commit hooks
lap=''.join(f'<div class="li"><div class="badge" style="background:{VI};">{i}</div><div>{t}</div></div>' for i,t in enumerate([
 'Clone, then <span class="tool" style="margin:0;">git switch -c feature/x</span>',
 'Run it locally with Docker Compose',
 'Code, with tests next to it',
 'Commit: hooks check secrets, lint, tests and the message format',
 'Push the branch and open a pull request'],1))
S('laptop', head('The developer’s day','Working on a laptop, then handing over')+f'''<div class="row" style="align-items:stretch;">
<div class="zone" style="border-color:{VI};width:800px;"><div class="zt" style="color:{VI};">{L('git',40)} Laptop</div>{lap}</div>
<div class="fa" style="flex:none;width:56px;margin-top:230px;"></div>
<div class="zone" style="border-color:{OR};width:380px;"><div class="zt" style="color:{OR};">{L('forgejo',40)} Forgejo</div><p class="t28">Pre-merge gate runs the same hooks. A teammate reviews.</p></div>
<div class="fa" style="flex:none;width:56px;margin-top:230px;"></div>
<div class="zone" style="border-color:{BL};width:380px;"><div class="zt" style="color:{BL};">{L('jenkins',40)} Jenkins</div><p class="t28">Builds and scans the branch. Never publishes or deploys it.</p></div>
</div>
<div class="note mt" style="margin-top:28px;"><b>Why:</b> a problem found on the laptop costs seconds. Hooks can be skipped, so Forgejo and Jenkins repeat every check.</div>'''+aside('Running the stack locally with Compose is the recommended habit; it was not part of the server test. The hooks are the same ones the Forgejo gate runs.'))

# repos + layout merged
def rrow(n,role,color,logo): return f'<div style="display:flex;align-items:center;gap:16px;margin-bottom:12px;">{logo}<div class="t28" style="font-weight:600;width:300px;">{n}</div><span class="ph" style="background:{color};margin:0;">{role}</span></div>'
S('repos', head('Structure · repos','Seven repos, one layout')+f'''<div class="row" style="align-items:flex-start;">
<div style="width:720px;flex:none;">{rrow('frontend','APP',BL,L('react',32))}{rrow('node-api','APP',BL,L('node',32))}{rrow('python-api','APP',BL,L('python',32))}{rrow('nginx-proxy','APP',BL,L('nginx',32))}{rrow('db','APP',BL,L('flyway',32))}{rrow('shared-library','PIPELINE',OR,L('jenkins',32))}{rrow('deploy','WHAT RUNS',GR.replace(GR,SL),L('git',32))}</div>
<div style="flex:1;"><div class="code"><p class="dim"># every app repo looks like this</p><p>src/ or app/, tests/</p><p><span class="hi">Dockerfile</span></p><p><span class="hi">Jenkinsfile</span> <span class="dim">2 lines</span></p><p>.pre-commit-config.yaml</p><p>.forgejo/workflows/pre-merge.yml</p><p>renovate.json, .trivyignore</p></div>
<div class="note" style="margin-top:20px;font-size:26px;"><b>Deploy repo adds:</b> docker-compose.yml, envs/dev|staging|prod.env, scripts/deploy.sh</div></div>
</div>'''+aside('All seven live on Forgejo as secops-matrix-… repos. Names match the Jenkins jobs and registry images. Environment values never live in app code: only image tags in the deploy repo.'))

S('forgejo', head('Source host','Forgejo gates the merge, Jenkins does the heavy work')+f'''<div style="display:flex;align-items:center;gap:20px;margin-bottom:24px;">
<div style="width:230px;flex:none;">{L('forgejo',48)}<div style="font-size:30px;font-weight:700;color:{OR};margin-top:8px;">Forgejo Actions<br><span style="font-size:24px;font-weight:400;color:#4A5568;">seconds</span></div></div>
{pill('pre-commit hooks',OR)}{pill('secrets check',OR)}{pill('commit message format',OR)}<div style="font-size:30px;font-weight:700;color:{OR};">✓ required to merge</div></div>
<div style="display:flex;align-items:center;gap:20px;">
<div style="width:230px;flex:none;">{L('jenkins',48)}<div style="font-size:30px;font-weight:700;color:{BL};margin-top:8px;">Jenkins<br><span style="font-size:24px;font-weight:400;color:#4A5568;">minutes</span></div></div>
{pill('tests',BL)}{pill('SAST + SCA',BL)}{pill('build',BL)}{pill('image scan',BL)}<div style="font-size:30px;font-weight:700;color:{BL};">✓ status on the PR</div></div>
<div class="warnbox mt" style="margin-top:34px;"><b>If Forgejo Actions is not good enough:</b> set <span class="tool" style="margin:0;">preCommit: true</span> and Jenkins runs the same hooks first.</div>
<div class="note mt" style="margin-top:16px;"><b>Not run yet:</b> needs a real Forgejo with a docker runner.</div>'''+aside('The workflow is in all six repos as .forgejo/workflows/pre-merge.yml. Forgejo notifies Jenkins by webhook and Jenkins reports back, so the PR shows both checks.'))

# ci + supply merged
S('ci', head('Step 3 · Jenkins CI','Pipeline stages, in order')+f'''<p style="font-size:26px;font-weight:600;color:{BL};margin-bottom:10px;">EVERY BRANCH AND PR</p>
<div style="display:flex;">{chevs(['Checkout','Secrets','Tests','Security checks','Build','Image scan'],BL)}</div>
<p style="font-size:26px;font-weight:600;color:{TE};margin:30px 0 10px;">MAIN ONLY</p>
<div style="display:flex;">{chevs(['SBOM, push, sign','Bump tag','Deploy to dev','DAST scan','Notify'],TE)}</div>
<div class="row mt" style="margin-top:32px;"><div class="card" style="border-top-color:{TE};"><h3>Immutable tag</h3><p>git sha plus build number, never reused</p></div><div class="card" style="border-top-color:{TE};"><h3>SBOM</h3><p>syft lists every package in the image</p></div><div class="card" style="border-top-color:{TE};"><h3>Signed</h3><p>cosign signs; the server verifies before deploy</p></div></div>'''+aside('Cheap checks run first so a bad commit fails in seconds. Branches never publish or deploy. In the lab the signature transparency log was off because the sandbox could not reach it; keep it on in production.'))

# exceptions
S('exceptions', head('Vulnerability exceptions','When a finding cannot be fixed today')+f'''<div class="flow">
{step(1,RD,TXT('CVE',96,RD),'Build fails','CRITICAL with a fix')}{ARR}{step(2,AM,TXT('?',96,AM),'Owner decides','fix now, or accept')}{ARR}{step(3,BL,L('forgejo',64),'PR to .trivyignore','reason, owner, expiry')}{ARR}{step(4,TE,TXT('✓',96,TE),'Reviewed','by security')}{ARR}{step(5,RD,TXT('exp',96,RD),'Expires','build fails again')}
</div>
<div class="code" style="margin-top:34px;"><p class="dim"># .trivyignore  (example)</p><p class="dim"># openssl in base image, not reachable from our code. owner: platform-team</p><p><span class="or">CVE-2026-12345</span> <span class="hi">exp:2027-03-31</span></p></div>'''+aside('Trivy reads .trivyignore from the repo root and honours the exp: date, so an accepted risk switches back to a failure on its own. The CVE id here is a placeholder.'))

# deploy = cd + deploy.sh
dp=lambda t,c: f'<div class="bar" style="background:{c};font-size:26px;flex:1;text-align:center;padding:12px 10px;">{t}</div>'
S('deploy', head('Steps 5 and 6 · CD','From a tag in git to running containers')+f'''<div style="display:flex;gap:10px;align-items:center;">{dp('CI commits the tag',BL)}<div class="fa" style="flex:none;width:36px;margin:0;"></div>{dp('deploy job starts',BL)}<div class="fa" style="flex:none;width:36px;margin:0;"></div>{dp('files copied over SSH',SV)}<div class="fa" style="flex:none;width:36px;margin:0;"></div>{dp('deploy.sh on the host',SV)}</div>
<div class="flow" style="margin-top:36px;">
{step(1,SV,TXT('cosign',96,SV),'Verify','signed images only')}{ARR}{step(2,SV,L('registry',64),'Pull','new images')}{ARR}{step(3,SV,L('postgres',64),'Back up','pg_dump first')}{ARR}{step(4,SV,L('flyway',64),'Migrate','Flyway')}{ARR}{step(5,SV,L('docker',64),'Start','compose up')}{ARR}{step(6,SV,TXT('3×',96,SV),'Health','deep checks')}
</div>
<div class="row" style="margin-top:28px;">
<div class="card" style="border-top-color:{TE};"><div class="tag" style="color:{TE};">ALL PASS</div><p>release becomes the new good.env</p></div>
<div class="card" style="border-top-color:{RD};"><div class="tag" style="color:{RD};">ANY STEP FAILS</div><p>good.env restored, job fails</p></div></div>'''+aside('The same remote-deploy script is used by Jenkins and by a human. Verify and backup were added in the review and pass the stub test. Migrations are never rolled back, which is why the backup comes first.'))

S('secrets', head('Secrets and access','Who holds which key')+f'''<div class="row" style="align-items:stretch;">
{sz('Jenkins',BL,['deploy SSH key','cosign signing key','registry login','Mattermost webhook'],L('jenkins',40))}
{sz('Server',SV,['secrets.env per environment','database passwords','cosign.pub to verify','key-only SSH user'],L('linux',40))}
{sz('Forgejo',OR,['no secrets at all','code and tags only','hooks and gitleaks keep it so'],L('forgejo',40))}
</div>
<div class="note mt" style="margin-top:30px;"><b>Why:</b> one leak is not a full compromise. Rotate keys on a schedule; the deploy user is root-equivalent through Docker, so give it nothing else.</div>'''+aside('Next step: move the cosign key to a KMS or keyless signing, and restrict the deploy key in authorized_keys by source address.'))

# day-2 ops
def op(t,d,lg,c): return f'<div class="tile" style="flex:1;border-top:8px solid {c};display:flex;flex-direction:column;gap:12px;">{lg}<h3>{t}</h3><p>{d}</p></div>'
S('ops', head('Day 2 · operations','Running it after go-live')+f'''<div class="row" style="align-items:stretch;">
{op('Monitor','metrics and container health in Prometheus and Grafana',L('prometheus',48),CY)}{op('Alert','alerts to the same Mattermost channel',L('mattermost',48),CY)}{op('Back up','dumps copied off the host nightly; restore drill monthly',L('postgres',48),CY)}{op('Patch','Renovate PRs weekly; base images refreshed monthly',L('renovate',48),CY)}
</div>
<div class="warnbox" style="margin-top:30px;"><b>Recommended, not built yet.</b> None of these four run in the lab today. Today you have container health checks, rotated logs and on-host dumps.</div>'''+aside('A backup that has never been restored is a guess. Make the restore drill a calendar item with an owner.'))

# review
S('fixes', head('Review · defects and bad practices','Found by running it, then fixed in the code')+f'''<div class="row" style="align-items:stretch;">
<div class="card" style="border-top-color:{RD};"><div class="tag" style="color:{RD};">FOUND BY THE LAB RUN</div>{''.join(f'<p style="margin:0 0 12px;">{x}</p>' for x in ['nginx default config shadowed ours','health check passed with an API down','rollback missed most failures','rollback re-applied the failed tag','tests could not import the app','FastAPI pulled in 3 HIGH CVEs'])}</div>
<div class="card" style="border-top-color:{TE};"><div class="tag" style="color:{TE};">FIXED IN THIS REVIEW</div>{''.join(f'<p style="margin:0 0 12px;">{x}</p>' for x in ['no backup before migrations','any registry image could be deployed','report-only let CRITICAL findings ship','floating tool versions','Semgrep auto config sending metrics','dependencies bumped by hand'])}</div>
</div>'''+aside('Every item on both lists is fixed in the repos. The lab fixes ran end to end; the review fixes pass the deploy stub test and compile, but the new Jenkins stages have not run yet.'))

# library fixed
def lrow(code,box,helpers):
    hs=''.join(f'<span class="tool">{h}</span>' for h in helpers)
    return f'''<div style="display:flex;align-items:center;margin-bottom:28px;">
<div class="code" style="width:600px;flex:none;padding:20px 24px;">{code}</div>
<div style="width:90px;flex:none;text-align:center;"><p style="font-size:24px;font-weight:700;color:{OR};">@v1</p><div class="fa" style="margin:4px 0 0;min-width:0;"></div></div>
<div class="bar" style="background:{OR};width:330px;flex:none;text-align:center;font-size:30px;padding:26px 10px;">{box}</div>
<div class="fa" style="flex:none;width:50px;margin:0;"></div>
<div style="flex:1;">{hs}</div></div>'''
S('library', head('Reuse · the library','How a Jenkinsfile becomes a full pipeline')
 +'<p style="font-size:26px;font-weight:600;color:#4A5568;margin-bottom:10px;">IN EVERY APP REPO</p>'
 +lrow('<p><span class="hi">@Library</span>(\'secops-shared-lib@v1\') _</p><p>standardPipeline(name: \'node-api\', type: \'node\')</p>'.replace("name: 'node-api', ","name: 'node-api',</p><p>  "),'standardPipeline',['langTest','publishImage','bumpTag','releaseNotes','notifyMattermost'])
 +'<p style="font-size:26px;font-weight:600;color:#4A5568;margin-bottom:10px;">IN THE DEPLOY REPO</p>'
 +lrow('<p><span class="hi">@Library</span>(\'secops-shared-lib@v1\') _</p><p>deployPipeline()</p>','deployPipeline',['deployCompose','notifyMattermost'])
 +'<div class="note"><b>Set up once:</b> Jenkins Global Pipeline Libraries, name secops-shared-lib, default v1. Never edit v1 in place: test as @v1.1-rc, then move the tag.</div>'
 +aside('Each file in vars/ becomes a global step named after the file. Pinning @v1 means a library change reaches a repo only when the tag moves.'))

# onboard + prereq
S('onboard', head('Reuse · onboarding','Adding a new project takes six steps')+f'''<div style="display:flex;flex-wrap:wrap;gap:28px;">
{ob(1,'Create the repo','Dockerfile and tests')}{ob(2,'Add the CI files','Jenkinsfile at @v1, Forgejo workflow, hooks, renovate.json')}{ob(3,'Add the Jenkins job','one multibranch entry in the config')}
{ob(4,'Add to deploy repo','a *_TAG line and a compose service')}{ob(5,'Protect main','PR, review, required checks')}{ob(6,'Merge to main','watch it reach dev')}
</div>
<div class="note mt" style="margin-top:28px;"><b>Needed once, before the first project:</b> Jenkins with the library registered, a server with Docker and a deploy user, a registry with TLS, Forgejo with a runner, a Mattermost webhook.</div>'''+aside('Jenkins config is code (JCasC), so a new project is a reviewed pull request rather than clicks in a UI.'))

# status + proof
def st(big,t): return f'<div class="card" style="border-top-color:#2EC4B6;padding:20px 24px;"><div class="big" style="font-size:60px;">{big}</div><p>{t}</p></div>'
S('status', head('Status','Proven, and still open')+f'''<div class="row">{st('5 / 5','components through CI and deployed to dev')}{st('✓','image signature verified')}{st('dev → staging','promotion run')}{st('auto','rollback kept the site up')}</div>
<div class="row mt" style="align-items:stretch;margin-top:24px;"><div class="card" style="border-top-color:#2EC4B6;"><h3 style="margin-bottom:12px;">Also done</h3>{stl('#2EC4B6',[('✓','release-note posts (stand-in)'),('✓','backup and signature check (stub test)'),('✓','pinned tools, CRITICAL gate (in code)')])}</div>
<div class="card" style="border-top-color:#F59E42;"><h3 style="margin-bottom:12px;">Still open</h3>{stl('#F59E42',[('○','new Jenkins stages not run yet'),('○','prod gate, real Forgejo and Mattermost'),('○','frontend and nginx builds may fail the CRITICAL gate')])}</div></div>''','dark')
slides['status']=slides['status'].replace('</section>','<aside>The server is this sandbox machine: Jenkins, a local registry and an SSH deploy user ran here. Refresh the frontend and nginx base images before turning on the gate in earnest.</aside>\n</section>')

# notes where missing
for k in ('branching','onboard','decisions','arch','ladder','promote','notify','recover','corrections','devsecops','reuse'):
    if '<aside>' not in slides[k]:
        slides[k]=slides[k].replace('</section>','<aside>Pause here for questions before moving on.</aside>\n</section>')
slides['decisions']=slides['decisions'].replace('<aside>Pause here for questions before moving on.</aside>','<aside>Each choice is reversible; the shared library keeps the pipeline the same if the deploy target changes later.</aside>')

# fill sparse slides: larger type and padding
for k in ('corrections','recover'):
    slides[k]=slides[k].replace('class="t26"','class="t28"').replace('class="tile" style="','class="tile" style="padding:30px 28px;')
slides['corrections']=slides['corrections'].replace('margin-bottom:16px;','margin-bottom:22px;')
slides['recover']=slides['recover'].replace('margin-bottom:18px;','margin-bottom:26px;').replace('class="bar" style="background','class="bar" style="font-size:30px;display:flex;align-items:center;background')
slides['fixes']=slides['fixes'].replace('<p style="margin:0 0 12px;">','<p style="margin:0 0 18px;font-size:28px;">')
slides['decisions']=slides['decisions'].replace('<div class="card" style="','<div class="card" style="padding:34px 32px;').replace('<p><b','<p style="font-size:28px;margin-top:10px;"><b').replace('<p style="margin-top:8px;"><b','<p style="font-size:28px;margin-top:10px;"><b')
slides['secrets']=slides['secrets'].replace('<p class="t28" style="margin-bottom:8px;">','<p class="t28" style="margin-bottom:18px;">')
slides['promote']=slides['promote'].replace('font-size:24px;line-height:1.6;','font-size:24px;line-height:1.9;')
slides['ops']=slides['ops'].replace('<div class="tile" style="flex:1;','<div class="tile" style="flex:1;padding:30px 26px;min-height:380px;')
