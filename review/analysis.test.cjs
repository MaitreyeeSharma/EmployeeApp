const assert=require('node:assert/strict')
const analyze=require('./analysis.js')
const sample=[
  {
    "team": "Engineering",
    "applied": 160,
    "interviewed": 48,
    "offers": 12,
    "hires": 9
  },
  {
    "team": "Finance",
    "applied": 80,
    "interviewed": 20,
    "offers": 8,
    "hires": 4
  }
]
assert.ok(analyze(sample).flat().includes('75.0%'))
assert.throws(()=>analyze([]))
assert.throws(()=>analyze([{}]))
assert.throws(()=>analyze(Array(501).fill(sample[0])))
assert.throws(()=>analyze([{...sample[0],hires:99}]))
