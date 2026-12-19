for k in ('structure','options'): slides.pop(k,None)

def phase(name,color,items):
    mk={'y':('✓',GR),'n':('+',BL),'r':('○',AM)}
    li=''.join(f'<p style="font-size:26px;line-height:1.25;margin:0 0 14px;"><span style="color:{mk[m][1]};font-weight:800;">{mk[m][0]}</span> {t}</p>' for m,t in items)
    return f'<div style="flex:1;display:flex;flex-direction:column;"><div class="bar" style="background:{color};text-align:center;padding:14px 8px;border-radius:14px 14px 0 0;">{name}</div><div class="tile" style="flex:1;border-radius:0 0 14px 14px;padding:16px 14px;">{li}</div></div>'
S('devsecops', head('Complete DevSecOps pipeline','Security at every phase, not only in CI')+f'''<div style="display:flex;gap:14px;height:470px;">
{phase('Plan',VI,[('y','trunk-based, protected main'),('r','threat model per feature'),('r','signed commits')])}
{phase('Code',VI,[('y','pre-commit hooks'),('y','Forgejo gate'),('y','secrets scan'),('y','SAST')])}
{phase('Build',BL,[('y','SCA, two tools'),('y','licences'),('y','Dockerfile and IaC'),('n','pinned tool versions')])}
{phase('Test',BL,[('y','unit tests'),('y','image scan'),('n','CRITICAL always blocks')])}
{phase('Release',TE,[('y','immutable tag'),('y','SBOM'),('y','signed image')])}
{phase('Deploy',GR,[('n','verify signature'),('n','DB backup first'),('y','health + rollback'),('y','prod approval')])}
{phase('Operate',CY,[('y','DAST on dev'),('n','Renovate updates'),('r','monitoring, alerts'),('r','off-host backups')])}
</div>
<p class="t26" style="margin-top:22px;"><b style="color:{GR};">✓</b> in place &nbsp;&nbsp; <b style="color:{BL};">+</b> added in this review &nbsp;&nbsp; <b style="color:{AM};">○</b> recommended next</p>'''+aside('Deploy changes pass the stub test; the new Jenkins stages are in code but have not run in the lab yet.'))

S('deploy', head('Step 6 · the server','deploy.sh: every step checked, any failure rolls back')+f'''<div class="flow">
{step(1,GR,TXT('cosign',96,GR),'Verify','only our signed images')}{ARR}{step(2,GR,L('docker',64),'Pull','new images')}{ARR}{step(3,GR,L('postgres',64),'Back up','pg_dump first')}{ARR}{step(4,GR,L('flyway',64),'Migrate','Flyway')}{ARR}{step(5,GR,L('docker',64),'Start','compose up, wait')}{ARR}{step(6,GR,TXT('3×',96,GR),'Health','three deep URLs')}
</div>
<div class="row mt" style="margin-top:36px;">
<div class="card" style="border-top-color:{GR};"><div class="tag" style="color:{GR};">ALL GREEN</div><h3>New known-good release</h3><p>release.env is copied to good.env.</p></div>
<div class="card" style="border-top-color:{RD};"><div class="tag" style="color:{RD};">ANY STEP FAILS</div><h3>Restore good.env</h3><p>Containers return to the last healthy release and the job fails.</p></div></div>
<div class="note mt" style="margin-top:24px;"><b>Why backup first:</b> migrations are never rolled back. The last 7 dumps are kept; copy them off the host.</div>'''+aside('Verify and backup were added in this review and pass the deploy stub test, including a refused unsigned image.'))

def corr(a,b): return f'<div style="display:flex;align-items:stretch;margin-bottom:16px;"><div class="tile" style="width:620px;flex:none;border-radius:14px 0 0 14px;background:#EEF1F5;"><p class="t26" style="color:#4A5568;">{a}</p></div><div class="tile" style="flex:1;border-radius:0 14px 14px 0;border-left:10px solid {TE};"><p class="t26" style="color:#0F1B2D;">{b}</p></div></div>'
S('corrections', head('Review · the original plan','What we kept, and what we corrected')+'<div style="display:flex;margin-bottom:10px;"><p class="t26" style="width:620px;font-weight:700;color:#4A5568;">Original idea</p><p class="t26" style="font-weight:700;color:#0B7A6F;">Corrected to</p></div>'
 +corr('Pre-commit on Forgejo, or Jenkins for everything','Both layers: hooks on the laptop for speed, Forgejo as the required gate, Jenkins repeats the key checks')
 +corr('Scans in report-only mode','Report HIGH, but a CRITICAL with a fix always blocks. Exceptions go in .trivyignore with a reason and expiry')
 +corr('Deploy over SSH, or manually','Manual is fine only as a commit to the deploy repo plus the same script. Never edit a server by hand')
 +corr('Docker Compose instead of Argo CD','Right for one host. Move to Kubernetes only when you need failover or scaling')
 +aside('Each correction keeps your intent and closes the gap that made it risky.'))

def fx(a,b): return f'<div style="display:flex;align-items:center;gap:18px;margin-bottom:14px;"><div class="tile" style="width:700px;flex:none;border-left:10px solid {RD};padding:14px 22px;"><p class="t26" style="color:#0F1B2D;">{a}</p></div><div class="fa" style="flex:none;width:56px;margin:0;min-width:0;"></div><div class="tile" style="flex:1;border-left:10px solid {GR};padding:14px 22px;"><p class="t26" style="color:#0F1B2D;">{b}</p></div></div>'
S('fixes', head('Review · bad practices removed','Fixed in the code during this review')
 +fx('Migrations ran with no backup','pg_dump before every migration')
 +fx('Any image in the registry could be deployed','cosign verify on the host first')
 +fx('Report-only let CRITICAL findings ship','CRITICAL with a fix fails the build')
 +fx('Floating versions: ZAP :stable, pre-commit','pinned versions everywhere')
 +fx('Semgrep "auto" config, metrics uploaded','pinned p/ci pack, metrics off')
 +fx('Dependencies bumped by hand','Renovate config in every repo')
 +'<div class="warnbox" style="margin-top:8px;font-size:26px;"><b>Still to do:</b> Jenkins agents without the host Docker socket, cosign key in a KMS, Forgejo actions pinned by SHA.</div>')

S('status', head('Status','Done, and still open')+f'''<div class="row" style="align-items:stretch;"><div class="card" style="border-top-color:#2EC4B6;"><h3 style="margin-bottom:18px;">Done and run</h3>{stl('#2EC4B6',[('✓','5 components through CI and deployed'),('✓','signing, tag bump, promote'),('✓','auto rollback'),('✓','release-note posts (stand-in)'),('✓','backup and signature check (stub test)')])}</div>
<div class="card" style="border-top-color:#F59E42;"><h3 style="margin-bottom:18px;">Still open</h3>{stl('#F59E42',[('○','new Jenkins stages: not run yet'),('○','prod gate, real Forgejo and Mattermost'),('○','Renovate bot and off-host backups'),('○','frontend and nginx base images need refresh'),('○','CRITICAL gate may fail those builds until then')])}</div></div>''','dark')

S('decisions', head('Decisions','Choices we made, and what we gave up')+f'''<div class="row">{dec('Compose over Argo or Kubernetes','simple to run and debug by hand','one host, no failover',BL)}{dec('Separate deploy repo','one audited record of what runs','one more repo and a tag bump',GR)}</div>
<div class="row mt" style="margin-top:24px;">{dec('HIGH report-only, CRITICAL blocks','old base images do not stop all work','exceptions need an owner and expiry',AM)}{dec('Trunk-based branching','small changes, fast feedback','needs strong CI and a protected main',VI)}</div>''')
