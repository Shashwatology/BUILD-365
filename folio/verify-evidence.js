/* Validate portable evidence before downstream use; no factual verification. */
function matchesExcerpt(source,excerpt) {
 if(source.includes(excerpt)) return true;
 const sentences=t=>(t.match(/[^.!?]+[.!?]?/g)||[]).map(x=>x.trim()).filter(Boolean);
 const original=sentences(source);let pos=0;
 return sentences(excerpt).every(s=>{const i=original.indexOf(s,pos);if(i<0)return false;pos=i+1;return true;});
}
function validate(b) {
 const errors=[];
 if (!b || typeof b !== 'object' || Array.isArray(b)) return ['Expected an object'];
 if (b.schema !== 'folio-evidence-v1') errors.push('Unsupported schema');
 for(const k of ['query','mode','created']) if(typeof b[k]!=='string'||!b[k].trim()) errors.push('Invalid '+k);
 if(typeof b.created==='string' && !Number.isFinite(Date.parse(b.created))) errors.push('Invalid timestamp');
 if(!Array.isArray(b.sources)||!b.sources.length) return [...errors,'Missing sources'];
 const seen=new Set();
 for(const [i,s] of b.sources.entries()) {
  const p=`Source ${i+1}: `;
  if(!s||typeof s!=='object'){errors.push(p+'invalid object');continue;}
  if(!Number.isInteger(s.citation)||s.citation<1||seen.has(s.citation)) errors.push(p+'invalid or duplicate citation');
  seen.add(s.citation);
  if(s.page!==null&&(!Number.isInteger(s.page)||s.page<1)) errors.push(p+'invalid page');
  if(!Number.isInteger(s.passage)||s.passage<1) errors.push(p+'invalid passage');
  for(const k of ['title','excerpt','sourceText']) if(typeof s[k]!=='string'||!s[k].trim()) errors.push(p+'invalid '+k);
  if(typeof s.excerpt==='string'&&typeof s.sourceText==='string'&&!matchesExcerpt(s.sourceText,s.excerpt)) errors.push(p+'excerpt not found verbatim in passage');
 }
 return errors;
}
if(typeof module!=='undefined') module.exports={validate};
if(typeof require!=='undefined'&&require.main===module){try{const fs=require('node:fs');const path=process.argv[2];if(!path)throw Error('Usage: node verify-evidence.js bundle.json');if(fs.statSync(path).size>5_000_000)throw Error('Bundle exceeds 5 MB');const errors=validate(JSON.parse(fs.readFileSync(path,'utf8')));console.log(JSON.stringify({valid:!errors.length,errors},null,2));process.exitCode=errors.length?1:0;}catch(e){console.error(e.message);process.exitCode=1;}}
