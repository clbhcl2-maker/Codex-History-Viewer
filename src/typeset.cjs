'use strict';
const {mathjax}=require('../third_party/mathjax/js/mathjax.js');
const {TeX}=require('../third_party/mathjax/js/input/tex.js');
const {SVG}=require('../third_party/mathjax/js/output/svg.js');
const {liteAdaptor}=require('../third_party/mathjax/js/adaptors/liteAdaptor.js');
const {RegisterHTMLHandler}=require('../third_party/mathjax/js/handlers/html.js');
require('../third_party/mathjax/js/input/tex/ams/AmsConfiguration.js');
require('../third_party/mathjax/js/input/tex/boldsymbol/BoldsymbolConfiguration.js');
require('../third_party/mathjax/js/input/tex/mathtools/MathtoolsConfiguration.js');
require('../third_party/mathjax/js/input/tex/cases/CasesConfiguration.js');
require('../third_party/mathjax/js/input/tex/cancel/CancelConfiguration.js');
require('../third_party/mathjax/js/input/tex/braket/BraketConfiguration.js');
const adaptor=liteAdaptor();
RegisterHTMLHandler(adaptor);
const input=new TeX({packages:['base','ams','boldsymbol','mathtools','cases','cancel','braket'],maxBuffer:16384});
const doc=mathjax.document('',{InputJax:input,OutputJax:new SVG({fontCache:'none'})});
function render([src,display]){
  if(!src || src.length>8192) return null;
  try{
    input.reset();
    const root=doc.convert(src,{display,em:16,ex:8,containerWidth:760});
    const svg=adaptor.outerHTML(adaptor.firstChild(root));
    if(svg.length>1300000 || /merror|<image|href=|<foreignObject/i.test(svg)) return null;
    return svg.replace(/currentColor/g,'#233b50');
  } catch {return null;}
}
require('node:readline').createInterface({input:process.stdin}).on('line',line=>{
  try{process.stdout.write(JSON.stringify(JSON.parse(line).map(render))+'\n');}
  catch{process.stdout.write('[]\n');}
});

