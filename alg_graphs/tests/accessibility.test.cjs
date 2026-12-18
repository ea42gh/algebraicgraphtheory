const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source = fs.readFileSync(require('node:path').join(__dirname, '../alg_graphs/accessibility.js'), 'utf8');

function element() {
  return {attrs: {}, dataset: {}, tabIndex: 0, id: '', removed: false,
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

test('reinitializing disposes prior resources rather than accumulating listeners',()=>{
  const f=setup();const old=f.observers[0];
  vm.runInNewContext(`(function(){${source}\n})()`,f.context);
  assert.equal(old.disconnected,true);
  assert.equal(f.observers.length,2);
  assert.equal(Object.keys(f.field.listeners).length,2);
  f.state.dispose();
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
