/* Browser and Node compatible evidence audit. */
function auditBundle(raw, validate) {
  if (typeof raw !== 'string' || new TextEncoder().encode(raw).length > 5000000) return {valid:false,errors:['Bundle exceeds 5 MB or is not text']};
  try { const errors=validate(JSON.parse(raw)); return {valid:errors.length===0,errors}; }
  catch { return {valid:false,errors:['Invalid JSON']}; }
}
if(typeof module!=='undefined')module.exports={auditBundle};
