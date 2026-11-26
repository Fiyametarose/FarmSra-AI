/* A single searchable control; the hidden native select holds its submitted value. */
window.FarmSearchCombo = class {
  constructor(select, label, search) {
    this.select=select;this.search=search;this.items=[];this.active=-1;
    this.box=document.createElement('div');this.box.className='search-combo';
    this.input=document.createElement('input');this.input.type='text';this.input.autocomplete='off';this.input.id=select.id+'-combo';
    this.input.required=select.required;select.required=false;
    this.input.setAttribute('role','combobox');this.input.setAttribute('aria-autocomplete','list');this.input.setAttribute('aria-expanded','false');
    this.list=document.createElement('ul');this.list.id=select.id+'-options';this.list.setAttribute('role','listbox');this.list.hidden=true;
    this.input.setAttribute('aria-controls',this.list.id);label.htmlFor=this.input.id;
    select.hidden=true;select.after(this.box);this.box.append(this.input,this.list);
    this.input.addEventListener('focus',()=>{this.open();this.input.select();});
    this.input.addEventListener('click',()=>{if(this.list.hidden)this.open();});
    this.input.addEventListener('input',()=>{
      this.query=this.input.value;
      this.render(this.query);
      if(search)search(this.query);
    });
    this.input.addEventListener('keydown',event=>{
      if(['ArrowDown','ArrowUp'].includes(event.key)){
        event.preventDefault();if(this.list.hidden)this.open();
        this.active=this.active<0 ? (event.key==='ArrowDown'?0:this.items.length-1) : Math.max(0,Math.min(this.items.length-1,this.active+(event.key==='ArrowDown'?1:-1)));this.highlight();
      }else if(event.key==='Enter'&&!this.list.hidden){event.preventDefault();if(this.items[this.active])this.choose(this.items[this.active]);}
      else if(event.key==='Escape'||event.key==='Tab'){this.close();this.sync();}
    });
    this.input.addEventListener('blur',()=>{this.close();this.sync();});
    // Keep focus on the input until an option click/tap commits its value.
    this.list.addEventListener('pointerdown',event=>event.preventDefault());
    this.list.addEventListener('mousedown',event=>event.preventDefault());
    select.addEventListener('change',()=>{this.sync();this.close();});this.sync();
  }
  sync(){
    this.input.disabled=this.select.disabled;
    const selected=this.select.selectedOptions[0];
    this.input.value=selected?.value ? selected.text : '';
    this.input.placeholder=selected?.value ? '' : ([...this.select.options].find(o=>!o.value)?.text||'');
    this.query=null;
    if(this.select.disabled)this.close();
  }
  close(){this.list.hidden=true;this.input.setAttribute('aria-expanded','false');this.input.removeAttribute('aria-activedescendant');}
  open(){this.query='';this.render('');if(this.search)this.search('');}
  render(query=''){
    const activeValue=this.items[this.active]?.value;
    this.list.replaceChildren();this.active=-1;
    this.items=[...this.select.options].filter(o=>o.value&&(o.text.toLocaleLowerCase().includes(query.toLocaleLowerCase())||(this.search&&query&&o.dataset.searchQuery===query)));
    this.items.forEach((option,index)=>{const li=document.createElement('li');li.id=this.list.id+'-'+index;li.setAttribute('role','option');li.textContent=option.text;li.setAttribute('aria-selected',String(option.selected));li.addEventListener('click',()=>this.choose(option));this.list.append(li);});
    this.list.hidden=!this.items.length;this.input.setAttribute('aria-expanded',String(!this.list.hidden));
    this.active=this.items.findIndex(option=>option.value===activeValue);
    if(this.active>=0)this.highlight();else this.input.removeAttribute('aria-activedescendant');
  }
  highlight(){[...this.list.children].forEach((li,i)=>{li.classList.toggle('is-active',i===this.active);if(i===this.active){this.input.setAttribute('aria-activedescendant',li.id);li.scrollIntoView({block:'nearest'});}});}
  choose(option){
    const previous=this.select.value;this.select.value=option.value;this.sync();this.close();
    if(previous!==this.select.value)this.select.dispatchEvent(new Event('change',{bubbles:true}));
  }
};
