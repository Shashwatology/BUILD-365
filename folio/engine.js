/* Local, deterministic retrieval engine. No network or model calls. */
const Engine = (() => {
  const stop = new Set('a an the is are was were be been being to of in on at by for and or as it its this that these those with from what which how why when where who can could would should do does did have has had about tell me please explain'.split(' '));
  const tokens = s => (s.toLowerCase().match(/[\p{L}\p{N}]+/gu)||[]).filter(x=>!stop.has(x));
  function chunk(doc, max=850) {
    if(Array.isArray(doc.pages)) return doc.pages.flatMap(p=>chunk({...doc,pages:undefined,text:p.text},max).map(c=>({...c,page:p.page,id:`${doc.id}:p${p.page}:${c.part}`})));
    const paragraphs=doc.text.replace(/\r/g,'').split(/\n\s*\n/).filter(p=>p.trim());
    const out=[]; let current='';
    const add=()=>{if(current.trim())out.push({docId:doc.id,title:doc.title,text:current.trim(),id:`${doc.id}:${out.length+1}`,part:out.length+1});current='';};
    for(const p of paragraphs){const words=p.trim().split(/\s+/);for(const w of words){if(current.length+w.length+1>max&&current)add();current+=(current?' ':'')+w;}if(current.length>max*.7)add();}add();return out;
  }
  function search(docs,query,limit=4){
    const q=[...new Set(tokens(query))]; if(!q.length)return [];
    const chunks=docs.flatMap(d=>chunk(d)); if(!chunks.length)return [];
    const words=chunks.map(c=>tokens(c.text+' '+c.title)); const avg=words.reduce((s,a)=>s+a.length,0)/words.length||1;
    const idf=new Map(q.map(t=>[t,Math.log(1+(words.length-words.filter(a=>a.includes(t)).length+.5)/(words.filter(a=>a.includes(t)).length+.5))]));
    return chunks.map((c,i)=>{const a=words[i];let score=0;let matched=0;for(const t of q){const tf=a.filter(w=>w===t).length;if(tf){matched++;score+=idf.get(t)*tf*2.2/(tf+1.2*(.25+.75*a.length/avg));}}return {...c,score,coverage:matched/q.length};}).filter(c=>c.score>0).sort((a,b)=>b.score-a.score).slice(0,limit);
  }
  // Small, transparent domain vocabulary; not a learned embedding model.
  const concepts = [ ['car','automobile','vehicle'], ['cost','expense','price'], ['search','retrieval','retrieve'], ['synonym','synonyms','paraphrase','paraphrasing'], ['error','errors','failure','failures'], ['doctor','physician'], ['energy','power'], ['evaluation','evaluate','assessment'], ['database','databases','datastore'] ];
  const conceptMap=new Map(concepts.flatMap((g,i)=>g.map(t=>[t,i])));
  const expand=t=>conceptMap.has(t)?concepts[conceptMap.get(t)]:[t];
  function hybrid(docs,query,limit=4){
    const q=[...new Set(tokens(query))]; if(!q.length)return [];
    const lexical=search(docs,query,Number.MAX_SAFE_INTEGER);
    const expanded=search(docs,[...new Set(q.flatMap(expand))].join(' '),Number.MAX_SAFE_INTEGER);
    const fused=new Map();
    for(const [list,weight] of [[lexical,1],[expanded,.7]])list.forEach((h,i)=>{const prev=fused.get(h.id)||{...h,score:0};prev.score+=weight/(60+i+1);fused.set(h.id,prev);});
    return [...fused.values()].map(h=>{const words=new Set(tokens(h.text+' '+h.title));return {...h,coverage:q.filter(t=>expand(t).some(v=>words.has(v))).length/q.length};}).sort((a,b)=>b.score-a.score).slice(0,limit);
  }
  function answer(docs,query,mode="lexical",threshold=.3){const hits=(mode==="hybrid"?hybrid:search)(docs,query);if(!hits.length||hits[0].coverage<threshold)return {status:'no-evidence',text:'No sufficiently relevant passage was found in your library. Try more specific keywords or add a relevant source.',sources:[]};
    const snippets=hits.filter(h=>h.coverage>=threshold).slice(0,3).map((h,i)=>{const q=new Set(tokens(query).flatMap(t=>mode==="hybrid"?expand(t):[t]));const sentences=h.text.match(/[^.!?]+[.!?]?/g)||[h.text];const ranked=sentences.map((s,j)=>({s:s.trim(),j,n:tokens(s).filter(t=>q.has(t)).length})).filter(s=>s.n>0).sort((a,b)=>b.n-a.n||a.j-b.j).slice(0,2).sort((a,b)=>a.j-b.j);return {citation:i+1,text:ranked.map(s=>s.s).join(' ')||h.text,source:h};});
    return {status:'evidence',text:'Relevant passages from your library (extractive, not generated).',snippets,sources:snippets.map(s=>s.source)};
  }
  return {tokens,chunk,search,hybrid,answer};
})();
if(typeof module!=='undefined')module.exports=Engine;
