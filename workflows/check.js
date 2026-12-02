const fs = require('fs')
const f = process.argv[2]
let s = fs.readFileSync(f, 'utf8').replace('export const meta', 'const meta')
const pre = '(async()=>{const args=undefined;const agent=async(p)=>{console.log("  prompt chars", p.length);return {}};const parallel=async a=>Promise.all(a.map(f=>f()));const pipeline=async()=>[];const log=()=>{};const phase=()=>{};'
eval(pre + s + '})().then(r=>console.log("OK", process.argv[2], Object.keys(r||{})), e=>console.log("ERR", e.message))')
