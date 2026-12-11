import React, {useState, useEffect, useRef} from 'react'
import {createRoot} from 'react-dom/client'
import MapView from './MapView'
import './style.css'

import {initial,levels,colors,Icon,time,duration} from './shared'

function App(){
 const [form,setForm]=useState(initial), [data,setData]=useState(null)
 const [busy,setBusy]=useState(false), [error,setError]=useState('')
 const [selected,select]=useState(''), [point,inspect]=useState(null)
 const [submitted,setSubmitted]=useState(''), dialog=useRef()
 const route=data?.routes.find(r=>r.id===selected)
 const dirty=data && submitted!==JSON.stringify(form)
 function field(name){
  return {name,value:form[name],required:true,onChange:e=>setForm({...form,[name]:e.target.value})}
 }
 async function plan(e){
  e?.preventDefault()
  setBusy(true)
  setError('')
  inspect(null)
  try{
   const response=await fetch('/api/plan',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({...form,load:Number(form.load),departure:form.departure+'Z'})})
   if(!response.headers.get('content-type')?.includes('application/json')) throw Error('Planning service unavailable. Check the Django server and retry.')
   const result=await response.json()
   if(!response.ok) throw Error(result.error)
   setData(result)
   select(result.recommendedId||result.routes[0].id)
   setSubmitted(JSON.stringify(form))
  }catch(err){setError(err.message)}
  finally{setBusy(false)}
 }
 useEffect(()=>{plan()},[])
 function choose(id){select(id);inspect(null)}
 function download(){
  const a=document.createElement('a')
  a.href=URL.createObjectURL(new Blob([JSON.stringify({...data,selectedId:selected},null,2)],{type:'application/json'}))
  a.download='spotter-trip.json'
  a.click()
  setTimeout(()=>URL.revokeObjectURL(a.href),1000)
 }
 return <>
 <header><nav><strong><Icon name="logo"/>spotter</strong><span>Route planner</span>
 <button onClick={()=>dialog.current.showModal()}><Icon name="info"/>Risk guide</button></nav></header>
 <main>
 <div className="heading"><div><h1>Trip planner</h1><p>Compare truck routes by weather risk and drive time.</p></div>
 <button className="outline" disabled={!data||busy} onClick={download}><Icon name="download"/>Export trip</button></div>
 <div className="workspace">
 <form onSubmit={plan}><h2><Icon name="route"/>Trip details</h2>
 <fieldset disabled={busy}>
 <div className="segments">{['demo','live'].map(mode=><button key={mode} type="button" aria-pressed={form.mode===mode}
 onClick={()=>setForm({...form,mode,...(mode==='demo'?{origin:initial.origin,destination:initial.destination}:{})})}>{mode==='demo'?'Sample trip':'Live routing'}</button>)}</div>
 <div className="locations">{['origin','destination'].map((name,i)=><label key={name}>{i?'Destination':'Origin'}
 <input {...field(name)} readOnly={form.mode==='demo'} placeholder="City, state or lat, lon"/></label>)}
 <button className="swap" type="button" aria-label="Swap locations" onClick={()=>setForm({...form,origin:form.destination,destination:form.origin})}><Icon name="swap"/></button></div>
 <label>Departure (UTC)<input type="datetime-local" {...field('departure')}/></label>
 <label>Load weight (lb)<input type="number" min="0" max="100000" {...field('load')}/></label>
 <div>Checkpoint spacing<div className="segments">{[10,25,50].map(interval=><button key={interval} type="button" aria-pressed={form.interval===interval} onClick={()=>setForm({...form,interval})}>{interval} mi</button>)}</div></div>
 <button className="primary">{busy?'Checking routes…':'Compare routes'}<Icon name="arrow"/></button>
 </fieldset>
 {error&&<p role="alert">{error}</p>}
 </form>
 <section className="mapPanel">
 {data?<><div className="mapTitle"><h2>{data.origin.name.split(',')[0]} → {data.destination.name.split(',')[0]}</h2>
 <small>{data.mode==='demo'?'Simulated':'Live forecast'}</small></div>
 {(dirty||error||busy)&&<div className="warning">{busy?'Updating routes…':'Showing previous results. Compare again to update.'}</div>}
 {!data.recommendedId&&<div role="alert">{data.recommendationReason}</div>}
 <MapView key={data.generatedAt} {...{data,route,choose,point,inspect}}/></>:<p>{busy?'Loading routes…':'Enter trip details to compare routes.'}</p>}
 </section></div>
 {route&&<>
 <h2 className="options">Route options <small>{data.routes.length}</small></h2>
 <p className="reason">{data.recommendationReason}</p>
 <div className="cards">{data.routes.map((r,i)=>{
 const s=r.summary
 return <button key={r.id} aria-pressed={selected===r.id} onClick={()=>choose(r.id)}>
 <div><b>{i+1}. {r.name}</b>{r.id===data.recommendedId&&<small>✓ Recommended</small>}</div>
 <p>{r.via}</p><div><strong>{duration(r.durationSeconds)}</strong>{Math.round(s.distanceMiles)} mi <span><i style={{background:colors[s.maxRisk]}}/>{levels[s.maxRisk]}</span></div>
 <div className="strip">{levels.map((l,j)=><span key={l} title={l+' '+s.riskMiles[l].toFixed(1)+' mi'} style={{background:colors[j],width:s.riskMiles[l]/s.distanceMiles*100+'%'}}/>)}</div>
 <p>{s.riskMiles.Severe.toFixed(1)} mi severe · {s.riskMiles.High.toFixed(1)} mi high · Avg {s.averageRisk.toFixed(2)}/4</p>
 <p>Arrival {time(r.arrival)} UTC</p></button>})}</div>
 <p>{data.warnings.join(' ')}</p>
 <section className="details"><h2>{route.name} · {route.checkpoints.length} checkpoints</h2>
 <p>{Number(data.load).toLocaleString()} lb · {data.interval} mi spacing · All times UTC</p>
 <div className="scroll"><table><thead><tr>{['Checkpoint','Distance','Arrival','Wind','Rain','Snow','Risk'].map(x=><th key={x}>{x}</th>)}</tr></thead>
 <tbody>{route.checkpoints.map((c,i)=><tr key={i} onClick={()=>{inspect(c);document.querySelector('.mapPanel').scrollIntoView({block:'center'})}}>
 <td><button>{i===0?'Departure':i===route.checkpoints.length-1?'Destination':'Checkpoint '+i}</button></td>
 <td>{Math.round(c.mile)} mi</td><td>{time(c.eta)}</td><td>{c.weather.wind.toFixed(1)} mph</td>
 <td>{c.weather.rain.toFixed(3)} in/hr</td><td>{c.weather.snow.toFixed(3)} in/hr</td><td><i style={{background:colors[c.risk.score]}}/>{c.risk.level}</td>
 </tr>)}</tbody></table></div></section></>}
 </main>
 <dialog ref={dialog}><h2>Risk guide</h2>
 <p>Each segment takes the higher risk of its two endpoints. Any No Travel reading excludes the route. We compare severe miles, high miles, distance-weighted average score (0–4), then travel time.</p>
 <table><thead><tr><th>Risk</th><th>Wind mph</th><th>Rain in/hr</th><th>Snow in/hr</th></tr></thead>
 <tbody>{[['<25','<0.10','<0.5'],['≥25','≥0.10','≥0.5'],['≥35','≥0.25','≥1'],['≥45','≥0.50','≥2'],['≥55','>1','>3']].map((row,i)=><tr key={i}><td>{levels[i]}</td>{row.map((v,j)=><td key={j}>{v}</td>)}</tr>)}</tbody></table>
 <p>The highest matching level applies. Above 30,000 lb, wind ≥45 mph blocks travel. Above 40,000 lb, wind ≥35 mph is at least severe.</p>
 <p>Moving the heatmap slider changes corridor weather only. Checkpoints use the truck’s estimated arrival time.</p>
 <button className="primary" onClick={()=>dialog.current.close()}>Close</button></dialog>
 </>
}
createRoot(document.getElementById('root')).render(<App/>)
