import json,re
base='/tmp/claude-0/s/590334595341/scratchpad/deck/project/'
order=json.load(open(base+'deck.json'))['order']
ic='/tmp/claude-0/s/590334595341/scratchpad/icons/out/'
blob={'3c428ba443ff23393aa8c1963ec58f97':'jenkins','5a66a80ab9d21e7a0412ed0e01c07450':'docker','cbeb57c8a9328ea3bbca512b69b5fb50':'git','9ba15d71a8fabb41b401dfbd0713c273':'nginx','0f239b3320064d415c0433f0527614af':'react','6773777a4b97777644725b04979eb742':'nodedotjs','14b82c44f8b2cdf3083a77ed7fd84c0b':'python','088cf9a20f730af24c70e41a2c3fb87a':'postgresql','fd7cd0fc3dff11f5a0265356eca3c949':'mattermost','8459edef101f8fde2ad20dce010249bf':'flyway','018f36766ddaad4c5769d1a09dddb584':'trivy','1ef27e33274924881b490f6b9665bfd8':'forgejo','898a3d368832dd2b6a60f30eb30a6390':'harbor','a2df368f2942192cd4ec2ec63a15f518':'linux','5fc2c4d6e744a8f8e079f68255c719f6':'renovate','a9f15f7b68941e1de22ebe1384d01511':'prometheus','d1c1d3d3757e58766ae865e6091df07f':'grafana'}
ic2='/tmp/claude-0/s/590334595341/scratchpad/icons/line/'
line={'bfdd3c619e6de82a88d987ec9db55de0':'shield','a40308580b3770b59a6b0104cdf06e80':'pulse','7b8c00eab11453a7ef238dae1e98e216':'question','0d95789c7701d239cc0509dc93f4085a':'calendar','74abdbeb0fae75c88c7f531dd2d981ff':'alert','5d5bdc5d978cd52be8ab229a669b1c3a':'check','c2a4d792aec5219a056754c35b7a8516':'globe','9bee47580ce3f333adb2ad6b275e37a6':'lock'}
css=open(base+'deck.css').read()
out=['<!doctype html><meta charset=utf-8><style>*{box-sizing:border-box}body{margin:0;background:#888}',css,'section{width:1920px;height:1080px;position:relative;margin:0 0 20px;} </style>']
for i in order:
    s=open(f'{base}slides/{i}.html').read()
    s=re.sub(r'<aside>.*?</aside>','',s,flags=re.S)
    for k,v in blob.items(): s=s.replace('/_blob/'+k,ic+v+'.svg')
    for k,v in line.items(): s=s.replace('/_blob/'+k,ic2+v+'.svg')
    out.append(s)
open('chk/all.html','w').write('\n'.join(out))
