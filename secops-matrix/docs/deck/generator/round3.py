import re
B.update({'shield':'bfdd3c619e6de82a88d987ec9db55de0','pulse':'a40308580b3770b59a6b0104cdf06e80','question':'7b8c00eab11453a7ef238dae1e98e216','calendar':'0d95789c7701d239cc0509dc93f4085a','alert':'74abdbeb0fae75c88c7f531dd2d981ff','check':'5d5bdc5d978cd52be8ab229a669b1c3a','globe':'c2a4d792aec5219a056754c35b7a8516','lock':'9bee47580ce3f333adb2ad6b275e37a6'})
NAMES.update({'shield':'Shield','pulse':'Health check','question':'Decision','calendar':'Expiry','alert':'Warning','check':'Approved','globe':'Browser','lock':'Lock'})
SV='#A21CAF'

# 3. text tiles -> icons
ICON={'cosign':'shield','3×':'pulse','?':'question','exp':'calendar','CVE':'alert','✓':'check'}
def swap(m):
    w=m.group(2)
    return L(ICON[w],56) if w in ICON else m.group(0)
for k in list(slides):
    slides[k]=re.sub(r'<div class="lg" style="width:(\d+)px;height:\d+px;font-family:[^"]*">([^<]+)</div>',swap,slides[k])
    slides[k]=slides[k].replace('🔒 ',f'<img src="/_blob/{B["lock"]}" alt="Lock icon" style="width:28px;height:28px;vertical-align:-4px;margin-right:10px;">')
slides['arch']=slides['arch'].replace('<div class="lg" style="width:130px;height:130px;margin:0 auto 10px;font-size:64px;">🌐</div>',f'<div style="display:flex;justify-content:center;margin-bottom:10px;">{L("globe",72)}</div>')

# 2. you-are-here strip, 5. point titles, no eyebrow
STEPS=[('Laptop',VI),('Forgejo',OR),('CI',BL),('Registry',TE),('Deploy repo',SL),('Server',SV),('Notify',CY)]
def strip(active):
    out=''
    for i,(n,c) in enumerate(STEPS,1):
        on=i in active
        dot=f'<div style="width:26px;height:26px;border-radius:13px;background:{c if on else "#CBD2DB"};flex:none;"></div>'
        out+=f'<div style="display:flex;align-items:center;gap:10px;">{dot}<span style="font-size:24px;font-weight:{700 if on else 500};color:{c if on else "#8A96A8"};">{n}</span></div>'
        if i<7: out+='<div style="flex:1;height:3px;background:#DDE2E8;margin:0 14px;"></div>'
    return f'<div style="display:flex;align-items:center;margin-bottom:26px;">{out}</div>'
WHERE={'laptop':[1],'branching':[1,2],'forgejo':[2],'ci':[3,4],'exceptions':[3],'deploy':[5,6],'promote':[5,6],'notify':[7]}
TITLES={'map':'Seven steps from laptop to production','laptop':'Feedback in seconds, before anything is shared','ladder':'Dev is automatic; staging and prod are deliberate','arch':'Five services, one public port','repos':'Seven repos, one predictable layout','branching':'Short branches, one protected main','forgejo':'Forgejo gates the merge; Jenkins does the heavy work','ci':'Everything is tested and scanned; only main ships','devsecops':'Security at every phase, not only in CI','exceptions':'Exceptions are allowed, but they expire','deploy':'Any failed step rolls back to the last good release','promote':'Promotion never rebuilds: prod runs what staging tested','notify':'The team hears about every release without asking','secrets':'No single place holds every key','recover':'Three ways back to a working site','ops':'After go-live: monitor, alert, back up, patch','corrections':'We kept your plan and closed four gaps','fixes':'Real runs found the bugs; the review fixed the habits','reuse':'A new project gets the whole pipeline in two lines','library':'Two lines pull in the whole pipeline, pinned to v1','onboard':'A new project is six steps','decisions':'Four choices, and what each one costs','status':'Proven on a real server, with a few items open'}
def retitle(k,html):
    html=re.sub(r'<p class="eyebrow">.*?</p>\n','',html,count=1)
    html=re.sub(r'<h2>.*?</h2>',f'<h2>{TITLES[k]}</h2>',html,count=1)
    if k in WHERE: html=html.replace('<h2>',strip(WHERE[k])+'<h2>',1)
    return html

# 8. decisions redesign
def dcard(lg,t,gain,cost,big=False):
    hs='44px' if big else '30px'; fs='30px' if big else '24px'
    return f'<div class="card" style="display:flex;flex-direction:column;gap:14px;{"flex:1.25;" if big else ""}">{L(lg,56 if big else 32)}<div style="font-family:\'Space Grotesk\',Arial,sans-serif;font-size:{hs};font-weight:700;line-height:1.1;">{t}</div><p style="font-size:{fs};color:#1E2A3A;"><b style="color:{GR};">Gain</b> {gain}</p><p style="font-size:{fs};color:#1E2A3A;"><b style="color:{RD};">Cost</b> {cost}</p></div>'
S('decisions', '<h2>x</h2>'+f'''<div class="row" style="align-items:stretch;">
{dcard('docker','Docker Compose, not Argo CD or Kubernetes','simple to run, debug and fix by hand on one host','no failover or autoscaling; revisit when you need either',True)}
<div style="flex:1;display:flex;flex-direction:column;gap:20px;">
{dcard('git','Separate deploy repo','one audited record of what runs where','one more repo and a tag-bump step')}
{dcard('shield','CRITICAL findings block','HIGH is report-only, so old images do not stop work','each exception needs an owner and expiry')}
</div>
<div style="flex:1;display:flex;flex-direction:column;gap:20px;">
{dcard('forgejo','Trunk-based branching','small changes and fast feedback','needs strong CI and a protected main')}
<div class="card" style="background:#E4F2EF;border-color:#BFE0D9;"><p style="font-size:26px;color:#14323A;">Every choice is reversible. The shared library keeps the pipeline the same if the deploy target changes.</p></div>
</div></div>'''+aside('Compose is the biggest bet; everything else follows common practice. Revisit Compose if uptime targets need failover.'))

# 7. cover hero + closing slide
def hero(n,lg,c): return f'<div style="display:flex;flex-direction:column;align-items:center;gap:12px;width:170px;">{L(lg,64)}<span style="font-size:26px;font-weight:600;color:#E9EEF5;">{n}</span><div style="width:60px;height:6px;border-radius:3px;background:{c};"></div></div>'
HA='<div style="flex:1;height:4px;background:#3A5070;margin-top:-60px;"></div>'
S('cover', f'''<p class="eyebrow">Delivery flow · tested on a real server</p>
<h1 style="font-size:96px;">Secops-matrix: from laptop to production</h1>
<p class="lead">One reusable Jenkins pipeline, Forgejo as the gate, signed images, Compose deploys over SSH, release notes in Mattermost.</p>
<div style="display:flex;align-items:center;margin-top:70px;">{hero('Laptop','git',VI)}{HA}{hero('Forgejo','forgejo',OR)}{HA}{hero('Jenkins','jenkins',BL)}{HA}{hero('Registry','registry',TE)}{HA}{hero('Server','linux',SV)}{HA}{hero('Mattermost','mattermost',CY)}</div>'''+aside('One change, followed from a laptop to production. Sections: the big picture, structure, the pipeline, deploy and operate, review, decisions.'),'dark')
def ask(n,t,d,c): return f'<div style="flex:1;border-top:8px solid {c};padding-top:26px;"><div style="font-family:\'Space Grotesk\',Arial,sans-serif;font-size:96px;font-weight:700;color:{c};line-height:1;">{n}</div><h3 style="font-size:40px;margin:18px 0 12px;color:#F5F7FA;">{t}</h3><p class="t28 mute">{d}</p></div>'
S('next', '<p class="eyebrow">Next steps</p><h2 style="font-size:80px;">Three things to do next</h2>'+f'''<div class="row" style="gap:56px;margin-top:40px;">
{ask('1','Refresh base images','frontend and nginx, so the CRITICAL gate can stay on','#2EC4B6')}
{ask('2','Connect Forgejo and Mattermost','real runner, real webhook, branch protection on main','#F59E42')}
{ask('3','Run the prod gate once','promote to prod with a release-manager approval','#F87171')}
</div>'''+aside('Close on these three asks. Each one turns a "not run yet" on the status slide into a "done".'),'dark')

# 1. section dividers
def divider(id,num,title,items):
    li=''.join(f'<p class="t28 mute" style="margin:0 0 12px;">{x}</p>' for x in items)
    S(id, f'''<div style="display:flex;gap:90px;align-items:center;height:100%;">
<div style="font-family:'Space Grotesk',Arial,sans-serif;font-size:260px;font-weight:700;color:#2EC4B6;line-height:1;">{num}</div>
<div><h1 style="font-size:96px;margin-bottom:30px;">{title}</h1>{li}</div></div>'''+aside(f'Section {num}: {title}.'),'dark')
divider('d1','01','The big picture',['the flow on one page','how a developer works','environments and the app'])
divider('d2','02','Structure and rules',['repos and layout','branching','the Forgejo gate'])
divider('d3','03','The pipeline',['CI stages','DevSecOps at every phase','vulnerability exceptions'])
divider('d4','04','Deploy and operate',['deploy and rollback','promotion and notifications','secrets, recovery, day 2'])
divider('d5','05','Review and reuse',['corrections and fixes','reusing the library','onboarding'])
divider('d6','06','Decisions and next steps',['trade-offs','status','what to do next'])

for k in list(slides):
    if k in TITLES: slides[k]=retitle(k,slides[k])

# 6. vertical centring: wrap body after h2
for k in list(slides):
    if k in TITLES and k!='branching':
        h=slides[k]
        i=h.index('</h2>')+5
        j=h.rfind('<aside>') if '<aside>' in h else h.rfind('</section>')
        slides[k]=h[:i]+'\n<div class="body">'+h[i:j]+'</div>\n'+h[j:]
