// Exercise the actual cascading loader without network, browser or database writes.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
class Element {
  constructor(tag='div') {this.tag=tag;this.children=[];this.dataset={};this.listeners={};this.value='';this.disabled=false;}
  append(...items) {this.children.push(...items);}
  replaceChildren(...items) {this.children=items;if(this.tag==='select')this.value=items[0]?.value||'';}
  add(option) {this.children.push(option);}
  get options() {return this.children;}
  get selectedOptions() {return this.children.filter(o=>o.value===this.value);}
  addEventListener(name,handler) {(this.listeners[name]??=[]).push(handler);}
  dispatchEvent(event) {(this.listeners[event.type]||[]).forEach(handler=>handler(event));}
  setAttribute() {}
  removeAttribute() {}
  querySelector() {return new Element('label');}
}
class Option {
  constructor(text,value) {this.text=text;this.value=value;this.dataset={};}
  cloneNode() {const result=new Option(this.text,this.value);result.dataset={...this.dataset};return result;}
}
class Combo {
  constructor(select,label,search) {this.select=select;this.search=search;this.input=new Element('input');select.combo=this;}
  sync() {this.input.value=this.select.selectedOptions[0]?.text||'';}
  close() {}
  render() {}
}
async function main() {
  const root=new Element();root.dataset={mode:'administrative',areasUrl:'/areas',region:'Region',zone:'Zone',woreda:'Woreda',locality:'Kebele',county:'County',subcounty:'Subcounty',ward:'Ward',village:'Locality',area:'Area',choose:'Select an area',chooseRegion:'Select a region',chooseZone:'Select a zone',chooseWoreda:'Select a woreda',chooseKebele:'Select a kebele'};
  const holder=new Element();const country=new Element('select');country.value='ET';
  const chosen=new Element('input');const status=new Element();const calls=[];let delayed;
  const ids={'location-selector':root,'location-selector-config':{textContent:JSON.stringify({chain:[]})},id_country:country,id_area_id:chosen,'geography-status':status,'administrative-selectors':holder,'geography-provenance':new Element()};
  const doc={getElementById:id=>ids[id]||null,createElement:tag=>new Element(tag),activeElement:null,dispatchEvent(){}};
  const option=(id,name,division='Region')=>({id,name,division,division_label:division,year:'2025'});
  const fetch=async url=>{
    const query=new URL(url,'https://fixture.invalid').searchParams;const parent=query.get('parent');const page=Number(query.get('page'));calls.push({parent,page,query:query.get('q')});
    let payload;
    if(parent==='iso3166:ET')payload={options:Array.from({length:page===1?100:5},(_,i)=>option('r'+((page-1)*100+i),'Region '+((page-1)*100+i))),has_more:page===1,next_page:page===1?2:null};
    else if(parent==='r0')return new Promise(resolve=>{delayed=()=>resolve({ok:true,json:async()=>({options:[option('stale','Stale child')],has_more:false})});});
    else if(parent==='r1')payload={options:[option('subcity','Yeka','Subcity')],has_more:false};
    else if(parent==='subcity')payload={options:[option('woreda','Woreda 1','Woreda')],has_more:false};
    else payload={options:[],has_more:false};
    return {ok:true,json:async()=>payload};
  };
  vm.runInNewContext(fs.readFileSync(path.join(__dirname,'../../static/js/location-selectors.js'),'utf8'),{document:doc,Option,FarmSearchCombo:Combo,fetch,URLSearchParams,Map,Set,JSON,Array,CustomEvent:class{},setTimeout,clearTimeout});
  const drain=()=>new Promise(resolve=>setImmediate(resolve));await drain();await drain();
  const select=index=>holder.children[index].children[1];
  assert.equal(holder.children.length,6,'variable-depth branches have enough controls');
  assert.equal(select(0).options.length,106,'all pages, plus one empty placeholder, are loaded');
  assert.deepEqual(calls.slice(0,2).map(c=>c.page),[1,2]);
  select(0).value='r0';select(0).dispatchEvent({type:'change'});await drain();
  select(0).value='r1';select(0).dispatchEvent({type:'change'});await drain();
  assert.equal(chosen.value,'r1');assert.equal(holder.children[1].children[0].textContent,'Subcity');
  delayed();await drain();assert.equal(select(1).options[1].value,'subcity','stale parent response is discarded');
  select(1).value='subcity';select(1).dispatchEvent({type:'change'});await drain();
  assert.equal(chosen.value,'subcity');assert.equal(select(0).value,'r1','parent stays selected');
  select(2).value='woreda';select(2).dispatchEvent({type:'change'});await drain();assert.equal(chosen.value,'woreda');
  select(1).value='';select(1).dispatchEvent({type:'change'});await drain();
  assert.equal(chosen.value,'r1','clearing a child retains its most specific valid ancestor');
  assert.equal(select(2).value,'');assert.equal(select(0).value,'r1');
  const comboContext={window:{},document:doc};
  vm.runInNewContext(fs.readFileSync(path.join(__dirname,'../../static/js/search-combobox.js'),'utf8'),comboContext);
  const remoteCombo=Object.create(comboContext.window.FarmSearchCombo.prototype);
  const remoteOption=new Option('South West fixture','verified');remoteOption.dataset.searchQuery='Southwest';
  Object.assign(remoteCombo,{select:{options:[remoteOption]},list:new Element('ul'),input:new Element('input'),items:[],active:-1,search(){}});
  remoteCombo.render('Southwest');assert.equal(remoteCombo.items.length,1,'server-verified alias/spacing matches remain visible');
  console.log('Location selectors: all pages, six levels, source labels, parent preservation, child reset and stale responses passed.');
}
main().catch(error=>{console.error(error);process.exitCode=1;});
