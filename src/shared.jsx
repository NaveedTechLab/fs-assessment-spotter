import React from 'react'
export const levels=['Low','Moderate','High','Severe','No Travel']
export const colors=['#0aa580','#e7b423','#ef782f','#df4056','#742050']
export function duration(seconds){
 const minutes=Math.round(seconds/60)
 return Math.floor(minutes/60)+'h '+minutes%60+'m'
}
const clock=new Intl.DateTimeFormat('en-US',{month:'short',day:'numeric',hour:'2-digit',minute:'2-digit',timeZone:'UTC'})
export const time=value=>clock.format(new Date(value))
export const initial={origin:'Chicago, IL',destination:'Nashville, TN',load:'28000',interval:25,mode:'demo',departure:new Date(Date.now()+3600000).toISOString().slice(0,16)}
const icons={
 logo:'M2 19 11 3h6L8 19zm10 0 6-11 4 11z',
 swap:'M7 20V4L3 8m14-4v16l4-4',
 route:'M6 9a3 3 0 1 1 0-6 3 3 0 1 1 0 6zm12 12a3 3 0 1 1 0-6 3 3 0 1 1 0 6zM9 6h8a3 3 0 0 1 0 6H7a3 3 0 0 0 0 6h8',
 arrow:'M3 12h17m-6-6 6 6-6 6',
 info:'M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20zm0-6v-5m0-4v.2',
 download:'M12 2v13m-5-5 5 5 5-5M4 15v5h16v-5',
 cloud:'M6 19a5 5 0 0 1 0-10 7 7 0 0 1 13 2 4 4 0 0 1 0 8z',
 fit:'M3 9V3h6m6 0h6v6m0 6v6h-6m-6 0H3v-6'
}
export function Icon({name}){
 return <svg width="19" height="19" viewBox="0 0 24 24" aria-hidden="true"><path d={icons[name]} fill={name==='logo'?'currentColor':'none'} stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"/></svg>
}

