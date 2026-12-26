// Synthetic event replay. All outputs remain in the test process.
const fs=require('fs'),vm=require('vm'),assert=require('assert')
const src=fs.readFileSync('visit.html','utf8'),body=src.split('<script>')[1].split('</script>')[0]
const input=JSON.parse(fs.readFileSync(0,'utf8'))
const elements={}
function el(){return {value:'',style:{},append(){},reset(){},replaceChildren(){},insertCell:el,insertRow:el}}
for(let m of src.matchAll(/\bid=(\w+)/g)){assert(!elements[m[1]],m[1]);elements[m[1]]=el()}
let now=1790000000000
let document={getElementById(id){assert(elements[id],id);return elements[id]},addEventListener(){},createElement:el}
async function test(){
 let ret=[]
 $('demo').onclick();now+=2000;$('answer').onsubmit({preventDefault(){}})
 assert(!state&&!practice)
 for(let raw of input){
  let n=raw.includes('P30')?30:6
  $('src').value=raw;$('baseline').value=methods[1];$('size').value=n
  $('permit').checked=false;await boot(false);assert($('err').textContent.length>0)
  $('permit').checked=true;await boot(false);assert(!$('err').textContent,$('err').textContent)
  for(let k=0;k<n*2;k++){
   let taskNow=task(items,k)
   $('go').onclick()
   if(!taskNow.auto)fill(taskNow.rows).forEach((v,i)=>$(keys[i]).value=v)
   now+=taskNow.auto?6600+k:13500+k
   $('answer').onsubmit({preventDefault(){}});assert(state.logs.length===k+1)
  }
  assert(!$('review').hidden)
  $('cost').value='20';$('quality').value=opinions[0];$('witness').checked=true;$('finish').onclick()
  assert(!$('result').hidden,$('rerr').textContent)
  function save(){let {brief}=summarize(items,state);ret.push(JSON.parse(JSON.stringify({n,state,brief})))}
  save()
  state.review.cost=900;save();state.review.cost=20
  let l=state.logs.find(r=>r.auto&&r.ans[5]==='隔离核查')
  l.ans[5]='常规复核';save();l.ans[5]='隔离核查'
  state.restores++;save()
  let bad=JSON.parse(JSON.stringify(state));bad.logs[0].end+=1000
  assert.throws(()=>validate(items,bad))
  await assert.rejects(()=>prepare(raw.replace('P01','P98'),n))
  await assert.rejects(()=>prepare(raw.replace('A01','<img>'),n))
 }
 return ret
}
vm.runInNewContext(body+'\n('+test.toString()+')()',{assert,document,window:{scrollTo(){}},performance:{now:()=>now},Date:{now:()=>now},crypto,TextEncoder,setInterval,clearInterval,input,get now(){return now},set now(v){now=v}})
 .then(out=>process.stdout.write(JSON.stringify(out))).catch(e=>{console.error(e);process.exit(1)})

