import React,{useMemo,useRef,useState,useEffect} from 'react'
import {Icon,levels,colors,duration,time} from './shared'

function project([lon,lat]){
 return [(lon+180)/360,(1-Math.asinh(Math.tan(lat*Math.PI/180))/Math.PI)/2]
}
function layout(data,width,height){
 let left=1,top=1,right=0,bottom=0
 for(const r of data.routes) for(const coordinate of r.geometry){
  const [x,y]=project(coordinate)
  left=Math.min(left,x); right=Math.max(right,x)
  top=Math.min(top,y); bottom=Math.max(bottom,y)
 }
 const scale=Math.min((width-118)/(right-left),(height-120)/(bottom-top))
 const ox=width/2-(left+right)*scale/2, oy=height/2-(top+bottom)*scale/2
 function xy(coord){
  const [x,y]=project(coord)
  return [ox+x*scale,oy+y*scale]
 }
 function path(coords){
  let points=[],previous
  for(const coord of coords){
   const [x,y]=xy(coord)
   if(previous&&Math.hypot(previous[0]-x,previous[1]-y)<.25&&coord!==coords.at(-1)) continue
   previous=[x,y]
   points.push(x.toFixed(2)+','+y.toFixed(2))
  }
  return 'M'+points.join('L')
 }
 return {scale,ox,oy,xy,paths:data.routes.map(r=>path(r.geometry)),path}
}

function Tiles({geo,zoom,tx,ty,w,h}){
 const z=Math.min(18,Math.max(0,Math.round(Math.log2(geo.scale*zoom/256))))
 const size=geo.scale*zoom/2**z, x0=tx+geo.ox*zoom,y0=ty+geo.oy*zoom
 const tiles=[]
 for(let x=Math.max(0,Math.floor(-x0/size));x<2**z&&x0+x*size<w;x++){
  for(let y=Math.max(0,Math.floor(-y0/size));y<2**z&&y0+y*size<h;y++){
   tiles.push(<image key={[z,x,y].join('/')} x={x0+x*size} y={y0+y*size} width={size+.4} height={size+.4} href={'https://tile.openstreetmap.org/'+z+'/'+x+'/'+y+'.png'}/>)
  }
 }
 return <g opacity=".78">{tiles}</g>
}

const towns=[
 ['Peoria',-89.59,40.69],['Springfield',-89.65,39.8],['St. Louis',-90.2,38.63],
 ['Indianapolis',-86.16,39.77],['Fort Wayne',-85.14,41.08],['Louisville',-85.76,38.25],
 ['Cincinnati',-84.51,39.1],['Lexington',-84.49,38.05],['Memphis',-90.05,35.15],
 ['Knoxville',-83.92,35.96],['Columbus',-83,39.96],['Detroit',-83.05,42.33],
 ['Kansas City',-94.58,39.1],['Des Moines',-93.62,41.59],['Little Rock',-92.29,34.75],
 ['Evansville',-87.57,37.97],['Dayton',-84.19,39.76],['Cleveland',-81.69,41.5],
 ['Davenport',-90.58,41.52],['Columbia',-92.33,38.95],['Toledo',-83.55,41.65]
]
const rivers=[
 [[-91,44],[-90.58,41.52],[-91.4,40.4],[-90.2,38.63],[-89.5,37.3],[-89.15,37],[-90.05,35.15],[-91.2,33]],
 [[-80,41],[-82.6,38.4],[-84.51,39.1],[-85.76,38.25],[-86.2,38],[-86.55,38.2],[-87.57,37.97],[-88.1,37.9],[-88.6,37.1],[-89.15,37]],
 [[-97,41],[-94.58,39.1],[-93.1,39.3],[-92.2,38.6],[-90.2,38.8]]
]
const roads=[[12,19,2,15,5,6,10,17],[13,18,0,3,16,10],[14,8,[-86.78,36.16],9],[2,1,0,[-87.63,41.88],20,17],[18,1,2,8],[4,3,5,[-86.78,36.16]],[11,20,16,6,7,9],[2,3,4,11],[12,13],[5,7],[0,1],[18,[-87.63,41.88],4]]
const states=[['MISSOURI',-92,38],['ILLINOIS',-89.85,40.2],['INDIANA',-86.3,40.94],['OHIO',-82.5,40.64],['KENTUCKY',-84.4,37.25],['TENNESSEE',-88.55,35.65],['IOWA',-92.55,42.1]]
const SampleBase=React.memo(function SampleBase({geo}){
 const pos=coord=>'translate('+geo.xy(coord)+')'
 return <g>
 <path d={geo.path([[-87.9,45],[-87.8,42.5],[-87.63,41.88],[-87.42,41.62],[-87.1,41.63],[-86.6,41.9],[-86.2,42.8],[-86.4,43.6],[-86.2,45]])} fill="#aad6ed"/>
 {rivers.map((line,i)=><path key={i} d={geo.path(line)} stroke="#a6d3e6" strokeWidth="3" fill="none"/>)}
 {roads.map((line,i)=><path key={i} d={geo.path(line.map(t=>Array.isArray(t)?t:towns[t].slice(1)))} fill="none" stroke="white" strokeWidth="2.5"/>)}
 {states.map(([name,...coord])=><text key={name} transform={pos(coord)} textAnchor="middle" fontSize="10" letterSpacing="2" fill="#84988a">{name}</text>)}
 {towns.map(([name,...coord])=>!['Columbia','Lexington'].includes(name)&&<g key={name} transform={pos(coord)}><circle r="2" fill="#819295"/><text x="5" y="4" fill="#53666b" fontSize="11">{name}</text></g>)}
 </g>
})

export default function MapView({data,route,choose,point,inspect}){
 const [hour,setHour]=useState(0), [heat,setHeat]=useState(true)
 const [zoom,setZoom]=useState(1), [pan,setPan]=useState([0,0])
 const [w,setWidth]=useState(800), h=420
 const ref=useRef(), drag=useRef(), moved=useRef(false)
 useEffect(()=>{
  const observer=new ResizeObserver(([entry])=>setWidth(Math.max(220,entry.contentRect.width)))
  observer.observe(ref.current)
  return ()=>observer.disconnect()
 },[])
 const geo=useMemo(()=>layout(data,w,h),[data,w])
 const tx=w*(1-zoom)/2+pan[0], ty=h*(1-zoom)/2+pan[1]
 function position(coord){
  const [x,y]=geo.xy(coord)
  return 'translate('+(x*zoom+tx)+','+(y*zoom+ty)+')'
 }
 function adjust(z){
  setPan(z===1?[0,0]:pan.map(v=>v*z/zoom))
  setZoom(z)
 }
 function move(e){
  if(!drag.current||!e.buttons)return
  const [x,y,a,b]=drag.current
  if(Math.hypot(e.clientX-x,e.clientY-y)<4)return
  moved.current=true
  e.currentTarget.setPointerCapture(e.pointerId)
  setPan([a+e.clientX-x,b+e.clientY-y])
 }
 const order=data.routes.map((r,i)=>i).sort((a,b)=>Number(data.routes[a]===route)-Number(data.routes[b]===route))
 return <>
 <div className="map" ref={ref}>
 <svg width="100%" height={h} aria-label="Trip routes and arrival risk" onPointerDown={e=>{moved.current=false;drag.current=[e.clientX,e.clientY,...pan]}} onPointerMove={move} onPointerUp={()=>drag.current=null} onPointerCancel={()=>drag.current=null}
 onClickCapture={e=>{if(moved.current&&e.detail)e.stopPropagation()}}>
 <defs>
 {colors.map((color,i)=><radialGradient key={i} id={'risk'+i}><stop stopColor={color} stopOpacity={i===0?.25:.56}/><stop offset="100%" stopColor={color} stopOpacity="0"/></radialGradient>)}
 </defs>
 {data.mode==='live'&&<Tiles {...{geo,zoom,tx,ty,w,h}}/>}
 <g transform={'translate('+tx+','+ty+') scale('+zoom+')'}>
 {data.mode==='demo'&&<SampleBase geo={geo}/>}
 {heat&&<g opacity=".76">{data.corridor.map((cell,i)=>{
 const [x,y]=geo.xy(cell.coordinate)
 return <circle key={i} cx={x} cy={y} r={Math.max(26,Math.min(68,geo.scale/640))} fill={'url(#risk'+cell.hours[hour].risk+')'}/>
 })}</g>}
 {order.map(i=>{
 const r=data.routes[i], active=r===route
 return <g key={r.id} strokeLinejoin="round" strokeLinecap="round" fill="none" style={{cursor:'pointer'}} onClick={()=>choose(r.id)}>
 <path d={geo.paths[i]} stroke="white" strokeWidth={active?9:6} vectorEffect="non-scaling-stroke"/>
 <path d={geo.paths[i]} stroke={active?'#2555da':'#697b98'} strokeWidth={active?5:3} vectorEffect="non-scaling-stroke"/>
 <path d={geo.paths[i]} stroke="transparent" strokeWidth="12" vectorEffect="non-scaling-stroke"/>
 </g>})}
 </g>
 {route.checkpoints.map((c,i)=>{
 const end=i===0||i===route.checkpoints.length-1
 const name=i===0?data.origin.name:data.destination.name
 return <g key={i} transform={position(c.coordinate)} tabIndex="0" role="button" aria-label={'Checkpoint '+i+', '+c.risk.level}
 onClick={()=>inspect(c)} onKeyDown={e=>{if(e.key==='Enter')inspect(c)}} style={{cursor:'pointer'}}>
 <title>{c.risk.level} · {time(c.eta)} UTC</title>
 <circle r={end?12:point===c?8:5} fill={colors[c.risk.score]} stroke="white" strokeWidth="2"/>
 <circle r="10" fill="transparent"/>
 {end&&<><text y="4" textAnchor="middle" fill="white" fontWeight="700">{i?'B':'A'}</text>
 <text y={geo.xy(c.coordinate)[1]<h/2?-19:27} textAnchor="middle" fontSize="14" stroke="white" strokeWidth="4" paintOrder="stroke" fill="#172943" fontWeight="700">{name.split(',')[0].slice(0,18)}</text></>}
 </g>})}
 {data.mode==='demo'&&w>540&&data.routes.map((r,i)=>{
 const c=r.checkpoints[Math.floor(r.checkpoints.length*(data.origin.name.startsWith('Chicago')?[.46,.34,.56][i]:[.54,.66,.44][i]))]
 return <g key={i} transform={position(c.coordinate)} onClick={()=>choose(r.id)} style={{cursor:'pointer'}}>
 <rect x={i?12:-106} y="-14" rx="7" width="94" height="28" stroke="#cfdae0" fill={r===route?'#2555da':'white'}/>
 <text x={i?59:-59} y="4" textAnchor="middle" fontWeight="700" fill={r===route?'white':'#263858'}>{i+1} · {duration(r.durationSeconds)}</text>
 </g>})}
 </svg>
 <button className="layer" aria-pressed={heat} onClick={()=>setHeat(!heat)}><Icon name="cloud"/>Heatmap {heat?'on':'off'}</button>
 <div className="zoom"><button aria-label="Zoom in" onClick={()=>adjust(Math.min(12,zoom*1.5))}>+</button><button aria-label="Zoom out" onClick={()=>adjust(Math.max(1,zoom/1.5))}>−</button><button aria-label="Fit routes" onClick={()=>adjust(1)}><Icon name="fit"/></button></div>
 <div className="mapSummary">
 <b>{route.name}</b> {route.id===data.recommendedId?' · Recommended':!route.summary.eligible?' · No Travel':''}
 <div>{duration(route.durationSeconds)} · {Math.round(route.summary.distanceMiles)} mi · ETA {time(route.arrival)} UTC</div>
 </div>
 <div className="credit">{data.mode==='demo'?'Illustrative map':<a href="https://www.openstreetmap.org/copyright">© OpenStreetMap contributors</a>}</div>
 {point&&<div className="popup"><button aria-label="Close checkpoint" onClick={()=>inspect(null)}>×</button>
 <b>Mile {Math.round(point.mile)} · {point.risk.level}</b><p>{time(point.eta)} UTC</p>
 Wind {point.weather.wind.toFixed(1)} mph<br/>Rain {point.weather.rain.toFixed(3)} in/hr<br/>Snow {point.weather.snow.toFixed(3)} in/hr
 <p>{point.risk.reasons.join(' ')}</p></div>}
 </div>
 <div className="legend">{levels.map((l,i)=><span key={l}><i style={{background:colors[i]}}/>{l}</span>)}</div>
 <div className="timeline"><div><b>Corridor forecast</b><strong>+{hour}h · {time(Date.parse(data.forecastBase)+hour*3600000)} UTC</strong></div>
 <input aria-label="Forecast hour" type="range" min="0" max="48" value={hour} onChange={e=>{setHeat(true);setHour(+e.target.value)}}/>
 <div>{[0,12,24,36,48].map(n=><button key={n} onClick={()=>{setHeat(true);setHour(n)}}>{n?'+'+n+'h':'Now'}</button>)}</div>
 </div></>
}
