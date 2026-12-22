const {test}=require('node:test');const assert=require('node:assert/strict');const {auditBundle}=require('./audit');const {validate}=require('./verify-evidence');
test('malformed JSON rejected',()=>assert.equal(auditBundle('{',validate).valid,false));
test('oversize rejected',()=>assert.match(auditBundle('x'.repeat(5000001),validate).errors[0],/5 MB/));
test('wrong schema rejected',()=>assert.equal(auditBundle('{}',validate).valid,false));
test('valid evidence accepted',()=>assert.equal(auditBundle(JSON.stringify({schema:'folio-evidence-v1',query:'q',mode:'lexical',created:'2026-12-11T00:00:00Z',sources:[{citation:1,title:'Sample',page:1,passage:1,excerpt:'Sample.',sourceText:'Sample.'}]}),validate).valid,true));
