from pathlib import Path
import base64
folder=Path('assets/terrain/Valley')
def data(p):
 return 'data:image/'+('jpeg' if p.suffix=='.jpg' else 'png')+';base64,'+base64.b64encode(p.read_bytes()).decode()
html='''<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width, initial-scale=1"><title>Rice Land • Camera comparison</title>
<style>body{background:#101d1c;color:#f1ecdd;font:16px system-ui;margin:3% auto;width:min(94%,1380px)}h1{font:normal 34px Georgia;margin-bottom:6px}p{color:#aec4bb}article{position:relative;aspect-ratio:16/9;overflow:hidden;cursor:ew-resize;touch-action:none}img{position:absolute;width:100%;height:100%;pointer-events:none}i{position:absolute;top:0;height:100%;width:2px;background:#fff;pointer-events:none}button{background:#22403b;color:inherit;padding:9px 14px;border-radius:5px;border:1px solid #54796a;font-size:15px}button.on{background:#e6c789;color:#10211b}nav,footer{display:flex;align-items:center;gap:12px;margin:14px 0;flex-wrap:wrap}input{flex:1;accent-color:#e6c789}output{min-width:45px}</style>
<h1>Rice Land &nbsp; / &nbsp; Valley</h1><p>Drag across the image to compare the terrain with your reference. Choose Overlay to check landmark alignment.</p>
<nav><button class=on>005 · Valley</button><button>028 · Fields</button><span style="flex:1"></span><button class=on>Split</button><button>Overlay</button></nav>
<article><img id=terrain><img id=ref><i></i></article>
<footer>0% reference<input aria-label="Reference amount" type=range min=0 max=100 value=50>100% reference <output>50%</output></footer>
<p>Both cameras use estimated lenses and positions. The blue-grey ground marks the channel. Buildings, bridges, water and plants are absent from the terrain render.</p>
<script>const sources=['''
for i,n in [('005','Valley'),('028','Basin')]:
 html+="['"+data(folder/(n+'.png'))+"','"+data(Path.home()/'Downloads'/'Rice Land'/'Frames'/('frame_'+i+'.jpg'))+"'],"
html+='''];let view=0,mode=0;const ref=document.getElementById('ref'),terrain=document.getElementById('terrain'),buttons=document.querySelectorAll('button'),range=document.querySelector('input'),area=document.querySelector('article'),line=document.querySelector('i');
function draw(){let v=range.value;ref.style.opacity=mode?v/100:1;ref.style.clipPath=mode?'none':'inset(0 '+(100-v)+'% 0 0)';line.style.left=v+'%';line.hidden=mode;document.querySelector('output').value=v+'%'}
function select(k){if(k<2){view=k;terrain.src=sources[k][0];ref.src=sources[k][1]}else mode=k-2;buttons.forEach((b,i)=>b.classList.toggle('on',i===view||i===2+mode));draw()}
buttons.forEach((b,i)=>b.onclick=()=>select(i));range.oninput=draw;function slide(e){let r=area.getBoundingClientRect();range.value=100*(e.clientX-r.left)/r.width;draw()}area.onpointerdown=e=>{area.setPointerCapture(e.pointerId);slide(e)};area.onpointermove=e=>{if(area.hasPointerCapture(e.pointerId))slide(e)};select(0)</script>'''
(folder/'Compare.html').write_text(html)
