const auditFile=document.querySelector('#auditFile');
const auditResult=document.querySelector('#auditResult');
auditFile.addEventListener('change',async()=>{
 const file=auditFile.files[0]; if(!file)return;
 auditResult.textContent='Checking bundle…';
 try {
  const result=file.size>5000000?{valid:false,errors:['Bundle exceeds 5 MB']}:auditBundle(await file.text(),validate);
  auditResult.textContent=result.valid?'Passed: internal evidence consistency only.':result.errors.join('\n');
 } catch {auditResult.textContent='Could not read file.';}
 finally {auditFile.value='';}
});
