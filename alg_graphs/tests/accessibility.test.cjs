const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source = fs.readFileSync(require('node:path').join(__dirname, '../alg_graphs/accessibility.js'), 'utf8');

function element() {
  return {attrs: {}, dataset: {}, id: '', removed: false,
    get tabIndex() {const value=this.getAttribute('tabindex');return value===null?0:Number(value);},
    set tabIndex(value) {this.setAttribute('tabindex',value);},
    setAttribute(k,v) {this.attrs[k]=String(v);}, getAttribute(k) {return this.attrs[k] ?? null;},
    removeAttribute(k) {delete this.attrs[k];}, focus() {this.focused=true;},
    remove() {this.removed=true;}};
}
function root() {
  return {...element(), listeners: {}, sheets: [], inputs: [], up: [], down: [], plots: [],
    querySelector(selector) {
      if (selector === '[data-gv-error]') return this.error ?? null;
      if (selector === 'label') return this.label ?? null;
      if (selector.includes('.bk-headers')) return this.headers ?? null;
      return null;
    },
    querySelectorAll(selector) {
      if (selector === '.bk-spin-btn-up') return this.up;
      if (selector === '.bk-spin-btn-down') return this.down;
      if (selector === '.js-plotly-plot') return this.plots;
      return this.inputs;
    },
    appendChild(sheet) {sheet.parentNode=this;this.sheets.push(sheet);},
    addEventListener(k,fn) {this.listeners[k]=fn;},
    removeEventListener(k,fn) {if(this.listeners[k]===fn) delete this.listeners[k];}};
}
function setup() {
  const outer=root(), field=root(), tabsRoot=root();
  const input=element(), up=element(), down=element();
  field.inputs=[input];field.up=[up];field.down=[down];field.label={};
  const tabs=Array.from({length:3},element);
  tabsRoot.headers={...element(),querySelectorAll:()=>tabs};
  const panels=Array.from({length:3},()=>({el:root(),model:{}}));
  const activeSignal={listeners:new Set(),connect(fn){this.listeners.add(fn);},
    disconnect(fn){this.listeners.delete(fn);},emit(){for(const fn of this.listeners)fn();}};
  const tabsModel={id:'tabs',active:0,tabs:panels.map(v=>({child:v.model})),
    properties:{active:{change:activeSignal}}};
  const tabsView={el:{shadowRoot:tabsRoot}, model:tabsModel, children:()=>panels};
  const owner={el:outer, model:{id:'outer'}, children:()=>[
    {el:{shadowRoot:field},model:{id:'size'}},tabsView]};
  const frames=new Map();let sequence=0;
  const observers=[];
  const state={};
  const context={state,view:{parent:owner},data:{labels:{size:'Node size'},fields:{node_size:['size']},disposed:false},
    document:{createElement:()=>element()},
    MutationObserver:class {
      constructor(fn) {this.fn=fn;this.observed=[];observers.push(this);}
      observe(node) {this.disconnected=false;this.observed.push(node);}
      disconnect() {this.disconnected=true;this.observed=[];}
    },
    requestAnimationFrame:fn=>{frames.set(++sequence,fn);return sequence;},
    cancelAnimationFrame:id=>frames.delete(id)};
  vm.runInNewContext(`(function(){${source}\n})()`,context);
  return {outer,field,input,up,down,tabs,tabsRoot,tabsModel,tabsView,owner,panels,frames,observers,state,context};
}

test('labels associate controls and name spinner actions with visible focus styles',()=>{
  const f=setup();
  assert.equal(f.input.attrs['aria-label'],'Node size');
  assert.equal(f.field.label.htmlFor, f.input.id);
  assert.equal(f.up.attrs['aria-label'],'Increase Node size');
  assert.equal(f.down.attrs['aria-label'],'Decrease Node size');
  assert.match(f.field.sheets[0].textContent,/focus-visible/);
  assert.match(f.field.sheets[0].textContent,/3px solid/);
  f.state.dispose();
});

test('tabs have names, relationships and automatic arrow/Home/End activation',()=>{
  const f=setup();
  assert.equal(f.tabsRoot.headers.attrs.role,'tablist');
  assert.deepEqual(f.tabs.map(t=>t.tabIndex),[0,-1,-1]);
  const key=key=>f.tabsRoot.listeners.keydown({key,target:{closest:s=>s==='[role="tab"]'?f.tabs[f.tabsModel.active]:null},preventDefault(){}});
  key('ArrowRight');assert.equal(f.tabsModel.active,1);assert.equal(f.tabs[1].focused,true);
  key('End');assert.equal(f.tabsModel.active,2);
  key('Home');assert.equal(f.tabsModel.active,0);
  key('ArrowLeft');assert.equal(f.tabsModel.active,2);
  assert.equal(f.panels[0].el.attrs['aria-labelledby'],f.tabs[0].id);
  f.state.dispose();
});

test('one observer stays scoped to owned roots and coalesces mutations',()=>{
  const f=setup();
  assert.equal(f.observers.length,1);
  assert.ok(f.observers[0].observed.includes(f.outer));
  assert.ok(f.observers[0].observed.includes(f.field));
  f.observers[0].fn();f.observers[0].fn();
  assert.equal(f.frames.size,1);
  f.state.dispose();assert.equal(f.frames.size,0);
  assert.equal(f.observers[0].disconnected,true);
  assert.deepEqual(Object.keys(f.field.listeners),[]);
  f.state.dispose();
});

test('error descriptions belong to the named input and clear after correction',()=>{
  const f=setup();
  f.outer.error={textContent:'node_size: invalid',dataset:{gvField:'node_size'}};
  f.observers[0].fn();const render=[...f.frames.values()][0];f.frames.clear();render();
  assert.equal(f.input.attrs['aria-invalid'],'true');
  assert.equal(f.input.attrs['aria-description'],'node_size: invalid');
  f.outer.error=null;f.observers[0].fn();const recover=[...f.frames.values()][0];f.frames.clear();recover();
  assert.equal(f.input.attrs['aria-invalid'],undefined);
  f.state.dispose();
});

test('layout reinitialization reuses live ownership and replacing the owner disposes it',()=>{
  const f=setup();const old=f.observers[0];
  vm.runInNewContext(`(function(){${source}\n})()`,f.context);
  assert.notEqual(old.disconnected,true);
  assert.equal(f.observers.length,1);
  f.context.view.parent={...f.owner,el:root()};
  vm.runInNewContext(`(function(){${source}\n})()`,f.context);
  assert.equal(old.disconnected,true);
  assert.equal(f.observers.length,2);
  assert.deepEqual(Object.keys(f.field.listeners).sort(),['click','keydown','pointerdown']);
  f.state.dispose();assert.equal(Object.keys(f.field.listeners).length,0);
});


test('retired widget roots do not accumulate observers or keyboard handlers',()=>{
  const f=setup();const replacement=root();replacement.inputs=[element()];
  f.owner.children=()=>[{el:{shadowRoot:replacement},model:{id:'size'}},f.tabsView];
  f.observers[0].fn();const render=[...f.frames.values()][0];f.frames.clear();render();
  assert.deepEqual(Object.keys(f.field.listeners),[]);
  assert.equal(f.field.sheets[0].removed,true);
  assert.equal(f.observers[0].observed.includes(f.field),false);
  assert.equal(f.observers[0].observed.includes(replacement),true);
  assert.equal(replacement.inputs[0].attrs['aria-label'],'Node size');
  f.state.dispose();
});

test('error fields use owned identities even when labels differ',()=>{
  const f=setup();
  f.context.data.labels.size='Opacity';
  f.context.data.fields={node_opacity:['size'],node_size:['other-view']};
  f.outer.error={textContent:'node_opacity: invalid',dataset:{gvField:'node_opacity'}};
  f.observers[0].fn();let render=[...f.frames.values()][0];f.frames.clear();render();
  assert.equal(f.input.attrs['aria-invalid'],'true');
  f.outer.error={textContent:'node_size: invalid',dataset:{gvField:'node_size'}};
  f.observers[0].fn();render=[...f.frames.values()][0];f.frames.clear();render();
  assert.equal(f.input.attrs['aria-invalid'],undefined);
  f.state.dispose();
});


test('native color input is supplemental only when an owned text entry is paired',()=>{
  const f=setup();
  f.input.setAttribute('type','color');
  f.state.reconcile();
  assert.notEqual(f.input.attrs['aria-hidden'],'true');
  f.owner.children = (()=>{const children=f.owner.children(); return ()=>[...children,{el:root(),model:{id:'hex-entry'}}]})();
  f.context.data.color_entries={size:'hex-entry'};
  f.state.reconcile();
  assert.equal(f.input.tabIndex,-1);
  assert.equal(f.input.attrs['aria-hidden'],'true');
  f.context.data.color_entries={};
  f.state.reconcile();
  assert.equal(f.input.attrs['aria-hidden'],undefined);
  f.context.data.color_entries={size:'hex-entry'};
  f.state.reconcile();
  f.state.dispose();
  assert.equal(f.input.attrs['aria-hidden'],undefined);
});


test('color pairing requires a live owned entry and restores caller attributes when retired',()=>{
  const f=setup();
  f.input.setAttribute('type','color');
  f.input.setAttribute('tabindex','4');
  f.input.setAttribute('aria-hidden','false');
  f.context.data.color_entries={size:'hex-entry'};
  f.state.reconcile();
  assert.equal(f.input.attrs['aria-hidden'],'false');
  const children=f.owner.children();
  f.owner.children=()=>[...children,{el:root(),model:{id:'hex-entry'}}];
  f.state.reconcile();
  assert.equal(f.input.attrs['aria-hidden'],'true');
  f.owner.children=()=>children;
  f.state.reconcile();
  assert.equal(f.input.attrs['aria-hidden'],'false');
  assert.equal(f.input.attrs.tabindex,'4');
  f.state.dispose();
});


test('server active changes reconcile semantics without DOM mutation or user clicks',()=>{
  const f=setup(), signal=f.tabsModel.properties.active.change;
  const caller=()=>{};signal.connect(caller);
  f.tabsModel.active=2;signal.emit();signal.emit();
  assert.equal(f.frames.size,1);
  const render=[...f.frames.values()][0];f.frames.clear();render();
  assert.deepEqual(f.tabs.map(t=>t.attrs['aria-selected']),['false','false','true']);
  assert.deepEqual(f.tabs.map(t=>t.tabIndex),[-1,-1,0]);
  f.state.reconcile();f.state.reconcile();
  assert.equal(signal.listeners.size,2);
  f.state.dispose();f.state.dispose();
  assert.deepEqual([...signal.listeners],[caller]);
  signal.emit();assert.equal(f.frames.size,0);
});

test('retired tab models disconnect their active signal and reinstallation owns one handler',()=>{
  const f=setup(), signal=f.tabsModel.properties.active.change;
  assert.equal(signal.listeners.size,1);
  vm.runInNewContext(`(function(){${source}\n})()`,f.context);
  assert.equal(signal.listeners.size,1);
  const children=f.owner.children();
  f.owner.children=()=>children.filter(v=>v!==f.tabsView);
  f.state.reconcile();
  assert.equal(signal.listeners.size,0);
  signal.emit();assert.equal(f.frames.size,0);
  f.state.dispose();
});


test('live model titles drive uncached slider labels with owned signal disposal',()=>{
  const f=setup(), child=f.owner.children()[0];
  const signal={listeners:new Set(),connect(fn){this.listeners.add(fn);},disconnect(fn){this.listeners.delete(fn);},emit(){for(const fn of this.listeners)fn();}};
  child.model.title='Height';child.model.properties={title:{change:signal}};
  f.owner.children=()=>[child,f.tabsView];delete f.context.data.labels.size;
  f.state.reconcile();
  assert.equal(f.input.attrs['aria-label'],'Height');
  const external=()=>{};signal.connect(external);
  child.model.title='Plot height (px)';signal.emit();
  const render=[...f.frames.values()][0];f.frames.clear();render();
  assert.equal(f.input.attrs['aria-label'],'Plot height (px)');
  f.state.dispose();assert.deepEqual([...signal.listeners],[external]);
});


test('immediate label reconciliation cancels an already scheduled owned frame',()=>{
  const f=setup();f.observers[0].fn();
  assert.equal(f.frames.size,1);
  f.state.reconcile();
  assert.equal(f.frames.size,0);
  f.state.dispose();assert.equal(f.frames.size,0);
});


function tabDOM(f, ordered=false) {
  const parent=f.tabsRoot, header=parent.headers, panels=f.panels.map(p=>p.el), foreign=element();
  parent.children=ordered?[header,...panels,foreign]:[...panels,header,foreign];
  let moves=0;
  const attach=node=>{
    node.parentNode=parent;
    Object.defineProperty(node,'nextSibling',{configurable:true,get(){return parent.children[parent.children.indexOf(this)+1]??null;}});
    node.remove=function(){this.removed=true;const i=parent.children.indexOf(this);if(i>=0)parent.children.splice(i,1);this.parentNode=null;};
  };
  parent.children.forEach(attach);
  parent.insertBefore=(node,before)=>{
    const i=parent.children.indexOf(node);if(i>=0)parent.children.splice(i,1);
    const j=before===null?parent.children.length:parent.children.indexOf(before);
    assert.ok(j>=0);parent.children.splice(j,0,node);attach(node);moves++;
  };
  const append=parent.appendChild.bind(parent);
  parent.appendChild=node=>{append(node);parent.insertBefore(node,null);};
  return {parent,header,panels,foreign,moves:()=>moves,order:()=>parent.children.filter(n=>n===header||panels.includes(n)||n===foreign)};
}

test('native tab order normalization moves only the owned header and restores it on disposal',()=>{
  const f=setup(),d=tabDOM(f),original=d.order();
  f.state.reconcile();
  assert.deepEqual(d.order(),[d.header,...d.panels,d.foreign]);
  assert.equal(d.moves(),1);
  f.state.reconcile();assert.equal(d.moves(),1);
  f.state.dispose();assert.deepEqual(d.order(),original);
});

test('already ordered tabs stay untouched and retired tab roots restore their owned move',()=>{
  const correct=setup(),d1=tabDOM(correct,true),original=d1.order();
  correct.state.reconcile();correct.state.dispose();
  assert.equal(d1.moves(),0);assert.deepEqual(d1.order(),original);
  const f=setup(),d=tabDOM(f),before=d.order();f.state.reconcile();
  const field=f.owner.children()[0];f.owner.children=()=>[field];
  f.state.reconcile();assert.deepEqual(d.order(),before);f.state.dispose();
});

test('tab order disposal preserves a later caller DOM change',()=>{
  const f=setup(),d=tabDOM(f);f.state.reconcile();
  d.parent.insertBefore(d.foreign,d.panels[0]);
  const callerOrder=d.order();f.state.dispose();
  assert.deepEqual(d.order(),callerOrder);
});


test('moving a tab header preserves focus only within that moved header',()=>{
  const f=setup(),d=tabDOM(f),tab=f.tabs[1];
  d.header.contains=node=>f.tabs.includes(node);
  tab.focus=options=>{f.tabsRoot.activeElement=tab;assert.equal(options.preventScroll,true);};
  const insert=d.parent.insertBefore;
  d.parent.insertBefore=(node,before)=>{insert(node,before);f.tabsRoot.activeElement=null;};
  f.tabsRoot.activeElement=tab;
  f.state.reconcile();assert.equal(f.tabsRoot.activeElement,tab);
  f.state.dispose();assert.equal(f.tabsRoot.activeElement,tab);
  const other=setup(),d2=tabDOM(other),input=other.input;
  d2.header.contains=()=>false;other.tabsRoot.activeElement=input;
  other.state.reconcile();assert.equal(other.tabsRoot.activeElement,input);
  other.state.dispose();
});


test('validation state comes from typed metadata, never title words',()=>{
  const f=setup(),owned=f.owner.children();f.owner.children=()=>owned;
  owned[0].model.title='Reading (invalid) channel';f.context.data.labels.size=owned[0].model.title;
  f.state.reconcile();assert.equal(f.input.attrs['aria-invalid'],undefined);
  f.context.data.validation={size:'invalid'};f.state.reconcile();
  assert.equal(f.input.attrs['aria-invalid'],'true');
  f.context.data.validation.size='';f.state.reconcile();
  assert.equal(f.input.attrs['aria-invalid'],undefined);
  f.state.dispose();
});

test('empty names and retired roots restore only owned input semantics',()=>{
  const f=setup(),owned=f.owner.children();f.owner.children=()=>owned;
  f.context.data.validation={size:'invalid'};f.state.reconcile();
  f.context.data.labels.size='';owned[0].model.title='';f.context.data.validation.size='';f.state.reconcile();
  assert.equal(f.input.attrs['aria-label'],undefined);
  assert.equal(f.input.attrs['aria-invalid'],undefined);
  assert.equal(f.input.attrs['aria-description'],undefined);
  assert.equal(f.up.attrs['aria-label'],undefined);
  assert.equal(f.down.attrs['aria-label'],undefined);
  f.context.data.labels.size='Restored name';f.state.reconcile();
  f.owner.children=()=>[f.tabsView];f.state.reconcile();
  assert.equal(f.input.attrs['aria-label'],undefined);
  f.state.dispose();
});

test('disposal preserves a later caller input semantic edit',()=>{
  const f=setup();f.input.setAttribute('aria-label','Caller edit');f.state.dispose();
  assert.equal(f.input.attrs['aria-label'],'Caller edit');
});


test('original caller input semantics survive owned validation and disposal',()=>{
  const f=setup();f.state.dispose();
  f.input.setAttribute('aria-label','Caller name');f.input.setAttribute('aria-invalid','true');
  f.input.setAttribute('aria-description','Caller validation');
  f.context.data.validation={size:'invalid'};
  vm.runInNewContext(`(function(){${source}\n})()`,f.context);
  assert.equal(f.input.attrs['aria-label'],'Node size');
  assert.notEqual(f.input.attrs['aria-description'],'Caller validation');
  f.state.dispose();
  assert.equal(f.input.attrs['aria-label'],'Caller name');
  assert.equal(f.input.attrs['aria-invalid'],'true');
  assert.equal(f.input.attrs['aria-description'],'Caller validation');
});


function ownedAction(f) {
  const host={isConnected:true},shadow=root();host.shadowRoot=shadow;
  f.context.document.body=element();f.context.document.activeElement=f.context.document.body;
  const makeButton=()=>{
    const button={...element(),isConnected:true,disabled:false};
    button.focus=()=>{button.focused=true;shadow.activeElement=button;f.context.document.activeElement=host;};
    return button;
  };
  let button=makeButton();
  shadow.querySelector=selector=>selector==='button'?button:null;
  const action={el:host,model:{id:'saved-action'},children:()=>[],render(){
    const focused=shadow.activeElement===button;
    button.isConnected=false;button=makeButton();
    for(const sheet of shadow.sheets) sheet.parentNode=null;shadow.sheets=[];
    if(focused){shadow.activeElement=null;f.context.document.activeElement=f.context.document.body;}
  }};
  const children=f.owner.children();f.owner.children=()=>[...children,action];
  f.context.data.focus_buttons=['saved-action'];
  return {action,shadow,button:()=>button,original:action.render};
}

test('owned action rerenders retain native focus on the same action and restore the render hook',()=>{
  const f=setup(),a=ownedAction(f);f.state.reconcile();
  a.button().focus();a.action.render();assert.equal(a.button().focused,true);
  assert.notEqual(a.action.render,a.original);
  f.state.dispose();assert.equal(a.action.render,a.original);
});

test('action rerenders do not steal caller focus and retirement restores only owned hooks',()=>{
  const f=setup(),a=ownedAction(f);f.state.reconcile();
  const caller=element();f.context.document.activeElement=caller;
  a.action.render();assert.equal(f.context.document.activeElement,caller);
  assert.notEqual(a.button().focused,true);
  const native=f.owner.children();f.owner.children=()=>native.filter(v=>v!==a.action);
  f.state.reconcile();assert.equal(a.action.render,a.original);f.state.dispose();
  const other=setup(),b=ownedAction(other);other.state.reconcile();
  const replacement=()=>{};b.action.render=replacement;other.state.dispose();
  assert.equal(b.action.render,replacement);
});


test('owned action hooks restore the original prototype lookup',()=>{
  const f=setup(),a=ownedAction(f);
  delete a.action.render;Object.setPrototypeOf(a.action,{render:a.original});
  f.state.reconcile();assert.equal(Object.hasOwn(a.action,'render'),true);
  f.state.dispose();assert.equal(Object.hasOwn(a.action,'render'),false);
  assert.equal(a.action.render,a.original);
});


test('native action rerender restores the owned focus stylesheet once',()=>{
  const f=setup(),a=ownedAction(f);f.state.reconcile();
  const sheet=a.shadow.sheets[0];a.button().focus();a.action.render();
  assert.deepEqual(a.shadow.sheets,[sheet]);
  f.state.reconcile();f.state.reconcile();assert.equal(a.shadow.sheets.length,1);
  f.state.dispose();assert.equal(sheet.removed,true);
});


const tabHeaderSource=fs.readFileSync(require('node:path').join(__dirname,'../alg_graphs/tab_headers.js'),'utf8');
const bindHeaders=vm.runInNewContext(`(function(){${tabHeaderSource};return bindTabHeaders;})()`,{Promise,Map,Set});
function nativeTabs(parent=null) {
  const container={}, child={model:{}}, model={disabled:false,tabs:[{title:'One',disabled:false,closable:false,tooltip:null},{title:'Two',disabled:false,closable:false,tooltip:null}]};
  class Native {
    constructor(){this.model=model;this.parent=parent;this.header_el=container;this.calls=0;this.removed=0;this.updates=0;this._update_headers();}
    children(){return [child];}
    _update_headers(){this.calls++;this.header_els=this.model.tabs.map(()=>({parentNode:this.header_el}));}
    update_children(){this.updates++;return Promise.resolve(this.updates);}
    remove(){this.removed++;}
  }
  return new Native();
}
const tabLifetime=id=>({id,data:{closed:[false]}});
const closeLifetime=l=>{l.data.closed[0]=true;bindHeaders(l);};

test('equivalent native header metadata preserves pointer target identity through child replacements',()=>{
  const tabs=nativeTabs(),l=tabLifetime('one');bindHeaders(l,tabs);
  const target=tabs.header_els[1];tabs.model.tabs=tabs.model.tabs.map(t=>({...t,child:{}}));
  tabs._update_headers();assert.equal(tabs.header_els[1],target);assert.equal(tabs.calls,1);
  closeLifetime(l);tabs._update_headers();assert.notEqual(tabs.header_els[1],target);
});

test('header changes and new native containers still delegate to the native renderer',()=>{
  for(const field of ['title','disabled','closable','tooltip']){
    const tabs=nativeTabs(),l=tabLifetime(field);bindHeaders(l,tabs);
    tabs.model.tabs[0][field]=field==='title'?'Renamed':field==='tooltip'?{}:true;
    tabs._update_headers();assert.equal(tabs.calls,2);closeLifetime(l);
  }
  const tabs=nativeTabs(),l=tabLifetime('container');bindHeaders(l,tabs);
  tabs.header_el={};tabs._update_headers();assert.equal(tabs.calls,2);
  tabs.model.disabled=true;tabs._update_headers();assert.equal(tabs.calls,3);closeLifetime(l);
});

test('shared containing tabs survive temporary child removal and release the last owner only',()=>{
  const host=nativeTabs(),a=nativeTabs(host),b=nativeTabs(host),left=tabLifetime('left'),right=tabLifetime('right');
  const original=host._update_headers;bindHeaders(left,a);bindHeaders(right,b);const shared=host._update_headers;
  a.remove();assert.equal(left._alg_graphs_tabs.has(a),false);assert.equal(host._update_headers,shared);
  closeLifetime(left);assert.equal(host._update_headers,shared);
  closeLifetime(right);assert.equal(host._update_headers,original);assert.equal(Object.hasOwn(host,'_update_headers'),false);
});

test('retirement preserves caller hook changes and leaves unrelated sibling tabs untouched',()=>{
  const host=nativeTabs(),child=nativeTabs(host),sibling=nativeTabs(),l=tabLifetime('owner');
  const untouched=sibling._update_headers;bindHeaders(l,child);
  const saved=host._update_headers;let calls=0;
  const caller=function(...args){calls++;return saved.apply(this,args);};host._update_headers=caller;closeLifetime(l);
  assert.equal(host._update_headers,caller);assert.equal(sibling._update_headers,untouched);
  assert.equal(host._alg_graphs_tab_headers,undefined);
  const before=host.calls;host._update_headers();assert.equal(calls,1);assert.equal(host.calls,before+1);
});

test('legacy child construction is serialized and each failure remains visible with recovery',async()=>{
  const tabs=nativeTabs(),l=tabLifetime('queue'),calls=[],gates=[];
  tabs.update_children=function(value){calls.push(value);return new Promise((resolve,reject)=>gates.push({resolve,reject}));};
  const original=tabs.update_children;bindHeaders(l,tabs);
  const first=tabs.update_children('first'),second=tabs.update_children('second');
  await Promise.resolve();assert.deepEqual(calls,['first']);
  gates[0].reject(new Error('native build failure'));await assert.rejects(first,/native build failure/);
  await Promise.resolve();assert.deepEqual(calls,['first','second']);gates[1].resolve(2);assert.equal(await second,2);
  closeLifetime(l);assert.equal(tabs.update_children,original);
});

test('native child queues stay untouched and owner close preserves queued native work',async()=>{
  const current=nativeTabs();current._children_update=Promise.resolve();const original=current.update_children,l=tabLifetime('current');
  bindHeaders(l,current);assert.equal(current.update_children,original);closeLifetime(l);
  const legacy=nativeTabs(),other=tabLifetime('closed');bindHeaders(other,legacy);
  const retained=legacy.update_children;const queued=legacy.update_children();closeLifetime(other);await queued;assert.equal(legacy.updates,1);
  await retained.call(legacy);assert.equal(legacy.updates,2);
});

test('native ancestor removal releases every owner ledger and calls original remove exactly once',()=>{
  const host=nativeTabs(),a=nativeTabs(host),b=nativeTabs(host),left=tabLifetime('left'),right=tabLifetime('right');
  bindHeaders(left,a);bindHeaders(right,b);host.remove();
  assert.equal(host.removed,1);assert.equal(left._alg_graphs_tabs.has(host),false);assert.equal(right._alg_graphs_tabs.has(host),false);
  closeLifetime(left);closeLifetime(right);
});


function gestureDocument(f) {
  const surface=()=>({handlers:new Map(),addEventListener(type,fn){if(!this.handlers.has(type))this.handlers.set(type,new Set());this.handlers.get(type).add(fn);},
    removeEventListener(type,fn){this.handlers.get(type)?.delete(fn);},emit(type,event){for(const fn of [...(this.handlers.get(type)??[])])fn(event);},count(){return [...this.handlers.values()].reduce((n,s)=>n+s.size,0);}});
  const doc=Object.assign(f.context.document,surface());doc.defaultView=surface();f.tabsRoot.ownerDocument=doc;
  const down=id=>f.tabsRoot.listeners.pointerdown({button:0,isPrimary:true,pointerId:id,target:{closest:()=>f.tabs[1]}});
  const flush=()=>{for(const [id,fn] of [...f.frames]){f.frames.delete(id);fn();}};
  return {doc,down,flush};
}

test('owned header normalization waits for pointer release outside the component',()=>{
  const f=setup(),d=tabDOM(f),g=gestureDocument(f);assert.equal(g.doc.count(),0);
  g.down(1);f.state.reconcile();assert.equal(d.moves(),0);assert.equal(g.doc.count(),2);
  g.doc.emit('pointerup',{pointerId:1});assert.equal(g.doc.count(),0);assert.equal(g.doc.defaultView.count(),0);
  assert.equal(d.moves(),0);g.flush();assert.equal(d.moves(),1);f.state.dispose();
});

test('pointer cancellation, mismatched IDs and window blur release only active gesture ownership',()=>{
  const f=setup(),d=tabDOM(f),g=gestureDocument(f);g.down(1);g.down(2);
  g.doc.emit('pointerup',{pointerId:9});g.doc.emit('pointerup',{pointerId:1});f.state.reconcile();assert.equal(d.moves(),0);
  g.doc.emit('pointercancel',{pointerId:2});g.flush();assert.equal(d.moves(),1);assert.equal(g.doc.count(),0);
  g.down(3);g.doc.defaultView.emit('blur',{});assert.equal(g.doc.count(),0);assert.equal(g.doc.defaultView.count(),0);f.state.dispose();
});

test('disposal and root retirement remove temporary document/window gesture listeners',()=>{
  for(const retire of [false,true]){
    const f=setup();tabDOM(f);const g=gestureDocument(f);g.down(1);
    if(retire){const field=f.owner.children()[0];f.owner.children=()=>[field];f.state.reconcile();}
    else f.state.dispose();
    assert.equal(g.doc.count(),0);assert.equal(g.doc.defaultView.count(),0);
    assert.equal(f.tabsRoot.listeners.pointerdown,undefined);f.state.dispose();assert.equal(f.frames.size,0);
  }
});


test('layout callbacks during a native press reuse its ownership and defer header moves',()=>{
  const f=setup(),d=tabDOM(f),g=gestureDocument(f);g.down(1);
  vm.runInNewContext(`(function(){${source}\n})()`,f.context);
  assert.equal(f.observers.length,1);assert.equal(d.moves(),0);assert.equal(g.doc.count(),2);
  g.doc.emit('pointerup',{pointerId:1});g.flush();assert.equal(d.moves(),1);
  f.state.dispose();assert.equal(g.doc.count(),0);assert.equal(g.doc.defaultView.count(),0);
});


test('actual concatenated script releases a closed owner while a shared host stays active',()=>{
  const {spawnSync}=require('node:child_process');
  const script=`
    const vm=require('node:vm'),assert=require('node:assert/strict');
    const source=${JSON.stringify(source)},helper=${JSON.stringify(tabHeaderSource)};
    ${element.toString()}
${root.toString()}
${setup.toString()}
${nativeTabs.toString()}
    const initialize=new Function('view','data','state','document','MutationObserver','requestAnimationFrame','cancelAnimationFrame',helper+'\\nbindTabHeaders(data.tab_lifetime,view.parent);\\n'+source);
    const bind=new Function(helper+';return bindTabHeaders;')();
    const prepare=(host,life)=>{const f=setup();f.state.dispose();f.context.state={};f.owner.parent=host;f.context.data.tab_lifetime=life;
      initialize(f.context.view,f.context.data,f.context.state,f.context.document,f.context.MutationObserver,f.context.requestAnimationFrame,f.context.cancelAnimationFrame);return f;};
    (async()=>{
      let host=nativeTabs(),aLife={id:'a',data:{closed:[false]}},bLife={id:'b',data:{closed:[false]}},a=prepare(host,aLife),b=prepare(host,bLife);
      const ref=new WeakRef(a.owner);a.context.state.dispose();aLife.data.closed[0]=true;bind(aLife);a=null;
      for(let i=0;i<15;i++){await new Promise(setImmediate);global.gc();}
      assert.equal(ref.deref(),undefined,'A is retained by the shared host generated-script environment');
      b.context.state.dispose();bLife.data.closed[0]=true;bind(bLife);b=null;host=null;
    })().catch(error=>{console.error(error);process.exitCode=1;});
  `;
  const result=spawnSync(process.execPath,['--expose-gc'],{input:script,encoding:'utf8'});
  assert.equal(result.status,0,(result.error?.stack??'')+result.stdout+result.stderr);
});


test('retirement preserves caller work queued before and after close with visible failures',async()=>{
  for(const reject of [false,true]){
    const tabs=nativeTabs(),l=tabLifetime('in-flight'),calls=[],gates=[];
    tabs.update_children=function(value){calls.push(value);return new Promise((resolve,reject)=>gates.push({resolve,reject}));};
    const original=tabs.update_children;bindHeaders(l,tabs);const retained=tabs.update_children;
    const first=tabs.update_children('entered'),before=tabs.update_children('before close');
    const outcome=first.then(value=>({value}),error=>({error}));
    await Promise.resolve();closeLifetime(l);
    const caller=tabs.update_children('caller'),composed=retained.call(tabs,'retained');
    await Promise.resolve();assert.deepEqual(calls,['entered']);
    if(reject)gates[0].reject(new Error('entered build failed'));else gates[0].resolve(1);
    const result=await outcome;
    if(reject)assert.match(result.error.message,/entered build failed/);else assert.equal(result.value,1);
    await Promise.resolve();assert.deepEqual(calls,['entered','before close']);
    gates[1].resolve(2);assert.equal(await before,2);
    await Promise.resolve();assert.deepEqual(calls,['entered','before close','caller']);
    gates[2].resolve(3);assert.equal(await caller,3);
    await Promise.resolve();assert.deepEqual(calls,['entered','before close','caller','retained']);
    gates[3].resolve(4);assert.equal(await composed,4);
    assert.equal(tabs.update_children,original);assert.equal(tabs._alg_graphs_tab_headers,undefined);
  }
});

test('a remount during retirement preserves native requests and caller hooks',async()=>{
  const tabs=nativeTabs(),a=tabLifetime('old'),b=tabLifetime('new'),calls=[];let finish;
  tabs.update_children=function(value){calls.push(value);return value==='first'?new Promise(resolve=>finish=resolve):Promise.resolve(value);};
  bindHeaders(a,tabs);const first=tabs.update_children('first'),old=tabs.update_children('old');
  await Promise.resolve();closeLifetime(a);bindHeaders(b,tabs);
  const next=tabs.update_children('new');finish(1);await first;await old;assert.equal(await next,'new');
  assert.deepEqual(calls,['first','old','new']);
  const owned=tabs.update_children;tabs.update_children=function(...args){return owned.apply(this,args);};
  const caller=tabs.update_children;closeLifetime(b);assert.equal(tabs.update_children,caller);
  assert.equal(await caller.call(tabs,'after'),'after');
});


test('refresh preserves later caller semantic values for clear retirement and disposal',()=>{
  for(const action of ['clear','retire','dispose']){
    const f=setup(),owned=f.owner.children();f.owner.children=()=>owned;
    f.context.data.validation={size:'invalid'};f.state.reconcile();
    for(const suffix of ['first','latest']){
      f.input.setAttribute('aria-label','Caller '+suffix);
      f.input.setAttribute('aria-invalid','false');
      f.input.setAttribute('aria-description','Caller validation '+suffix);
      f.up.setAttribute('aria-label','Caller increase '+suffix);
      f.state.reconcile();f.state.reconcile();
      assert.equal(f.input.attrs['aria-label'],'Node size');
      assert.equal(f.input.attrs['aria-invalid'],'true');
    }
    if(action==='clear'){
      f.context.data.labels.size='';owned[0].model.title='';f.context.data.validation.size='';f.state.reconcile();
    }else if(action==='retire'){f.owner.children=()=>[f.tabsView];f.state.reconcile();}
    else f.state.dispose();
    assert.equal(f.input.attrs['aria-label'],'Caller latest',action);
    assert.equal(f.input.attrs['aria-invalid'],'false',action);
    assert.equal(f.input.attrs['aria-description'],'Caller validation latest',action);
    assert.equal(f.up.attrs['aria-label'],'Caller increase latest',action);
    f.state.dispose();
  }
});

test('caller semantic removals survive a subsequent owned refresh and close',()=>{
  const f=setup();f.state.dispose();
  for(const name of ['aria-label','aria-invalid','aria-description'])f.input.setAttribute(name,'Original caller');
  f.context.data.validation={size:'invalid'};vm.runInNewContext(`(function(){${source}\n})()`,f.context);
  for(const name of ['aria-label','aria-invalid','aria-description'])f.input.removeAttribute(name);
  f.state.reconcile();f.state.dispose();
  for(const name of ['aria-label','aria-invalid','aria-description'])assert.equal(f.input.getAttribute(name),null);
});


test('keyboard activation skips disabled TabPanels and all-disabled lists remain inert',()=>{
  const f=setup(),models=f.tabsModel.tabs;
  models[1].disabled=true;f.state.reconcile();
  assert.equal(f.tabs[1].attrs['aria-disabled'],'true');
  const key=(key,index=f.tabsModel.active)=>{let prevented=false;f.tabsRoot.listeners.keydown({key,target:{closest:()=>f.tabs[index]},preventDefault(){prevented=true;}});return prevented;};
  key('ArrowRight');assert.equal(f.tabsModel.active,2);
  key('ArrowLeft');assert.equal(f.tabsModel.active,0);
  key('End');assert.equal(f.tabsModel.active,2);
  models[0].disabled=true;f.state.reconcile();key('Home');assert.equal(f.tabsModel.active,2);
  models[2].disabled=true;f.state.reconcile();
  assert.deepEqual(f.tabs.map(t=>t.tabIndex),[-1,-1,-1]);
  const active=f.tabsModel.active;
  for(const name of ['ArrowRight','ArrowLeft','Home','End']){assert.equal(key(name),true);assert.equal(f.tabsModel.active,active);}
  models[1].disabled=false;f.state.reconcile();assert.equal(f.tabsModel.active,1);
  assert.deepEqual(f.tabs.map(t=>t.tabIndex),[-1,0,-1]);f.state.dispose();
});

test('live disabled changes repair active selection and release replaced TabPanel subscriptions',()=>{
  const f=setup(),models=f.tabsModel.tabs;
  const signal=()=>({listeners:new Set(),connect(fn){this.listeners.add(fn);},disconnect(fn){this.listeners.delete(fn);},emit(){for(const fn of this.listeners)fn();}});
  const signals=models.map(model=>{const change=signal();model.properties={disabled:{change}};return change;});
  const caller=()=>{};signals[0].connect(caller);f.state.reconcile();
  models[0].disabled=true;signals[0].emit();assert.equal(f.frames.size,1);
  const render=[...f.frames.values()][0];f.frames.clear();render();
  assert.equal(f.tabsModel.active,1);assert.equal(f.tabs[0].attrs['aria-disabled'],'true');
  f.tabsModel.tabs=models.map(model=>({child:model.child,disabled:false}));f.state.reconcile();
  assert.deepEqual([...signals[0].listeners],[caller]);assert.equal(signals[1].listeners.size,0);
  f.state.dispose();assert.equal(signals[2].listeners.size,0);
});


test('disabled metadata header rebuild transfers native tab focus to the enabled selection',()=>{
  const f=setup();f.tabsRoot.activeElement=f.tabs[0];f.tabsView.header_els=f.tabs;
  f.tabsView._update_headers=()=>{
    f.tabs=Array.from({length:3},element);f.tabsRoot.headers.querySelectorAll=()=>f.tabs;
    f.tabsView.header_els=f.tabs;f.tabsRoot.activeElement=null;
  };
  f.tabsModel.tabs[0].disabled=true;f.state.reconcile();
  assert.equal(f.tabsModel.active,1);assert.equal(f.tabs[1].focused,true);f.state.dispose();
});


test('tab orientation selects the matching arrow axis and leaves scrolling keys untouched',()=>{
  const f=setup();
  const key=name=>{let prevented=false;f.tabsRoot.listeners.keydown({key:name,target:{closest:()=>f.tabs[f.tabsModel.active]},preventDefault(){prevented=true;}});return prevented;};
  for(const location of ['left','right','above','below']){
    const vertical=['left','right'].includes(location);f.tabsModel.tabs_location=location;f.tabsModel.active=0;f.state.reconcile();
    assert.equal(f.tabsRoot.headers.attrs['aria-orientation'],vertical?'vertical':'horizontal');
    assert.equal(key(vertical?'ArrowRight':'ArrowDown'),false);assert.equal(f.tabsModel.active,0);
    assert.equal(key(vertical?'ArrowDown':'ArrowRight'),true);assert.equal(f.tabsModel.active,1);
    key(vertical?'ArrowUp':'ArrowLeft');assert.equal(f.tabsModel.active,0);
    f.tabsModel.tabs[1].disabled=true;f.state.reconcile();
    key(vertical?'ArrowDown':'ArrowRight');assert.equal(f.tabsModel.active,2);
    key('Home');assert.equal(f.tabsModel.active,0);key('End');assert.equal(f.tabsModel.active,2);
    f.tabsModel.tabs[1].disabled=false;
  }
  f.state.dispose();
});

test('live tab orientation signals update semantics and release only owned subscriptions',()=>{
  const f=setup(),signal={listeners:new Set(),connect(fn){this.listeners.add(fn);},disconnect(fn){this.listeners.delete(fn);},emit(){for(const fn of this.listeners)fn();}};
  const caller=()=>{};signal.connect(caller);f.tabsModel.properties.tabs_location={change:signal};f.state.reconcile();
  f.tabsModel.tabs_location='right';signal.emit();assert.equal(f.frames.size,1);
  const render=[...f.frames.values()][0];f.frames.clear();render();
  assert.equal(f.tabsRoot.headers.attrs['aria-orientation'],'vertical');
  f.owner.children=()=>[];f.state.reconcile();assert.deepEqual([...signal.listeners],[caller]);
  f.state.dispose();assert.deepEqual([...signal.listeners],[caller]);
});


test('live tab location invalidates native geometry only when location changes',()=>{
  const f=setup();let calls=0;f.tabsView.invalidate_layout=()=>calls++;
  f.tabsModel.tabs_location='left';f.state.reconcile();f.state.reconcile();assert.equal(calls,1);
  f.tabsModel.tabs_location='right';f.state.reconcile();assert.equal(calls,2);
  f.tabsModel.tabs[1].disabled=true;f.state.reconcile();assert.equal(calls,2);f.state.dispose();
});


test('native removal cancels unstarted builds but preserves the entered result',async()=>{
  const tabs=nativeTabs(),life=tabLifetime('removed'),calls=[];let release;
  tabs.update_children=function(value){calls.push(value);return value==='first'?new Promise(resolve=>release=resolve):Promise.resolve(value);};
  bindHeaders(life,tabs);const retained=tabs.update_children;
  const first=tabs.update_children('first'),backlog=tabs.update_children('cancel');
  await Promise.resolve();tabs.remove();release(17);
  assert.equal(await first,17);assert.equal(await backlog,undefined);
  assert.deepEqual(calls,['first']);assert.equal(await retained.call(tabs,'after remove'),undefined);
  assert.deepEqual(calls,['first']);closeLifetime(life);
});

test('queued caller rejection after last-owner close remains visible and permits recovery',async()=>{
  const tabs=nativeTabs(),life=tabLifetime('caller-failure');let release;
  tabs.update_children=value=>value==='gate'?new Promise(resolve=>release=resolve):
    value==='fail'?Promise.reject(new Error('caller failed')):Promise.resolve(value);
  bindHeaders(life,tabs);const first=tabs.update_children('gate');await Promise.resolve();
  const second=tabs.update_children('fail');const rejected=assert.rejects(second,/caller failed/);
  closeLifetime(life);release(1);await first;await rejected;
  assert.equal(await tabs.update_children('recovery'),'recovery');
});


test('retained hooks share the new generation queue after quiescent restoration',{timeout:3000},async()=>{
  const tabs=nativeTabs(),a=tabLifetime('first-owner'),b=tabLifetime('second-owner'),calls=[],gates=[];
  tabs.update_children=function(value){calls.push(value);return new Promise((resolve,reject)=>gates.push({resolve,reject}));};
  const original=tabs.update_children;bindHeaders(a,tabs);const old=tabs.update_children;closeLifetime(a);
  assert.equal(tabs.update_children,original);bindHeaders(b,tabs);
  const first=tabs.update_children('new'),second=old.call(tabs,'retained');
  await Promise.resolve();assert.deepEqual(calls,['new']);gates[0].resolve(1);await first;
  await Promise.resolve();assert.deepEqual(calls,['new','retained']);gates[1].resolve(2);assert.equal(await second,2);
  closeLifetime(b);assert.equal(tabs.update_children,original);
});

test('retained unowned work temporarily gates native callers and restores exact identity',{timeout:3000},async()=>{
  const tabs=nativeTabs(),life=tabLifetime('retired'),calls=[],gates=[];
  tabs.update_children=function(value){calls.push(value);return new Promise(resolve=>gates.push(resolve));};
  const original=tabs.update_children;bindHeaders(life,tabs);const old=tabs.update_children;closeLifetime(life);
  const first=old.call(tabs,'retained'),second=tabs.update_children('native caller');
  await Promise.resolve();assert.deepEqual(calls,['retained']);gates[0](1);await first;
  await Promise.resolve();assert.deepEqual(calls,['retained','native caller']);gates[1](2);await second;
  assert.equal(tabs.update_children,original);assert.equal(tabs._alg_graphs_tab_headers,undefined);
});

test('remount absorbs a temporary gate and synchronous caller composition delegates once',{timeout:3000},async()=>{
  const tabs=nativeTabs(),a=tabLifetime('a'),b=tabLifetime('b'),calls=[];let release;
  tabs.update_children=function(value){calls.push(value);return value==='first'?new Promise(resolve=>release=resolve):Promise.resolve(value);};
  bindHeaders(a,tabs);const old=tabs.update_children;closeLifetime(a);
  let hooks=0;const caller=function(...args){hooks++;return old.apply(this,args);};tabs.update_children=caller;
  const first=old.call(tabs,'first');await Promise.resolve();bindHeaders(b,tabs);
  const second=tabs.update_children('second');release(1);await first;assert.equal(await second,'second');
  assert.deepEqual(calls,['first','second']);assert.equal(hooks,1);
  closeLifetime(b);assert.equal(tabs.update_children,caller);
  assert.equal(await tabs.update_children('after'),'after');assert.equal(hooks,2);
});

test('temporary unowned queue observes native removal and cancels its backlog',{timeout:3000},async()=>{
  const tabs=nativeTabs(),life=tabLifetime('gone'),calls=[];let release;
  tabs.update_children=function(value){calls.push(value);return new Promise(resolve=>release=resolve);};
  bindHeaders(life,tabs);const old=tabs.update_children;closeLifetime(life);
  const first=old.call(tabs,'first');await Promise.resolve();const second=tabs.update_children('cancel');
  tabs.remove();release(1);await first;assert.equal(await second,undefined);
  assert.deepEqual(calls,['first']);assert.equal(tabs.removed,1);
  assert.equal(await old.call(tabs,'after remove'),undefined);
});

test('retained-generation rejection reaches its caller and does not poison recovery',{timeout:3000},async()=>{
  const tabs=nativeTabs(),a=tabLifetime('old'),b=tabLifetime('new');let release;
  tabs.update_children=value=>value==='gate'?new Promise(resolve=>release=resolve):value==='fail'?Promise.reject(new Error('retained failure')):Promise.resolve(value);
  bindHeaders(a,tabs);const old=tabs.update_children;closeLifetime(a);bindHeaders(b,tabs);
  const first=tabs.update_children('gate');await Promise.resolve();
  const failed=old.call(tabs,'fail');const rejected=assert.rejects(failed,/retained failure/);
  release(1);await first;await rejected;assert.equal(await tabs.update_children('recover'),'recover');closeLifetime(b);
});


test('removal during a composed hook prevents its retained native delegate',{timeout:3000},async()=>{
  const tabs=nativeTabs(),a=tabLifetime('before'),b=tabLifetime('after');let builds=0;
  tabs.update_children=()=>{builds++;return Promise.resolve();};
  bindHeaders(a,tabs);const old=tabs.update_children;closeLifetime(a);
  tabs.update_children=function(){tabs.remove();return old.call(this);};bindHeaders(b,tabs);
  await tabs.update_children();assert.equal(builds,0);assert.equal(tabs.removed,1);closeLifetime(b);
});

test('synchronous native notifications enqueue the currently installed method',{timeout:3000},async()=>{
  const tabs=nativeTabs(),life=tabLifetime('nested'),calls=[];let release,later;
  tabs.update_children=function(value){calls.push(value);if(value==='first'){later=tabs.update_children('second');return new Promise(resolve=>release=resolve);}return Promise.resolve(value);};
  bindHeaders(life,tabs);const first=tabs.update_children('first');await Promise.resolve();
  assert.deepEqual(calls,['first']);release(1);await first;assert.equal(await later,'second');
  assert.deepEqual(calls,['first','second']);closeLifetime(life);
});


for(const release of ['pair','root','dispose'])for(const refresh of [false,true])for(const edit of ['write','remove']){
  test(`supplemental color ownership preserves later ${edit} through ${release}, refresh=${refresh}`,()=>{
    const f=setup();f.state.dispose();const children=f.owner.children();
    f.owner.children=()=>[...children,{el:root(),model:{id:'hex-entry'}}];
    f.context.data.color_entries={size:'hex-entry'};f.input.setAttribute('type','color');
    f.input.setAttribute('aria-hidden','true');f.input.tabIndex=5;
    vm.runInNewContext(`(function(){${source}\n})()`,f.context);
    assert.equal(f.input.tabIndex,-1);
    if(edit==='write'){f.input.setAttribute('aria-hidden','false');f.input.tabIndex=4;}
    else{f.input.removeAttribute('aria-hidden');f.input.removeAttribute('tabindex');}
    if(refresh){f.state.reconcile();f.state.reconcile();assert.equal(f.input.tabIndex,-1);}
    if(release==='pair'){f.context.data.color_entries={};f.state.reconcile();assert.equal(f.input.attrs['aria-label'],'Node size');}
    else if(release==='root'){f.owner.children=()=>[f.tabsView];f.state.reconcile();}
    else f.state.dispose();
    assert.equal(f.input.getAttribute('aria-hidden'),edit==='write'?'false':null);
    assert.equal(f.input.getAttribute('tabindex'),edit==='write'?'4':null);
    assert.equal(f.input.tabIndex,edit==='write'?4:0);
    f.state.dispose();assert.equal(f.input.getAttribute('tabindex'),edit==='write'?'4':null);
  });
}


test('idle native destruction retires a retained adapter after hook restoration',{timeout:3000},async()=>{
  const tabs=nativeTabs(),life=tabLifetime('idle removal');tabs.is_destroyed=false;
  const remove=tabs.remove;tabs.remove=function(...args){const result=remove.apply(this,args);this.is_destroyed=true;return result;};
  const original=tabs.update_children;bindHeaders(life,tabs);const old=tabs.update_children;closeLifetime(life);
  assert.equal(tabs.update_children,original);tabs.remove();
  assert.equal(await old.call(tabs),undefined);assert.equal(tabs.updates,0);
  assert.equal(tabs.update_children,original);assert.equal(tabs._alg_graphs_tab_queue.temporary,null);
});

for (const composed of [false, true]) {
  test(`retained synchronous native notifications stay queued, composed=${composed}`, {timeout:3000}, async()=>{
    const tabs=nativeTabs(),a=tabLifetime('notify-old'),b=tabLifetime('notify-new');
    let retained,later,release,active=0,max=0;const calls=[];
    tabs.update_children=function(value){
      calls.push(value);active++;max=Math.max(max,active);
      if(value==='first'){
        later=retained.call(tabs,'second');
        return new Promise(resolve=>release=()=>{active--;resolve(1);});
      }
      active--;return Promise.resolve(2);
    };
    bindHeaders(a,tabs);retained=tabs.update_children;closeLifetime(a);
    let hooks=0;
    if(composed)tabs.update_children=function(...args){hooks++;return retained.apply(this,args);};
    bindHeaders(b,tabs);
    const first=tabs.update_children('first');await Promise.resolve();
    const entered=calls.slice();release();await first;await later;closeLifetime(b);
    assert.deepEqual(entered,['first']);assert.equal(max,1);
    assert.deepEqual(calls,['first','second']);assert.equal(hooks,composed?1:0);
  });
}

for (const depth of [1, 2]) {
  test(`native entry stays consumed after forwarding through ${depth} hook layers`, {timeout:3000}, async()=>{
    const tabs=nativeTabs(),a=tabLifetime('consumed-base');
    let release,active=0,max=0;const calls=[],notifications=[];
    tabs.update_children=function(value){
      calls.push(value);active++;max=Math.max(max,active);
      if(value==='first')return new Promise(resolve=>release=()=>{active--;resolve(1);});
      active--;return Promise.resolve(value);
    };
    bindHeaders(a,tabs);const retained=tabs.update_children;closeLifetime(a);
    let delegate=retained;
    for(let i=0;i<depth;i++){
      const previous=delegate;
      tabs.update_children=function(value){
        const result=previous.call(this,value);
        if(value==='first')notifications.push(retained.call(this,'notification'));
        return result;
      };
      const life=tabLifetime('layer-'+i);bindHeaders(life,tabs);delegate=tabs.update_children;
      if(i+1<depth)closeLifetime(life);
      else{
        const first=tabs.update_children('first');await Promise.resolve();
        const entered=calls.slice();release();await first;await Promise.all(notifications);closeLifetime(life);
        assert.deepEqual(entered,['first']);assert.equal(max,1);
        assert.equal(calls.length,depth+1);
      }
    }
  });
}
