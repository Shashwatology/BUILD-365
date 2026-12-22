const {test}=require('node:test');const assert=require('node:assert/strict');const E=require('./evidence');const Engine=require('./engine');
const result=Engine.answer([{id:'x',title:'Example',pages:[{page:7,text:'Solar panels generate electricity.'}]}],'solar panels');
test('preserves page and original passage',()=>{const b=E.bundle('solar panels','lexical',result,'2026-12-09');assert.equal(b.sources[0].page,7);assert.equal(b.sources[0].sourceText,'Solar panels generate electricity.');});
test('refuses export without evidence',()=>assert.throws(()=>E.bundle('x','lexical',{status:'no-evidence'})));
test('JSON round trip',()=>{const b=E.bundle('solar panels','lexical',result);assert.deepEqual(JSON.parse(JSON.stringify(b)),b)});
test('Markdown treats source text as literal',()=>{const b=E.bundle('<script>\n# heading','lexical',result);assert.match(E.markdown(b),/    <script>\n    # heading/)});
