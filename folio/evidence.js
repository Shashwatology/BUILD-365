/* Portable evidence bundles: exact source snapshots, no generated claims. */
const Evidence = (() => {
 function bundle(query, mode, result, now = new Date().toISOString()) {
  if (result.status !== 'evidence' || !result.snippets?.length) throw Error('No evidence to export');
  return {schema:'folio-evidence-v1',created:now,query,mode,notice:'Candidate evidence, not verified factual conclusions.',sources:result.snippets.map(s=>({citation:s.citation,title:s.source.title,page:s.source.page??null,passage:s.source.part,excerpt:s.text,sourceText:s.source.text}))};
 }
 function markdown(b) {
  // Indent untrusted text as code blocks to prevent active Markdown links/HTML.
  const literal=s=>String(s).split(/\r?\n/).map(l=>'    '+l).join('\n');
  return ['# Folio evidence bundle',b.notice,'Created: '+b.created,'## Question',literal(b.query),...b.sources.map(s=>`## Source ${s.citation}\n${literal(s.title)}\n\nPage: ${s.page??'not available'} · Passage: ${s.passage}\n\nExcerpt:\n\n${literal(s.excerpt)}\n\nFull passage:\n\n${literal(s.sourceText)}`)].join('\n\n')+'\n';
 }
 return {bundle,markdown};
})();
if(typeof module!=='undefined')module.exports=Evidence;
