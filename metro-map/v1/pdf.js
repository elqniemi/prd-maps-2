const {chromium}=require('playwright');(async()=>{const D=process.argv[2];const b=await chromium.launch();const p=await b.newPage();await p.goto('file://'+D+'/map.html');await p.evaluate(()=>document.fonts.ready);
await p.pdf({path:D+'/map.pdf',width:'1189mm',height:'841mm',printBackground:true,preferCSSPageSize:true,tagged:false});await b.close()})()
