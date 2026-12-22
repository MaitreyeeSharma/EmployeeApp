function check(ok,message='Check the field names, types and values against the example.'){
 if(!ok)throw new Error(message)
}
const valid=(...values)=>values.every(v=>typeof v==='string'&&v.trim())
const num=Number.isFinite
const key=s=>s.trim().toLowerCase()
const pct=(a,b)=>b?(100*a/b).toFixed(1)+'%':'—'

function analyze(rows){
 check(Array.isArray(rows)&&rows.length>0&&rows.length<=500&&rows.every(r=>r&&typeof r==='object'&&!Array.isArray(r)),'Supply 1–500 JSON records.')
 return rows.map(({team,applied,interviewed,offers,hires})=>{
 const stages=[applied,interviewed,offers,hires]
 check(valid(team)&&stages.every((n,i)=>Number.isSafeInteger(n)&&n>=0&&(!i||n<=stages[i-1])),'Use non-increasing whole counts starting at applications.')
 return [team,pct(interviewed,applied),pct(offers,interviewed),pct(hires,offers),pct(hires,applied)]
})
}
if(typeof module!=='undefined')module.exports=analyze
