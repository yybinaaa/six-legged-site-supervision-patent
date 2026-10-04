const fs=require('fs');
const path=require('path');
const sharp=require('C:/Users/16125/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/sharp');
(async()=>{
 for(const n of [1,4,5,6]){
  const stem=path.join(__dirname,`图${n}`);
  const data=await sharp(stem+'.svg',{density:144}).png().toBuffer();
  await sharp(data).trim({background:'white',threshold:4}).extend({top:24,bottom:24,left:24,right:24,background:'white'}).png().toFile(stem+'.png');
  const m=await sharp(stem+'.png').metadata();
  process.stdout.write(JSON.stringify({figure:n,width:m.width,height:m.height,path:stem+'.png'})+'\n');
 }
})().catch(e=>{process.stderr.write(String(e));process.exit(1)});
