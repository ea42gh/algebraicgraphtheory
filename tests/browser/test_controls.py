"""Real controls, keyboard and accessibility checks; run with --ui."""
import json
import math
import re
from pathlib import Path
import pytest
from axe_playwright_python.sync_playwright import Axe
from playwright.sync_api import expect

pytestmark = pytest.mark.ui
TABS = ["General", "Signal", "Camera", "Nodes", "Edges", "Dense"]
MIN_FOCUS_OUTLINE_WIDTH = 2

def _assert_preexisting_caller_frame(packet, count_field):
    """Accept only a caller queued before cleanup and delivered once after its separate barrier."""
    assert packet['caller_pending_at_cleanup'] is True, 'Caller frame was not pending before cleanup'
    assert packet[count_field] == 1, 'Pre-existing caller frame did not survive cleanup'



@pytest.mark.parametrize("tab", TABS)
def test_tab_has_no_wcag_a_aa_violations(viewer, tab, request):
    """Every requested tab and dimension is audited after native selection and panel association are established."""
    _audit_tab_accessibility(viewer,tab,request.node.nodeid)


def _audit_tab_accessibility(viewer,tab_name,test_id):
    """Audit native controls; atomic rename commits the completed success ledger."""
    from hashlib import sha256
    from tempfile import NamedTemporaryFile
    folder=Path('build/browser-accessibility');folder.mkdir(parents=True,exist_ok=True)
    name=sha256(test_id.encode()).hexdigest()[:16]
    ledger=folder/f'focus-{name}.json'
    ledger.unlink(missing_ok=True)
    tab(viewer,tab_name)
    header=viewer.get_by_role('tab',name=tab_name,exact=True)
    header_id=header.get_attribute('id');panel_id=header.get_attribute('aria-controls')
    assert header_id and panel_id,'Requested tab must identify its associated panel'
    visible=viewer.get_by_role('tabpanel').filter(visible=True)
    expect(visible).to_have_count(1)
    expect(visible).to_have_attribute('id',panel_id)
    expect(visible).to_have_attribute('aria-labelledby',header_id)
    panel=viewer.get_by_role('tabpanel',name=tab_name,exact=True)
    expect(panel).to_have_attribute('id',panel_id)
    result = Axe().run(viewer, options={"runOnly": {"type": "tag", "values": ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]}})
    (folder / f"axe-{name}.json").write_text(json.dumps(result.response, indent=2), encoding="utf-8")
    assert result.violations_count == 0, result.generate_report()
    (folder / f"panel-{name}.json").write_text(json.dumps(dict(
        requested_tab=tab_name,selected=header.get_attribute('aria-selected'),
        header_id=header_id,controls=header.get_attribute('aria-controls'),
        panel_id=panel.get_attribute('id'),labelledby=panel.get_attribute('aria-labelledby'))),encoding='utf-8')


    critical = panel.locator('input:visible:not([type=hidden]):not([aria-hidden=true]):not(:disabled), select:visible:not(:disabled), textarea:visible:not(:disabled), button:visible:not(:disabled):not(.bk-spin-btn), [role=slider]:visible:not([aria-disabled=true])')
    total = critical.count()
    assert total > 0, f'No controls audited in {tab_name}'
    critical.evaluate_all("es => es.forEach((e,i)=>e.dataset.gvTestFocus=String(i))")
    # Audit one native document traversal. Application controls after the viewer
    # must not consume a fixed allowance intended for the viewer's own inputs.
    candidates = viewer.locator('input, select, textarea, button, a[href], summary, [tabindex]').count()
    reached = set()
    observations = []
    first = None
    try:
        for step in range(candidates + 2):
            viewer.keyboard.press('Tab')
            if first is None:
                first = viewer.evaluate_handle("""() => {let e=document.activeElement;
                  while(e?.shadowRoot?.activeElement) e=e.shadowRoot.activeElement;
                  return e;}""")
            state = viewer.evaluate("""first => {let e=document.activeElement;
              while(e?.shadowRoot?.activeElement) e=e.shadowRoot.activeElement;
              const value=e?.dataset?.gvTestFocus??null;
              const style=value===null?null:getComputedStyle(e),width=style?parseFloat(style.outlineWidth):NaN;
              return {value,repeated:e===first,element_id:e?.id||null,outline_style:style?.outlineStyle??null,
                outline_width:Number.isFinite(width)?width:null,rendered:value!==null&&e.getClientRects().length>0};}""", first)
            value = state['value']
            if value is not None:
                index=int(value)
                assert (state['rendered'] and state['outline_style'] not in ('none','hidden')
                        and state['outline_width'] is not None and math.isfinite(state['outline_width'])
                        and state['outline_width']>=MIN_FOCUS_OUTLINE_WIDTH), f'Insufficient focus outline in {tab_name} control {index}: {state}'
                observations.append(dict(index=index,element_id=state['element_id'],outline_style=state['outline_style'],
                                         outline_width=state['outline_width'],rendered=state['rendered']))
                reached.add(index)
            if len(reached) == total or (step and state['repeated']):
                break
    finally:
        if first is not None:
            first.dispose()
    assert reached == set(range(total)), f'Keyboard missed controls in {tab_name}: {set(range(total)) - reached}'
    report=dict(requested_tab=tab_name,header_id=header_id,panel_id=panel_id,minimum_width=MIN_FOCUS_OUTLINE_WIDTH,
                control_count=total,reached=sorted(reached),observations=observations)
    temporary=None
    try:
        with NamedTemporaryFile(mode='w',encoding='utf-8',dir=folder,prefix=f'focus-{name}-',suffix='.tmp',delete=False) as output:
            temporary=Path(output.name)
            json.dump(report,output,indent=2,allow_nan=False)
        # A successful rename commits publication; a later provider error still
        # propagates, without rolling back that completed native evidence.
        temporary.replace(ledger)
    finally:
        if temporary is not None:temporary.unlink(missing_ok=True)
    return report


def test_tabs_support_arrow_home_end_and_visible_keyboard_focus(viewer):
    """The tab list is keyboard reachable and follows the ARIA roving-tabindex pattern."""
    general = viewer.get_by_role("tab", name="General", exact=True)
    for _ in range(12):
        viewer.keyboard.press("Tab")
        if general.evaluate("e => e.getRootNode().activeElement === e"):
            break
    expect(general).to_be_focused()
    general.press("ArrowRight")
    expect(viewer.get_by_role("tab", name="Signal", exact=True)).to_be_focused()
    expect(viewer.get_by_role("tab", name="Signal", exact=True)).to_have_attribute("aria-selected", "true")
    viewer.keyboard.press("End")
    expect(viewer.get_by_role("tab", name="Dense", exact=True)).to_be_focused()
    viewer.keyboard.press("Home")
    expect(general).to_be_focused()
    assert general.evaluate("e => {const s=getComputedStyle(e); return s.outlineStyle !== 'none' && parseFloat(s.outlineWidth)>=2;}")



def diagnostics(page):
    return json.loads(page.locator('[data-viewer-state]').text_content())


def plot(page):
    return page.locator('.js-plotly-plot:visible')


def layers(page, layer):
    return plot(page).evaluate("(p, layer) => JSON.parse(JSON.stringify(p.data.filter(t => t.meta?.alg_graphs?.layer === layer), (_key, value) => ArrayBuffer.isView(value) ? Array.from(value) : value))", layer)



_PLOT = """
const find = root => {
  for (const p of root.querySelectorAll('.js-plotly-plot')) if(p.getClientRects().length) return p;
  for (const node of root.querySelectorAll('*')) if(node.shadowRoot) {const p=find(node.shadowRoot);if(p) return p;}
  return null;
};
const p = find(document);
"""


def wait_plot(page, predicate, arg=None):
    page.wait_for_function("arg => {" + _PLOT + "return p && (" + predicate + ")(p, arg);}", arg=arg)


def wait_state(page, key, value):
    page.wait_for_function("([key, value]) => { const walk = root => {const e=root.querySelector('[data-viewer-state]'); if(e) return JSON.stringify(JSON.parse(e.textContent)[key])===JSON.stringify(value); return [...root.querySelectorAll('*')].some(n=>n.shadowRoot && walk(n.shadowRoot));}; return walk(document);}", arg=[key, value])


_PAGE_STYLES_READY = r"""() => {
  const documents=window.Bokeh?.documents;
  if(!documents?.length||!documents.every(doc=>doc.is_idle))return false;
  const roots=[document];
  while(roots.length){
    const root=roots.pop();
    for(const link of root.querySelectorAll('link[rel~="stylesheet"]')){
      if(!link.disabled&&matchMedia(link.media||'all').matches&&link.sheet===null)return false;
    }
    for(const element of root.querySelectorAll('*'))if(element.shadowRoot)roots.push(element.shadowRoot);
  }
  return true;
}"""


def tab(page, name):
    # Plot visibility precedes asynchronous Panel CSS and is not input readiness.
    getattr(page,'page',page).wait_for_function(_PAGE_STYLES_READY,timeout=5000)
    page.get_by_role('tab', name=name, exact=True).click()
    expect(page.get_by_role('tab', name=name, exact=True)).to_have_attribute('aria-selected', 'true')


def number(page, label, value):
    field = page.get_by_label(label, exact=True)
    field.fill(str(value))
    field.press('Tab')
    return field


def test_keyboard_numeric_and_checkbox_controls_change_actual_node_trace_once(viewer):
    """Keyboard commits and Space update the production owner and rendered markers."""
    tab(viewer, 'Nodes')
    before = diagnostics(viewer)['publications']
    field = number(viewer, 'Node size', 21)
    wait_state(viewer, 'node_size', 21)
    assert diagnostics(viewer)['publications'] == before + 1
    plot(viewer).evaluate("p => {if (!Array.from(p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').marker.size).every(v=>v===21)) throw Error('Rendered sizes differ');}")
    show = viewer.get_by_label('Show nodes', exact=True)
    show.focus(); show.press('Space')
    wait_state(viewer, 'show_nodes', False)
    assert layers(viewer, 'nodes')[0]['marker']['opacity'] == 0
    assert all(value == 0 for value in layers(viewer, 'nodes')[0]['marker']['size'])
    show.press('Space')
    wait_state(viewer, 'show_nodes', True)
    expect(show).to_be_focused()


def test_edge_width_and_arrow_controls_preserve_exact_styles(viewer):
    """Edges controls affect actual line widths and dimension-appropriate arrows."""
    tab(viewer, 'Edges')
    number(viewer, 'Edge width', 4)
    wait_state(viewer, 'edge_width', 4)
    assert all(t['line']['width'] == 4 for t in layers(viewer, 'edges') if t.get('mode') == 'lines')
    arrows = viewer.get_by_label('Show arrows', exact=True)
    arrows.focus(); arrows.press('Space')
    wait_state(viewer, 'show_arrows', True)
    if diagnostics(viewer)['dimension'] == 3:
        assert layers(viewer, 'arrows_3d')
    else:
        assert plot(viewer).evaluate("p => p.layout.annotations?.length > 0")


def test_dense_stride_keyboard_commit_changes_rendered_edge_count(viewer):
    """Throttled Dense inputs commit via the browser, then one owner publishes exact decimation."""
    tab(viewer, 'Dense')
    viewer.get_by_label('Dense graph mode', exact=True).check()
    wait_state(viewer, 'dense_graph_mode', True)
    before = diagnostics(viewer)['publications']
    number(viewer, 'Dense graph edge stride', 2)
    wait_state(viewer, 'dense_graph_edge_stride', 2)
    assert diagnostics(viewer)['publications'] == before + 1
    assert plot(viewer).evaluate("p => p.data.filter(t=>t.meta?.alg_graphs?.layer==='edges').reduce((n,t)=>n+Array.from(t.x).filter(Number.isFinite).length/2,0)") == 2


def test_signal_visibility_bars_and_truthful_numeric_legend(viewer, request):
    """Literal bars expose no spurious scale while the independent numeric node legend keeps units."""
    tab(viewer, 'Signal')
    viewer.get_by_label('Node signal vertical bars', exact=True).check()
    expect(viewer.get_by_label('Node signal vertical bars', exact=True)).to_be_checked()
    plot(viewer).evaluate("p => new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))")
    wait_plot(viewer, "p => p.data.filter(t=>t.meta?.alg_graphs?.layer==='gui_signal').length===1")
    bars = layers(viewer, 'gui_signal')
    assert all(not t.get('marker', {}).get('showscale', False) for t in bars)
    assert layers(viewer, 'nodes')[0]['marker']['colorbar']['title']['text'] == 'Node signal (V)'
    expect(viewer.get_by_text('Node signal (V)', exact=True)).to_be_visible()
    folder = Path('build/browser-proof'); folder.mkdir(parents=True, exist_ok=True)
    plot(viewer).screenshot(path=str(folder / f"legend-{diagnostics(viewer)['dimension']}d.png"))
    viewer.get_by_label('Show signal', exact=True).uncheck()
    wait_state(viewer, 'show_signal', False)
    assert layers(viewer, 'gui_signal') == []
    viewer.get_by_label('Show signal', exact=True).check()
    wait_state(viewer, 'show_signal', True)
    assert len(layers(viewer, 'gui_signal')) == 1


def test_settings_download_upload_and_persistent_error_recovery(viewer, tmp_path):
    """A keyboard download and real file upload round-trip settings, with a named persistent failure."""
    tab(viewer, 'Nodes'); number(viewer, 'Node size', 23)
    wait_state(viewer, 'node_size', 23)
    tab(viewer, 'General')
    button = viewer.get_by_role('button', name='Save Setting', exact=True)
    button.focus()
    with viewer.expect_download() as download:
        button.press('Enter')
    destination = tmp_path / 'settings.json'
    download.value.save_as(destination)
    settings = json.loads(destination.read_text(encoding='utf-8'))
    assert settings['vis']['node_size'] == 23 and settings['schema_version'] == 2
    tab(viewer, 'Nodes'); number(viewer, 'Node size', 31)
    wait_state(viewer, 'node_size', 31)
    tab(viewer, 'General')
    upload = viewer.get_by_label('Load settings', exact=True)
    upload.set_input_files(destination)
    wait_state(viewer, 'node_size', 23)
    before = diagnostics(viewer)['publications']
    upload.focus()
    upload.set_input_files({'name':'invalid.json', 'mimeType':'application/json', 'buffer':b'{"schema_version": 99}'})
    error = viewer.locator('[data-gv-error]')
    expect(error).to_be_visible()
    expect(error).to_contain_text('schema_version')
    expect(upload).to_have_attribute('aria-invalid', 'true')
    expect(upload).to_be_focused()
    assert diagnostics(viewer)['publications'] == before
    upload.set_input_files(destination)
    expect(error).to_have_count(0)
    expect(upload).not_to_have_attribute('aria-invalid', 'true')
    assert diagnostics(viewer)['node_size'] == 23


def test_validation_field_is_announced_and_last_figure_survives(viewer):
    """Invalid renderer signal color names the input, retains traces, and recovers on a valid commit."""
    tab(viewer, 'Signal')
    before = diagnostics(viewer)['publications']
    field = viewer.get_by_label('Signal node color', exact=True)
    field.fill('not-a-color'); field.press('Tab')
    expect(viewer.get_by_text('Signal node color (invalid)', exact=True)).to_be_visible()
    expect(field).to_have_attribute('aria-invalid', 'true')
    field.fill("'not-a-color'"); field.press('Tab')
    error = viewer.locator('[data-gv-error]')
    expect(error).to_be_visible()
    expect(error).to_contain_text('signal_node_color')
    expect(field).to_have_attribute('aria-invalid', 'true')
    assert diagnostics(viewer)['publications'] == before
    assert layers(viewer, 'signal_nodes')
    field.fill("'red'"); field.press('Tab')
    expect(error).to_have_count(0)
    assert diagnostics(viewer)['publications'] == before + 1


def test_general_dimension_switch_updates_geometry_and_camera_availability(viewer):
    """Dimension switches update real traces and preserve reachable named camera controls."""
    dimension = diagnostics(viewer)['dimension']
    target = 3 if dimension == 2 else 2
    viewer.get_by_role('button', name=f'Switch to {target}D', exact=True).press('Enter')
    wait_state(viewer, 'dimension', target)
    assert layers(viewer, 'nodes')[0]['type'] == ('scatter3d' if target == 3 else 'scatter')
    tab(viewer, 'Camera')
    camera = viewer.get_by_label('Camera r', exact=True)
    expect(camera).to_have_attribute('aria-disabled', 'false' if target == 3 else 'true')
    viewer.get_by_role('button', name=f'Switch to {dimension}D', exact=True).press('Enter')
    wait_state(viewer, 'dimension', dimension)


def camera(page):
    return plot(page).evaluate('p => p._fullLayout.scene._scene.getCamera()')


def coordinates(value):
    return [value[part][axis] for part in ('eye','center','up') for axis in ('x','y','z')]


def test_first_drag_survives_style_edit_and_keyboard_camera_restore(viewer):
    """A real pointer drag before any edit survives publication, then keyboard camera controls restore it."""
    if diagnostics(viewer)['dimension'] != 3:
        viewer.get_by_role('button', name='Switch to 3D', exact=True).click()
        wait_state(viewer, 'dimension', 3)
    wait_plot(viewer, "p => !!p._fullLayout.scene?._scene?.getCamera")
    wait_plot(viewer, "p => {const a=p._fullLayout.scene._scene.getCamera(), b=p.layout.scene.camera;return ['eye','center'].every(k=>['x','y','z'].every(j=>Math.abs(a[k][j]-b[k][j])<1e-6));}")
    initial = camera(viewer)
    bounds = plot(viewer).locator('canvas').first.evaluate("""canvas => new Promise((resolve, reject) => {
      let previous=null, stable=0; const deadline=performance.now()+5000;
      const sample=()=>{const r=canvas.getBoundingClientRect();
        const box={x:r.x,y:r.y,width:r.width,height:r.height};const signature=JSON.stringify(box);
        stable=r.width>0 && r.height>0 && signature===previous ? stable+1 : 0;previous=signature;
        if(stable>=3)resolve(box);
        else if(performance.now()>deadline)reject(Error('Interaction canvas did not settle'));
        else requestAnimationFrame(sample);
      };requestAnimationFrame(sample);
    })""")
    x, y = bounds['x'] + bounds['width'] * .45, bounds['y'] + bounds['height'] * .5
    viewer.mouse.move(x, y); viewer.mouse.down()
    viewer.mouse.move(x + 70, y - 45, steps=8); viewer.mouse.up()
    wait_plot(viewer, "(p, before) => {const a=p._fullLayout.scene._scene.getCamera(); return ['eye','center','up'].some(k=>['x','y','z'].some(j=>Math.abs(a[k][j]-before[k][j])>1e-5));}", initial)
    dragged = plot(viewer).evaluate("""p => new Promise((resolve, reject) => {
      let previous=null, stable=0; const deadline=performance.now()+5000;
      const sample=()=>{const current=p._fullLayout.scene._scene.getCamera();
        const signature=JSON.stringify(current);
        stable=signature===previous ? stable+1 : 0; previous=signature;
        if(stable>=3) resolve(current);
        else if(performance.now()>deadline) reject(Error('Camera did not settle'));
        else requestAnimationFrame(sample);
      }; requestAnimationFrame(sample);
    })""")
    tab(viewer, 'Nodes'); number(viewer, 'Node size', 19)
    wait_state(viewer, 'node_size', 19)
    assert coordinates(camera(viewer)) == pytest.approx(coordinates(dragged), abs=1e-6)
    tab(viewer, 'Camera')
    viewer.get_by_role('button', name='SAVE', exact=True).press('Enter')
    expect(viewer.get_by_role('button', name='SAVED', exact=True)).to_be_visible()
    radius = viewer.get_by_label('Camera r', exact=True)
    radius.press('ArrowRight')
    wait_plot(viewer, "(p, before) => {const a=p._fullLayout.scene._scene.getCamera(); return ['eye','center','up'].some(k=>['x','y','z'].some(j=>Math.abs(a[k][j]-before[k][j])>1e-5));}", dragged)
    viewer.get_by_role('button', name='RESTORE', exact=True).press('Enter')
    wait_plot(viewer, "(p, before) => {const a=p._fullLayout.scene._scene.getCamera(); return ['eye','center','up'].every(k=>['x','y','z'].every(j=>Math.abs(a[k][j]-before[k][j])<1e-6));}", dragged)
    assert coordinates(camera(viewer)) == pytest.approx(coordinates(dragged), abs=1e-6)


@pytest.mark.parametrize('label,value,path', [
    ('Opacity', .45, ['marker','opacity']),
    ('Outline width', 2.5, ['marker','line','width']),
    ('Text size', 18, ['textfont','size']),
])
def test_numeric_style_fields_commit_once_to_rendered_properties(viewer, label, value, path):
    """Numeric style editors commit through one owner and affect actual Plotly properties."""
    tab(viewer, 'Nodes')
    before = diagnostics(viewer)['publications']
    number(viewer, label, value)
    wait_state(viewer, 'publications', before + 1)
    wait_plot(viewer, "(p, args) => {let t=p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes');for(const key of args[0])t=t?.[key];return t===args[1];}", [path,value])
    assert diagnostics(viewer)['publications'] == before + 1


def test_keyboard_layout_palette_and_symbol_selects_change_actual_display(viewer):
    """Native keyboard selects preserve explicit node order, raw values and legend units."""
    before = layers(viewer, 'nodes')[0]['x']
    layout = viewer.get_by_label('Layout', exact=True)
    layout.focus(); layout.press('c'); layout.press('Enter')
    wait_state(viewer, 'layout', 'circular_layout')
    wait_plot(viewer, "(p, before)=>JSON.stringify(Array.from(p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').x))!==JSON.stringify(before)", before)
    assert layers(viewer, 'nodes')[0]['customdata'] == [0,1,2]
    tab(viewer, 'Signal')
    original = layers(viewer, 'nodes')[0]['marker']
    palette = viewer.get_by_label('Node signal palette preset', exact=True)
    palette.focus(); palette.press('h'); palette.press('Enter')
    wait_state(viewer, 'node_signal_cmap', 'hot')
    wait_plot(viewer, "(p, before)=>JSON.stringify(p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').marker.colorscale)!==JSON.stringify(before)", original['colorscale'])
    current = layers(viewer, 'nodes')[0]['marker']
    assert current['color'] == original['color']
    assert current['colorbar']['title']['text'] == 'Node signal (V)'
    tab(viewer, 'Nodes')
    symbol = viewer.get_by_label('Node symbol', exact=True)
    symbol.focus(); symbol.press('d'); symbol.press('Enter')
    wait_plot(viewer, "p=>p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').marker.symbol==='diamond'")


def test_plotly_modebar_download_is_keyboard_operable(viewer, tmp_path):
    """Plotly's icon action has a name, focus and Enter handling with a real PNG download."""
    import re
    button = viewer.get_by_role('button', name=re.compile('Download plot as a png', re.I))
    button.focus()
    with viewer.expect_download() as downloaded:
        button.press('Enter')
    destination = tmp_path / 'graph.png'
    downloaded.value.save_as(destination)
    assert destination.read_bytes().startswith(b'\x89PNG\r\n\x1a\n')



def test_browser_benchmark_memory_pass_closes_hooks_and_records_separate_domains(tmp_path):
    """The shipped driver must collect real browser heap/DOM data and dispose each measured view."""
    import subprocess
    import sys
    root = Path(__file__).resolve().parents[2]
    output = root / "build/browser/memory-smoke.json"
    subprocess.run([sys.executable, str(root / "scripts/benchmark_viewer_browser.py"),
        "--nodes", "12", "--styles", "2", "--samples", "2", "--memory-cycles", "2",
        "--output", str(output)], cwd=root, check=True, timeout=180)
    report = json.loads(output.read_text())
    assert report["browser_errors"] == []
    assert len(report["timings"]) == len(report["memory"]) == 2
    for run in report["timings"]:
        assert len(run["browser"]["operations"]["edit"]["samples"]) == 2
    for run in report["memory"]:
        assert len(run["cycles"]) == 2
        for row in run["cycles"]:
            assert row["closed"] and not row["instrumentation_attached"]
            assert row["visible_canvases"] == 0
            assert row["after"]["heap"]["usedSize"] > 0
            assert row["after"]["dom"]["documents"] > 0
            assert row["after"]["gpu_memory_bytes"] is None



def test_base_style_assignment_routes_survive_signal_recovery_and_settings_roundtrip(viewer, tmp_path):
    """The shared base-style setter preserves actual node/edge updates after an error and JSON reload."""
    tab(viewer, 'Signal')
    field = viewer.get_by_label('Signal node color', exact=True)
    field.fill("'not-a-color'"); field.press('Tab')
    expect(viewer.locator('[data-gv-error]')).to_be_visible()
    field.fill("'red'"); field.press('Tab')
    expect(viewer.locator('[data-gv-error]')).to_have_count(0)
    tab(viewer, 'Nodes')
    before = diagnostics(viewer)['publications']
    number(viewer, 'Opacity', .4)
    wait_state(viewer, 'publications', before + 1)
    assert layers(viewer, 'nodes')[0]['marker']['opacity'] == .4
    tab(viewer, 'Edges')
    number(viewer, 'Edge opacity', .35)
    wait_state(viewer, 'publications', before + 2)
    assert all(t['opacity'] == .35 for t in layers(viewer, 'edges'))
    tab(viewer, 'General')
    with viewer.expect_download() as downloaded:
        viewer.get_by_role('button', name='Save Setting', exact=True).press('Enter')
    destination = tmp_path / 'release-settings.json'
    downloaded.value.save_as(destination)
    payload = json.loads(destination.read_text())
    assert payload['vis']['node_opacity'] == .4 and payload['vis']['edge_opacity'] == .35
    viewer.get_by_label('Load settings', exact=True).set_input_files(destination)
    wait_state(viewer, 'publications', before + 3)
    assert layers(viewer, 'nodes')[0]['marker']['opacity'] == .4
    assert all(t['opacity'] == .35 for t in layers(viewer, 'edges'))


def test_allow_signal_checkbox_restores_base_styles(viewer):
    """The real GUI gate survives unrelated rebuilds and restores the retained signal."""
    tab(viewer, 'Signal')
    gate = viewer.get_by_label('Allow signal', exact=True)
    gate.uncheck()
    wait_plot(viewer, "p => p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes')?.marker.color === 'rgb(173,216,230)'")
    tab(viewer, 'General')
    viewer.get_by_role('button', name='Switch to 3D' if diagnostics(viewer)['dimension']==2 else 'Switch to 2D', exact=True).click()
    wait_plot(viewer, "p => p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes')?.marker.color === 'rgb(173,216,230)'")
    tab(viewer, 'Signal')
    gate.check()
    wait_plot(viewer, "p => typeof p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes')?.marker.color !== 'string'")


def test_extreme_numeric_colors_upload_and_recovery(viewer):
    """Finite extremes preserve raw marker values and sampled edge colors in the browser."""
    tab(viewer, 'General')
    settings = {'schema_version':1, 'vis':{'node_color':[-1e308,0.,1e308],
        'edge_color':[-1e308,0.,1e308], 'node_color_mode':'numeric', 'edge_color_mode':'numeric',
        'node_clim':None, 'node_cmap':[[0,'black'],[1,'white']], 'edge_cmap':[[0,'black'],[1,'white']]}}
    viewer.get_by_label('Load settings', exact=True).set_input_files({'name':'extremes.json',
        'mimeType':'application/json','buffer':json.dumps(settings).encode()})
    wait_plot(viewer, "p => p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes')?.meta?.raw_color_values?.[2]===1e308")
    assert layers(viewer, 'nodes')[0]['marker']['color'] == [0., .5, 1.]
    assert layers(viewer, 'nodes')[0]['meta']['raw_color_values'] == [-1e308, 0., 1e308]
    assert {t['line']['color'].replace(' ', '') for t in layers(viewer, 'edges')} == {'rgb(0,0,0)','rgb(127,127,127)','rgb(255,255,255)'}
    if diagnostics(viewer)['dimension']==2:
        colors = plot(viewer).locator('.scatterlayer .trace .point').evaluate_all('es => es.map(e=>getComputedStyle(e).fill)')
        assert 'rgb(0, 0, 0)' in colors and 'rgb(255, 255, 255)' in colors


def test_viewer_controls_leave_host_throttling_unchanged(viewer):
    """Construction leaves the host default intact while numeric commits still publish once."""
    assert diagnostics(viewer)['global_throttled'] is False
    tab(viewer, 'Nodes')
    before = diagnostics(viewer)['publications']
    number(viewer, 'Node size', 24)
    wait_state(viewer, 'node_size', 24)
    assert diagnostics(viewer)['publications'] == before + 1
    assert diagnostics(viewer)['global_throttled'] is False


@pytest.mark.parametrize('field,label', [('node_opacity','Opacity'),('node_line_width','Outline width'),
    ('node_textfont.size','Text size'),('node_textfont.family','Font family')])
def test_backend_error_identity_matches_aliased_control(viewer, viewer_url, field, label):
    """Seeded backend alerts target actual owned inputs despite different visible labels."""
    dimension=diagnostics(viewer)['dimension']
    viewer.goto(f'{viewer_url}?dimension={dimension}&error_field={field}')
    plot(viewer).wait_for()
    tab(viewer,'Nodes')
    control=viewer.get_by_label(label,exact=True)
    expect(control).to_have_attribute('aria-invalid','true')
    expect(control).to_have_attribute('aria-description', 'Invalid input: Rejected test value for ' + field)
    expect(viewer.get_by_label('Node size',exact=True)).not_to_have_attribute('aria-invalid','true')
    number(viewer,'Node size',22)
    wait_state(viewer,'node_size',22)
    expect(control).not_to_have_attribute('aria-invalid','true')
    assert control.get_attribute('aria-description') is None


@pytest.mark.parametrize('layer,tab_name', [('node', 'Nodes'), ('edge', 'Edges')])
def test_custom_palette_settings_reselection_keeps_typed_values(viewer, layer, tab_name):
    """R18: upload then named/custom selection renders without invalid palette strings."""
    tab(viewer, 'General')
    settings = {'schema_version': 1, 'vis': {}}
    palette = [[0., 'black'], [.5, 'red'], [1., 'white']]
    settings['vis'][layer + '_cmap'] = palette
    settings['vis'][layer + '_color'] = [0., 1., 2.]
    settings['vis'][layer + '_color_mode'] = 'numeric'
    viewer.get_by_label('Load settings', exact=True).set_input_files(
        {'name': 'custom.json', 'mimeType': 'application/json', 'buffer': json.dumps(settings).encode()})
    if layer == 'node':
        wait_plot(viewer, "p => Array.isArray(p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').marker.colorscale)")
    tab(viewer, tab_name)
    select = viewer.get_by_label(layer.title() + ' cmap', exact=True)
    expect(select.locator('option:checked')).to_have_text('Custom palette')
    select.select_option(label='hot')
    select.select_option(label='Custom palette')
    expect(viewer.locator('[data-gv-error]')).to_have_count(0)
    if layer == 'node':
        wait_plot(viewer, "p => p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').marker.colorscale?.some(stop=>stop[1].replaceAll(' ','')==='rgb(255,0,0)')")
    else:
        wait_plot(viewer, "p => p.data.filter(t=>t.meta?.alg_graphs?.layer==='edges').some(t=>t.line?.color?.replaceAll(' ','')==='rgb(255,0,0)')")


def test_save_restore_after_rejected_late_camera_event(viewer):
    """R19: seeded late transport cannot defeat real SAVE/RESTORE controls."""
    viewer.get_by_role('button', name='Command camera then reject stale event', exact=True).click()
    wait_state(viewer, 'dimension', 3)
    tab(viewer, 'Camera')
    wait_plot(viewer, "p => Math.abs(Math.hypot(...Object.values(p._fullLayout.scene._scene.getCamera().eye))-4)<1e-6")
    viewer.get_by_role('button', name='SAVE', exact=True).click()
    expect(viewer.get_by_role('button', name='SAVED', exact=True)).to_be_visible()
    viewer.get_by_label('Camera r', exact=True).press('ArrowRight')
    wait_plot(viewer, "p => Math.abs(Math.hypot(...Object.values(p._fullLayout.scene._scene.getCamera().eye))-4)>1e-3")
    viewer.get_by_role('button', name='RESTORE', exact=True).click()
    wait_plot(viewer, "p => Math.abs(Math.hypot(...Object.values(p._fullLayout.scene._scene.getCamera().eye))-4)<1e-6")


_CAMERA_DIAGNOSTICS = Path(__file__).with_name('camera_diagnostics.js').read_text(encoding='utf-8')


def _diagnostic_error_text(error):
    """Bound failure evidence without letting foreign string conversion replace its cause."""
    try:
        try:
            message = str(error)
        except BaseException:
            message = f'Unprintable {type(error).__name__}'
        message = str.__str__(message)
        marker = '...[truncated]'
        return message if len(message) <= 1024 else message[:1024-len(marker)] + marker
    except BaseException:
        return 'Unprintable diagnostic error'


def _camera_snapshot(viewer, witness, test_id):
    """Best-effort cross-process observations; capture times differ and presence is not completion."""
    packet = dict(test=test_id, capture_errors=[])
    try:
        packet['frontend'] = witness.evaluate('state => state.snapshot()')
    except BaseException as error:
        packet['capture_errors'].append('frontend: ' + _diagnostic_error_text(error))
    try:
        previous = diagnostics(viewer).get('camera_capture', 0)
        viewer.get_by_role('button', name='Capture camera diagnostics', exact=True).click(timeout=2000)
        expect(viewer.locator('[data-viewer-state]')).to_contain_text(f'"camera_capture": {previous + 1}', timeout=2000)
        packet['backend'] = diagnostics(viewer)
        packet['backend_received_at'] = viewer.evaluate('performance.now()')
    except BaseException as error:
        packet['capture_errors'].append('backend: ' + _diagnostic_error_text(error))
    return packet


from contextlib import contextmanager


@contextmanager
def _camera_failure_evidence(viewer, test_id, *, defer_release):
    """Preserve the original failure while disposing only owned diagnostic observers."""
    from hashlib import sha256
    witness = viewer.evaluate_handle(_CAMERA_DIAGNOSTICS)
    completed = {'listeners': False, 'handle': False}
    def release():
        if not completed['listeners']:
            if not viewer.is_closed():
                witness.evaluate('state => state.dispose()')
            completed['listeners'] = True
        if not completed['handle']:
            witness.dispose()
            completed['handle'] = True
    # The test owner retains unfinished stages, including failed attachment.
    defer_release(release)
    primary = None
    packet = None
    try:
        witness.evaluate('state => state.attach()')
        yield witness
    except BaseException as error:
        primary = error
        packet = _camera_snapshot(viewer, witness, test_id)
        packet['failure'] = dict(type=type(error).__name__, message=_diagnostic_error_text(error))
        raise
    finally:
        cleanup_errors = []
        try:
            release()
        except BaseException as error:
            cleanup_errors.append(error)
        if primary is None and cleanup_errors:
            raise BaseExceptionGroup('Camera diagnostic cleanup failed', cleanup_errors)
        if packet is not None:
            packet['capture_errors'].extend('cleanup: ' + _diagnostic_error_text(error) for error in cleanup_errors)
            try:
                folder = Path('build/browser-proof')
                folder.mkdir(parents=True, exist_ok=True)
                name = sha256(test_id.encode()).hexdigest()[:16]
                (folder / f'camera-failure-{name}.json').write_text(json.dumps(packet, indent=2, allow_nan=False), encoding='utf-8')
            except BaseException as error:
                try:
                    print('Camera evidence could not be saved:', _diagnostic_error_text(error))
                except BaseException:
                    pass  # Failed fallback logging must preserve the primary failure.


def test_explicit_camera_command_survives_following_style_publication(viewer, request):
    """R150: acknowledged radius 4 plus two rapid steps reaches 4.2 and survives a following style publication."""
    with _camera_failure_evidence(viewer, request.node.nodeid, defer_release=request.addfinalizer) as witness:
        viewer.get_by_role('button', name='Command camera then reject stale event', exact=True).click()
        wait_state(viewer, 'dimension', 3)
        tab(viewer, 'Camera')
        radius = viewer.get_by_label('Camera r', exact=True)
        witness.evaluate('state => state.attach()')
        wait_plot(viewer, "p => Math.abs(Math.hypot(...Object.values(p._fullLayout.scene._scene.getCamera().eye))-4)<1e-6")
        viewer.wait_for_function("e => Math.abs(Number(e.getAttribute('aria-valuenow'))-4)<1e-6",arg=radius.element_handle())
        radius.press('ArrowRight'); radius.press('ArrowRight')
        expected = 4.2
        wait_plot(viewer, "(p,r) => Math.abs(Math.hypot(...Object.values(p._fullLayout.scene._scene.getCamera().eye))-r)<1e-6", expected)
        viewer.wait_for_function("e => Math.abs(Number(e.getAttribute('aria-valuenow'))-4.2)<1e-6",arg=radius.element_handle())
        tab(viewer, 'Nodes'); number(viewer, 'Node size', 24)
        wait_state(viewer, 'node_size', 24)
        wait_plot(viewer, "(p,r) => Math.abs(Math.hypot(...Object.values(p._fullLayout.scene._scene.getCamera().eye))-r)<1e-6", expected)

def test_public_param_camera_actions_reach_native_display(viewer):
    """R21: application-triggered public actions agree with visible camera controls."""
    viewer.get_by_role('button', name='Command camera then reject stale event', exact=True).click()
    wait_state(viewer, 'dimension', 3)
    tab(viewer, 'Camera')
    viewer.get_by_role('button', name='Param SAVE', exact=True).click()
    expect(viewer.get_by_role('button', name='SAVED', exact=True)).to_be_visible()
    viewer.get_by_label('Camera r', exact=True).press('ArrowRight')
    wait_plot(viewer, "p => Math.abs(Math.hypot(...Object.values(p._fullLayout.scene._scene.getCamera().eye))-4)>1e-3")
    viewer.get_by_role('button', name='Param RESTORE', exact=True).click()
    wait_plot(viewer, "p => Math.abs(Math.hypot(...Object.values(p._fullLayout.scene._scene.getCamera().eye))-4)<1e-6")


def test_keyboard_accessibility_survives_public_row_composition(viewer):
    """R22: append/replace/remove retain the actual viewer's keyboard service."""
    for action, text in [('Append', 'Application legend'), ('Replace', 'Replacement legend'), ('Remove', None)]:
        viewer.get_by_role('button', name=action + ' application legend', exact=True).press('Enter')
        if text:
            expect(viewer.get_by_text(text, exact=True)).to_be_visible()
        else:
            expect(viewer.get_by_text('Replacement legend', exact=True)).to_have_count(0)
        general = viewer.get_by_role('tab', name='General', exact=True)
        general.click(); general.focus(); general.press('ArrowRight')
        expect(viewer.get_by_role('tab', name='Signal', exact=True)).to_have_attribute('aria-selected', 'true')
        expect(viewer.get_by_role('tab', name='Signal', exact=True)).to_be_focused()
    field = viewer.get_by_label('Signal node color', exact=True)
    field.fill("'invalid-color'"); field.press('Tab')
    expect(viewer.locator('[data-gv-error]')).to_be_visible()
    expect(field).to_have_attribute('aria-invalid', 'true')
    field.fill("'red'"); field.press('Tab')
    expect(field).not_to_have_attribute('aria-invalid', 'true')


def test_wide_signal_rejection_preserves_display_and_control_recovery(viewer):
    """R23: real backend wide-float failure keeps traces and allows the next edit."""
    before = diagnostics(viewer)['publications']
    previous = layers(viewer, 'nodes')
    viewer.get_by_role('button', name='Reject wide signal', exact=True).press('Enter')
    expect(viewer.locator('[data-gv-error]')).to_contain_text('finite real')
    assert diagnostics(viewer)['publications'] == before
    assert layers(viewer, 'nodes') == previous
    tab(viewer, 'Nodes'); number(viewer, 'Node size', 25)
    wait_state(viewer, 'node_size', 25)
    expect(viewer.locator('[data-gv-error]')).to_have_count(0)
    assert all(value == 25 for value in layers(viewer, 'nodes')[0]['marker']['size'])


@pytest.mark.parametrize('field,label', [('color','Text color'), ('size','Text size'), ('family','Font family')])
def test_real_deferred_font_error_targets_owned_control_and_recovers(viewer, field, label):
    """R24: real batched Plotly rejection provides provenance to the mounted input."""
    tab(viewer, 'Nodes')
    before = diagnostics(viewer)['publications']
    viewer.get_by_role('button', name='Batch invalid font ' + field, exact=True).press('Enter')
    expect(viewer.locator('[data-font-validation]')).to_contain_text('node_textfont.' + field)
    reported=json.loads(viewer.locator('[data-font-validation]').text_content())
    assert reported == {'error_type':'_FontValidationError','field':'node_textfont.'+field}
    alert = viewer.locator('[data-gv-error]')
    expect(alert).to_have_attribute('data-gv-field', 'node_textfont.' + field)
    control = viewer.get_by_label(label, exact=True).first
    expect(control).to_have_attribute('aria-invalid', 'true')
    expect(control).to_have_attribute('aria-description', re.compile('node_textfont'))
    assert diagnostics(viewer)['publications'] == before
    if field == 'color':
        control.fill('#ff0000'); control.press('Tab')
    elif field == 'size':
        number(viewer, label, 18)
    else:
        control.select_option(label='Helvetica')
    expect(alert).to_have_count(0)
    expect(control).not_to_have_attribute('aria-invalid', 'true')


def test_host_disabled_notifications_keep_inline_validation_functional(viewer, viewer_url):
    """R25: a host can disable notifications while real errors remain accessible."""
    dimension = diagnostics(viewer)['dimension']
    viewer.goto(f'{viewer_url}?dimension={dimension}&notifications=0')
    plot(viewer).wait_for()
    assert diagnostics(viewer)['global_notifications'] is False
    tab(viewer, 'Signal')
    field = viewer.get_by_label('Signal node color', exact=True)
    field.fill("'invalid-color'"); field.press('Tab')
    expect(viewer.locator('[data-gv-error]')).to_be_visible()
    expect(field).to_have_attribute('aria-invalid', 'true')
    assert diagnostics(viewer)['global_notifications'] is False
    field.fill("'red'"); field.press('Tab')
    expect(viewer.locator('[data-gv-error]')).to_have_count(0)
    assert diagnostics(viewer)['global_notifications'] is False


def test_save_captures_real_drag_immediately_after_explicit_command(viewer):
    """R26: a fresh pointer intent survives SAVE/RESTORE and style publication."""
    if diagnostics(viewer)['dimension']!=3:
        viewer.get_by_role('button',name='Switch to 3D',exact=True).click()
        wait_state(viewer,'dimension',3)
    tab(viewer,'Camera')
    # Start with a real keyboard command, then drag immediately.
    plot(viewer).locator('canvas').first.wait_for()
    radius=_increment_camera_radius(viewer)
    before=camera(viewer)
    bounds=plot(viewer).locator('canvas').first.bounding_box()
    x,y=bounds['x']+bounds['width']*.45,bounds['y']+bounds['height']*.5
    viewer.mouse.move(x,y);viewer.mouse.down()
    viewer.mouse.move(x+60,y-35,steps=3);viewer.mouse.up()
    wait_plot(viewer, "(p,b) => ['x','y','z'].some(k=>Math.abs(p._fullLayout.scene._scene.getCamera().eye[k]-b.eye[k])>1e-4)",before)
    dragged=plot(viewer).evaluate("""p=>new Promise(resolve=>{let previous=null,stable=0;const f=()=>{const c=p._fullLayout.scene._scene.getCamera(),s=JSON.stringify(c);stable=s===previous?stable+1:0;previous=s;if(stable>=3)resolve(c);else requestAnimationFrame(f)};requestAnimationFrame(f)})""")
    _wait_accepted_camera(viewer,dragged)
    viewer.get_by_role('button',name='SAVE',exact=True).click()
    expect(viewer.get_by_role('button',name='SAVED',exact=True)).to_be_visible()
    radius.press('ArrowRight')
    wait_plot(viewer, "(p,b) => ['x','y','z'].some(k=>Math.abs(p._fullLayout.scene._scene.getCamera().eye[k]-b.eye[k])>1e-4)",dragged)
    viewer.get_by_role('button',name='RESTORE',exact=True).click()
    wait_plot(viewer, "(p,b) => ['eye','center','up'].every(k=>['x','y','z'].every(j=>Math.abs(p._fullLayout.scene._scene.getCamera()[k][j]-b[k][j])<1e-6))",dragged)
    tab(viewer,'Nodes');number(viewer,'Node size',19);wait_state(viewer,'node_size',19)
    assert coordinates(camera(viewer)) == pytest.approx(coordinates(dragged),abs=1e-6)


@pytest.mark.parametrize('dimension',[2,3])
def test_standalone_composed_close_preserves_host_content(page,viewer_url,dimension):
    """R27: parent edits keep the pane service and close removes its plot/toolbar."""
    page.goto(f'{viewer_url}?standalone=1&dimension={dimension}')
    plot(page).wait_for()
    page.get_by_role('button',name='Append renderer legend',exact=True).click()
    expect(page.get_by_text('Renderer application legend',exact=True)).to_be_visible()
    page.get_by_role('button',name='Replace renderer legend',exact=True).click()
    expect(page.get_by_text('Replacement renderer legend',exact=True)).to_be_visible()
    page.get_by_role('button',name='Remove renderer legend',exact=True).click()
    expect(page.get_by_text('Replacement renderer legend',exact=True)).to_have_count(0)
    page.get_by_role('button',name='Append renderer legend',exact=True).click()
    page.get_by_role('button',name='Publish renderer edit',exact=True).click()
    wait_plot(page,"p => Array.from(p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').marker.size).every(v=>v===24)")
    page.get_by_role('button',name='Close renderer',exact=True).click()
    expect(plot(page)).to_have_count(0)
    page.get_by_role('button',name='Close renderer',exact=True).click()
    expect(page.get_by_text('Renderer application legend',exact=True)).to_be_visible()


@pytest.mark.parametrize('dimension',[2,3])
def test_closed_mutable_styles_do_not_pollute_fresh_browser_view(page,viewer_url,dimension):
    """R28: public dictionaries on a closed renderer cannot restyle a later view."""
    page.goto(f'{viewer_url}?standalone=1&dimension={dimension}')
    plot(page).wait_for()
    page.get_by_role('button',name='Recreate after closed edits',exact=True).click()
    wait_plot(page,"p => Array.from(p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').marker.size).every(v=>v===26)")
    assert layers(page,'nodes')[0]['textfont']['size']==14
    page.get_by_role('button',name='Publish renderer edit',exact=True).click()
    wait_plot(page,"p => Array.from(p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').marker.size).every(v=>v===24)")


def test_public_styles_display_canonical_values_before_next_keyboard_edit(viewer):
    """R29: actual controls follow public edits and increment from the new scalar."""
    viewer.get_by_role('button',name='Apply public renderer styles',exact=True).press('Enter')
    wait_state(viewer,'node_size',24)
    tab(viewer,'Nodes')
    expect(viewer.get_by_label('Node size',exact=True)).to_have_value('24.00')
    expect(viewer.get_by_label('Text size',exact=True)).to_have_value('24.00')
    expect(viewer.get_by_label('Font family',exact=True)).to_have_value('Verdana')
    viewer.get_by_role('button',name='Increase Node size',exact=True).click()
    wait_state(viewer,'node_size',24.01)
    assert layers(viewer,'nodes')[0]['marker']['size']==[24.01]*3


def test_mixed_styles_remain_truthful_until_explicit_uniform_edit(viewer):
    """R29: mixed data is retained until numeric input or a uniform-color action."""
    tab(viewer,'Signal');viewer.get_by_label('Allow signal',exact=True).uncheck()
    viewer.get_by_role('button',name='Apply mixed renderer styles',exact=True).press('Enter')
    tab(viewer,'Nodes')
    field=viewer.get_by_label('Node size',exact=True)
    expect(field).to_have_value('')
    expect(field).to_have_attribute('placeholder','Multiple values (enter a uniform value)')
    expect(viewer.get_by_label('Node color',exact=True)).to_be_disabled()
    expect(viewer.get_by_label('Text size',exact=True)).to_have_value('')
    expect(viewer.get_by_label('Font family',exact=True).locator('option:checked')).to_have_text('Multiple values')
    viewer.get_by_role('button',name='Use uniform text color',exact=True).click()
    wait_plot(viewer, "p => typeof p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').textfont.color==='string'")
    assert layers(viewer,'nodes')[0]['textfont']['size']==[12.,14.,16.]
    number(viewer,'Node size',26);wait_state(viewer,'node_size',26)
    viewer.get_by_role('button',name='Use uniform node color',exact=True).click()
    expect(viewer.get_by_label('Node color',exact=True)).to_be_enabled()
    wait_plot(viewer,"p => typeof p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').marker.color==='string'")


def test_wider_numpy_settings_download_and_upload_roundtrip(viewer):
    """R30: shared conversions feed actual downloads/uploads and preserve the rendered source."""
    viewer.get_by_role('button',name='Prepare wider NumPy settings',exact=True).press('Enter')
    wait_plot(viewer,"p => Array.from(p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').marker.size).join(',')==='12,14,16'")
    tab(viewer,'General')
    with viewer.expect_download() as downloaded:
        viewer.get_by_role('button',name='Save Setting',exact=True).click()
    payload=json.loads(downloaded.value.path().read_text(encoding='utf-8'))
    assert payload['vis']['node_clim']==[-3.,3.]
    assert payload['vis']['node_size']==[12.,14.,16.]
    tab(viewer,'Nodes');number(viewer,'Node size',18);wait_state(viewer,'node_size',18)
    tab(viewer,'General')
    viewer.get_by_label('Load settings',exact=True).set_input_files({'name':'wide.json','mimeType':'application/json','buffer':json.dumps(payload).encode()})
    wait_plot(viewer,"p => Array.from(p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').marker.size).join(',')==='12,14,16'")
    tab(viewer,'Nodes');expect(viewer.get_by_label('Node size',exact=True)).to_have_value('')


def test_arrow_overflow_upload_retains_display_and_recovers(viewer):
    """R31: actual rendering failure keeps the last plot and valid upload restores arrows."""
    tab(viewer,'General')
    before=diagnostics(viewer)['publications']
    settings={'vis':{'show_arrows':True,'arrow_params':{'head_size':1e308},'arrow_scale_factor':200.}}
    upload=viewer.get_by_label('Load settings',exact=True)
    upload.set_input_files({'name':'overflow.json','mimeType':'application/json','buffer':json.dumps(settings).encode()})
    expect(viewer.locator('[data-gv-error]')).to_contain_text('finite')
    assert diagnostics(viewer)['publications']==before
    assert layers(viewer,'nodes')
    settings['vis']['arrow_params']={'head_size':1.5}
    settings['vis']['arrow_scale_factor']=1.
    upload.set_input_files({'name':'valid-arrows.json','mimeType':'application/json','buffer':json.dumps(settings).encode()})
    expect(viewer.locator('[data-gv-error]')).to_have_count(0)
    if diagnostics(viewer)['dimension']==3:
        wait_plot(viewer,"p => p.data.some(t=>t.type==='cone'&&Number.isFinite(t.sizeref))")
    else:
        wait_plot(viewer,"p => p.layout.annotations?.length>0 && p.layout.annotations.every(a=>Number.isFinite(a.arrowsize))")


def test_invalid_camera_norm_upload_preserves_plot_and_normal_controls_recover(viewer):
    """R32: invalid numeric camera candidates reject before adoption; ordinary controls still work."""
    tab(viewer,'General')
    before=diagnostics(viewer)['publications']
    payload={'gui':{'camera_params':{'eye':{'x':1.7e308,'y':1.7e308,'z':1.7e308}}}}
    upload=viewer.get_by_label('Load settings',exact=True)
    upload.set_input_files({'name':'camera-overflow.json','mimeType':'application/json','buffer':json.dumps(payload).encode()})
    expect(viewer.locator('[data-gv-error]')).to_contain_text('finite')
    assert diagnostics(viewer)['publications']==before and layers(viewer,'nodes')
    payload['gui']['camera_params']={'eye':{'x':2.,'y':1.,'z':1.}}
    upload.set_input_files({'name':'camera-valid.json','mimeType':'application/json','buffer':json.dumps(payload).encode()})
    expect(viewer.locator('[data-gv-error]')).to_have_count(0)
    if diagnostics(viewer)['dimension']!=3:
        viewer.get_by_role('button',name='Switch to 3D',exact=True).click();wait_state(viewer,'dimension',3)
    tab(viewer,'Camera')
    wait_plot(viewer,"p => Math.abs(Math.hypot(...Object.values(p._fullLayout.scene._scene.getCamera().eye))-Math.sqrt(6))<1e-6")
    viewer.get_by_role('button',name='SAVE',exact=True).click()
    expect(viewer.get_by_role('button',name='SAVED',exact=True)).to_be_visible()


@pytest.mark.parametrize('mode',['numeric','categorical'])
def test_uniform_edge_action_replaces_data_mode_and_updates_arrows(viewer,mode):
    """R33: actual uniform/picker actions replace interpretation and update both layers once."""
    viewer.get_by_role('button',name='Prepare '+mode+' edge source',exact=True).click()
    wait_state(viewer,'edge_color_mode',mode);tab(viewer,'Edges')
    before=diagnostics(viewer)['publications']
    viewer.get_by_role('button',name='Use uniform edge color',exact=True).click()
    wait_state(viewer,'edge_color_mode','auto')
    expect(viewer.get_by_label('Edge color',exact=True)).to_be_enabled()
    wait_state(viewer,'publications',before+1)
    field=viewer.get_by_label('Edge color',exact=True);field.fill('#ff0000');field.press('Tab')
    wait_plot(viewer,"p=>p.data.filter(t=>t.meta?.alg_graphs?.layer==='edges'&&t.mode==='lines').every(t=>t.line.color==='rgb(255,0,0)')")
    wait_state(viewer,'publications',before+2)
    if diagnostics(viewer)['dimension']==3:
        wait_plot(viewer,"p=>p.data.some(t=>t.type==='cone')&&p.data.filter(t=>t.type==='cone').every(t=>t.colorscale[0][1]==='rgb(255,0,0)')")
    else:
        wait_plot(viewer,"p=>p.layout.annotations?.length>0&&p.layout.annotations.every(a=>a.arrowcolor==='rgb(255,0,0)')")
    expect(viewer.locator('[data-gv-error]')).to_have_count(0)


def _settled_pointer_drag(page):
    canvas=plot(page).locator('canvas').first;canvas.wait_for()
    b=canvas.bounding_box();x,y=b['x']+b['width']*.45,b['y']+b['height']*.5
    page.mouse.move(x,y);page.mouse.down();page.mouse.move(x+60,y-35,steps=4);page.mouse.up()
    return plot(page).evaluate("""p=>new Promise(resolve=>{let previous=null,stable=0;const f=()=>{const c=p._fullLayout.scene._scene.getCamera(),s=JSON.stringify(c);stable=s===previous?stable+1:0;previous=s;if(stable>=5)resolve(c);else requestAnimationFrame(f)};requestAnimationFrame(f)})""")


def _wait_diagnostics(page,predicate,arg=None):
    page.wait_for_function("arg=>{const walk=root=>{const e=root.querySelector('[data-viewer-state]');if(e)return JSON.parse(e.textContent);for(const n of root.querySelectorAll('*')){if(n.shadowRoot){const d=walk(n.shadowRoot);if(d)return d;}}};const d=walk(document);return d&&("+predicate+")(d,arg);}",arg=arg)


def _wait_accepted_camera(page,expected,after=0):
    _wait_diagnostics(page,"(d,[b,after])=>Math.max(0,...Object.values(d.camera_interactions))>after&&['eye','up','center'].every(k=>['x','y','z'].every(j=>Math.abs(d.accepted_camera[k][j]-b[k][j])<1e-6))",[expected,after])


def _increment_camera_radius(page,key='ArrowRight'):
    previous=math.hypot(*camera(page)['eye'].values())
    radius=page.get_by_label('Camera r',exact=True);radius.press(key)
    _wait_diagnostics(page,"(d,r)=>Math.abs(Math.hypot(...Object.values(d.accepted_camera.eye))-r)>1e-4",previous)
    expected=math.hypot(*diagnostics(page)['accepted_camera']['eye'].values())
    wait_plot(page,"(p,r)=>Math.abs(Math.hypot(...Object.values(p._fullLayout.scene._scene.getCamera().eye))-r)<1e-6",expected)
    return radius


def test_dynamic_host_tabs_retain_camera_sequence_save_and_style_history(page,viewer_url):
    """R34: first genuine drag after repeated view recreation retains SAVE authority."""
    page.set_default_timeout(10000)
    page.goto(viewer_url+'?dimension=3&dynamic=1');plot(page).wait_for();tab(page,'Camera')
    dragged=_settled_pointer_drag(page);_wait_accepted_camera(page,dragged)
    ledger=diagnostics(page)['camera_interactions'];assert len(ledger)==1
    source,previous=next(iter(ledger.items()))
    for _ in range(2):
        page.locator('.bk-tab').filter(has_text='Away').click();plot(page).wait_for(state='hidden')
        page.locator('.bk-tab').filter(has_text='Viewer').click();plot(page).wait_for();tab(page,'Camera')
        radius=_increment_camera_radius(page,'ArrowRight' if _==0 else 'ArrowLeft')
        dragged=_settled_pointer_drag(page);_wait_accepted_camera(page,dragged,after=previous)
        assert diagnostics(page)['camera_interactions'][source]>previous
        previous=diagnostics(page)['camera_interactions'][source]
        page.get_by_role('button',name='SAVE',exact=True).click()
        radius.press('ArrowRight')
        wait_plot(page,"(p,b)=>Math.abs(Math.hypot(...Object.values(p._fullLayout.scene._scene.getCamera().eye))-Math.hypot(...Object.values(b.eye)))>1e-4",dragged)
        page.get_by_role('button',name='RESTORE',exact=True).click()
        wait_plot(page,"(p,b)=>['eye','up','center'].every(k=>['x','y','z'].every(j=>Math.abs(p._fullLayout.scene._scene.getCamera()[k][j]-b[k][j])<1e-6))",dragged)
        tab(page,'Nodes');number(page,'Node size',19+_);wait_state(page,'node_size',19+_)
        assert coordinates(camera(page))==pytest.approx(coordinates(dragged),abs=1e-6)


@pytest.mark.parametrize('target',['renderer','gui','other widget'])
def test_linked_projection_observers_update_actual_controls_and_layers(viewer,target):
    """R35: externally linked changes survive owned projection and finish coherently."""
    _assert_linked_projection(viewer, target)


def _assert_linked_projection(viewer, target):
    """Wait for input readiness and assert one linked projection's actual result."""
    viewer.wait_for_function(_PAGE_STYLES_READY,timeout=5000)
    before=diagnostics(viewer);viewer.get_by_role('button',name='Project linked '+target,exact=True).click()
    if target=='renderer':
        wait_state(viewer,'dense_graph_node_size',4.)
        wait_plot(viewer,"p=>Array.from(p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').marker.size).every(v=>v===4)")
    elif target=='gui':
        wait_state(viewer,'dimension',5-before['dimension'])
        expected='scatter3d' if before['dimension']==2 else 'scatter'
        wait_plot(viewer,"(p,t)=>p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').type===t",expected)
    else:
        wait_state(viewer,'edge_width',9.);tab(viewer,'Edges')
        assert float(viewer.get_by_label('Edge width',exact=True).input_value())==9.
        wait_plot(viewer,"p=>p.data.filter(t=>t.meta?.alg_graphs?.layer==='edges'&&t.mode==='lines').every(t=>t.line.width===9)")
    wait_state(viewer,'publications',before['publications']+(3 if target=='renderer' else 2))
    expect(viewer.locator('[data-gv-error]')).to_have_count(0)


@pytest.mark.parametrize('field,label,tab_name',[('node_color','Node color','Nodes'),('edge_color','Edge color','Edges'),('text','Text color','Nodes')])
@pytest.mark.parametrize('source,rgb,opaque',[('hsl(120,100%,50%)','#00ff00',True),('rgba(255,0,0,0.5)','#ff0000',False)])
def test_css_color_controls_preserve_source_until_explicit_replacement(viewer,field,label,tab_name,source,rgb,opaque):
    """R36: actual loaded CSS/alpha inputs show truthful picker state and editable recovery."""
    tab(viewer,'General')
    vis={'node_textfont':{'color':source}} if field=='text' else {field:source}
    viewer.get_by_label('Load settings',exact=True).set_input_files({'name':'css.json','mimeType':'application/json','buffer':json.dumps({'vis':vis}).encode()})
    tab(viewer,tab_name);picker=viewer.get_by_label(label,exact=True)
    expect(picker).to_have_value(rgb)
    if not opaque:
        expect(picker).to_be_disabled()
        layer='text' if field=='text' else field.split('_')[0]
        viewer.get_by_role('button',name='Use uniform '+layer+' color',exact=True).click()
    expect(picker).to_be_enabled();picker.fill('#0000ff');picker.press('Tab')
    if field=='edge_color':
        wait_plot(viewer,"p=>p.data.filter(t=>t.meta?.alg_graphs?.layer==='edges'&&t.mode==='lines').every(t=>t.line.color==='rgb(0,0,255)')")
    elif field=='node_color':
        wait_plot(viewer,"p=>p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').marker.color==='rgb(0,0,255)'")
    else:
        wait_plot(viewer,"p=>p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').textfont.color==='#0000ff'")
    expect(viewer.locator('[data-gv-error]')).to_have_count(0)


@pytest.mark.parametrize('layer',['node','edge'])
def test_scalar_category_requires_uniform_color_action(viewer,layer):
    """R36: CSS-looking scalar categories remain data until the explicit action."""
    tab(viewer,'General')
    vis={layer+'_color':'red',layer+'_color_mode':'categorical'}
    viewer.get_by_label('Load settings',exact=True).set_input_files({'name':'category.json','mimeType':'application/json','buffer':json.dumps({'vis':vis}).encode()})
    tab(viewer,'Nodes' if layer=='node' else 'Edges')
    picker=viewer.get_by_label(layer.title()+' color',exact=True);expect(picker).to_be_disabled()
    viewer.get_by_role('button',name='Use uniform '+layer+' color',exact=True).click()
    expect(picker).to_be_enabled();expect(viewer.locator('[data-gv-error]')).to_have_count(0)



def test_finite_extreme_edge_signal_width_controls_remain_editable(viewer):
    """R37: the actual signal control maps opposite finite extremes into bounded line widths."""
    viewer.get_by_role('button',name='Prepare extreme edge signal',exact=True).click()
    wait_plot(viewer,"p=>JSON.stringify(p.data.filter(t=>t.meta?.alg_graphs?.layer==='edges'&&t.mode==='lines').map(t=>t.line.width).sort((a,b)=>a-b))==='[0.5,3.25,6]'")
    tab(viewer,'Signal');viewer.get_by_label('Edge signal width scale',exact=True).press('End')
    wait_plot(viewer,"p=>JSON.stringify(p.data.filter(t=>t.meta?.alg_graphs?.layer==='edges'&&t.mode==='lines').map(t=>t.line.width).sort((a,b)=>a-b))==='[0.5,60.25,120]'")
    expect(viewer.locator('[data-gv-error]')).to_have_count(0)


@pytest.mark.parametrize('label,valid',[('Reciprocal separation',.2),('Loop scale',1.5)])
def test_geometry_controls_reject_overflow_keep_plot_and_recover(page,viewer_url,label,valid):
    """R38: actual reciprocal/loop controls preserve finite cone directions and failed-edit state."""
    page.goto(viewer_url+'?dimension=3&geometry=1');plot(page).wait_for();tab(page,'Edges')
    page.get_by_label('Show arrows',exact=True).check()
    predicate="p=>p.data.some(t=>t.type==='cone')&&p.data.filter(t=>t.type==='cone').every(t=>t.u.every((u,i)=>Number.isFinite(Math.hypot(u,t.v[i],t.w[i]))&&Math.hypot(u,t.v[i],t.w[i])>0))"
    wait_plot(page,predicate);wait_state(page,'show_arrows',True)
    before=diagnostics(page)['publications'];arrows=layers(page,'arrows_3d')
    field=number(page,label,1e308)
    expect(page.locator('[data-gv-error]')).to_contain_text('geometry must remain finite')
    expect(field).to_have_attribute('aria-invalid','true')
    assert diagnostics(page)['publications']==before and layers(page,'arrows_3d')==arrows
    number(page,label,valid)
    expect(page.locator('[data-gv-error]')).to_have_count(0)
    expect(field).not_to_have_attribute('aria-invalid','true')
    wait_plot(page,predicate);wait_state(page,'publications',before+1)


@pytest.mark.parametrize('throttled',[0,1])
def test_repeated_camera_slider_target_after_restore_is_a_new_commit(page,viewer_url,throttled):
    """Q1: a numeric target already released before RESTORE must commit again."""
    page.set_default_timeout(10000)
    page.goto(viewer_url+f'?dimension=3&throttled={throttled}');plot(page).wait_for();tab(page,'Camera')
    saved=camera(page);page.get_by_role('button',name='SAVE',exact=True).click()
    radius=_increment_camera_radius(page)
    target=math.hypot(*camera(page)['eye'].values())
    page.get_by_role('button',name='RESTORE',exact=True).click()
    wait_plot(page,"(p,c)=>Math.abs(Math.hypot(...Object.values(p._fullLayout.scene._scene.getCamera().eye))-Math.hypot(...Object.values(c.eye)))<1e-6",saved)
    radius.press('ArrowRight')
    wait_plot(page,"(p,r)=>Math.abs(Math.hypot(...Object.values(p._fullLayout.scene._scene.getCamera().eye))-r)<1e-6",target)
    assert diagnostics(page)['global_throttled'] is bool(throttled)


@pytest.mark.parametrize('throttled',[0,1])
def test_pointer_slider_release_repeats_target_without_live_camera_updates(page,viewer_url,throttled):
    """Q1: pointer release, not live movement, commits an identical target after RESTORE."""
    page.set_default_timeout(10000);page.goto(viewer_url+f'?dimension=3&throttled={throttled}')
    plot(page).wait_for();tab(page,'Camera');saved=camera(page)
    page.get_by_role('button',name='SAVE',exact=True).click()
    slider=page.get_by_label('Camera r',exact=True)
    bounds=slider.evaluate("e=>{const r=e.closest('.noUi-target').getBoundingClientRect();return {x:r.x,y:r.y,width:r.width,height:r.height}}")
    def drag():
        handle=slider.bounding_box();page.mouse.move(handle['x']+handle['width']/2,handle['y']+handle['height']/2)
        page.mouse.down();page.mouse.move(bounds['x']+.3*bounds['width'],bounds['y']+bounds['height']/2,steps=4)
        assert coordinates(camera(page))==pytest.approx(coordinates(saved),abs=1e-6)
        page.mouse.up()
    drag();wait_plot(page,"p=>Math.hypot(...Object.values(p._fullLayout.scene._scene.getCamera().eye))>4")
    target=camera(page)
    page.get_by_role('button',name='RESTORE',exact=True).click()
    wait_plot(page,"(p,c)=>['eye','up','center'].every(k=>['x','y','z'].every(j=>Math.abs(p._fullLayout.scene._scene.getCamera()[k][j]-c[k][j])<1e-6))",saved)
    drag();wait_plot(page,"(p,c)=>['eye','up','center'].every(k=>['x','y','z'].every(j=>Math.abs(p._fullLayout.scene._scene.getCamera()[k][j]-c[k][j])<1e-6))",target)


@pytest.mark.parametrize('throttled',[0,1])
def test_rapid_slider_keys_do_not_invalidate_their_own_release_stream(page,viewer_url,throttled):
    """Q1: back-to-back keys retain the final target despite asynchronous command acknowledgements."""
    page.goto(viewer_url+f'?dimension=3&throttled={throttled}');plot(page).wait_for();tab(page,'Camera')
    radius=page.get_by_label('Camera r',exact=True);before=math.hypot(*camera(page)['eye'].values())
    radius.press('ArrowRight');radius.press('ArrowRight');radius.press('ArrowRight')
    wait_plot(page,"(p,r)=>Math.abs(Math.hypot(...Object.values(p._fullLayout.scene._scene.getCamera().eye))-(r+.3))<1e-6",before)


@pytest.mark.parametrize('label',['Camera azimuth','Camera elevation'])
def test_angular_slider_repeated_target_after_restore(page,viewer_url,label):
    """Q1: azimuth/elevation retain the same native release contract as radius."""
    page.goto(viewer_url+'?dimension=3');plot(page).wait_for();tab(page,'Camera');saved=camera(page)
    page.get_by_role('button',name='SAVE',exact=True).click();slider=page.get_by_label(label,exact=True)
    slider.press('ArrowRight')
    wait_plot(page,"(p,c)=>['x','y','z'].some(j=>Math.abs(p._fullLayout.scene._scene.getCamera().eye[j]-c.eye[j])>1e-4)",saved)
    target=camera(page);page.get_by_role('button',name='RESTORE',exact=True).click()
    wait_plot(page,"(p,c)=>['x','y','z'].every(j=>Math.abs(p._fullLayout.scene._scene.getCamera().eye[j]-c.eye[j])<1e-6)",saved)
    slider.press('ArrowRight')
    wait_plot(page,"(p,c)=>['x','y','z'].every(j=>Math.abs(p._fullLayout.scene._scene.getCamera().eye[j]-c.eye[j])<1e-6)",target)



def test_settings_mixed_controls_project_canonically_and_remain_editable(viewer):
    """Q2: one settings upload retains vector/alpha sources and usable uniform edits."""
    payload={'vis':{'node_size':[12.,16.,20.], 'edge_width':[1.,3.,5.],
                    'node_color':'rgba(255,0,0,0.5)',
                    'node_textfont':{'family':'Quality Custom Font','size':17,'color':'blue'}}}
    tab(viewer,'General')
    viewer.get_by_label('Load settings',exact=True).set_input_files(
        {'name':'quality.json','mimeType':'application/json','buffer':json.dumps(payload).encode()})
    wait_plot(viewer,"p=>JSON.stringify(Array.from(p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').marker.size))==='[12,16,20]'")
    wait_state(viewer,'edge_width',[1.,3.,5.])
    tab(viewer,'Nodes')
    expect(viewer.get_by_label('Node size',exact=True)).to_have_value('')
    expect(viewer.get_by_label('Node color',exact=True)).to_be_disabled()
    number(viewer,'Node size',22)
    wait_plot(viewer,"p=>Array.from(p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').marker.size).every(v=>v===22)")
    wait_state(viewer,'node_size',22)
    assert diagnostics(viewer)['edge_width']==[1.,3.,5.]
    tab(viewer,'Edges');expect(viewer.get_by_label('Edge width',exact=True)).to_have_value('')
    number(viewer,'Edge width',7)
    wait_plot(viewer,"p=>p.data.filter(t=>t.meta?.alg_graphs?.layer==='edges'&&t.mode==='lines').every(t=>t.line.width===7)")
    expect(viewer.locator('[data-gv-error]')).to_have_count(0)


@pytest.mark.parametrize('route',['camera','symbol','numeric','display'])
def test_failed_projection_is_visible_once_then_actual_controls_recover(viewer,route):
    """R40: the application sees observer failure, removes it, and real controls still work."""
    viewer.goto(viewer.url+'&projection=1')
    plot(viewer).wait_for();wait_plot(viewer,"p=>p.data?.length>0")
    viewer.get_by_role('button',name='Check failed projection '+route,exact=True).click()
    result=viewer.locator('[data-projection-result]')
    expect(result).to_contain_text('external observer failed')
    report=json.loads(result.inner_text())
    assert report=={'outcome':'external observer failed','calls':1,'scoped':None,'symbol_busy':False}
    if route=='camera':
        if diagnostics(viewer)['dimension']==2:
            viewer.get_by_role('button',name='Switch to 3D',exact=True).click();wait_state(viewer,'dimension',3)
        tab(viewer,'Camera');_increment_camera_radius(viewer)
    elif route=='symbol':
        tab(viewer,'Nodes');viewer.get_by_label('Node symbol',exact=True).select_option('square')
        wait_plot(viewer,"p=>p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').marker.symbol==='square'")
    elif route=='numeric':
        tab(viewer,'Nodes');number(viewer,'Node size',24);wait_state(viewer,'node_size',24)
    else:
        tab(viewer,'General');viewer.get_by_label('Cache edge traces',exact=True).check()
    expect(viewer.locator('[data-gv-error]')).to_have_count(0)



def test_remote_benchmark_records_server_versions_and_preserves_caller_server(tmp_path):
    """R41: the native-client driver can borrow a stack endpoint without owning its lifecycle."""
    import socket,subprocess,sys,time,platform
    root=Path(__file__).resolve().parents[2]
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
    log=(tmp_path/'server.log').open('w',encoding='utf-8')
    process=subprocess.Popen([sys.executable,'-m','panel','serve',str(root/'scripts/viewer_benchmark_app.py'),
        '--address','127.0.0.1','--port',str(port)],cwd=root,stdout=log,stderr=subprocess.STDOUT)
    try:
        deadline=time.monotonic()+40
        while time.monotonic()<deadline:
            if process.poll() is not None:raise RuntimeError('Borrowed server exited')
            try:
                with socket.create_connection(('127.0.0.1',port),timeout=.2):break
            except OSError:time.sleep(.1)
        else:raise TimeoutError('Borrowed server failed to start')
        url=f'http://127.0.0.1:{port}/viewer_benchmark_app'
        output=tmp_path/'remote.json'
        subprocess.run([sys.executable,str(root/'scripts/benchmark_viewer_browser.py'),
            '--server-url',url,'--nodes','12','--styles','2','--samples','2','--memory-cycles','0',
            '--output',str(output)],cwd=root,check=True,timeout=180)
        result=json.loads(output.read_text(encoding='utf-8'))
        assert process.poll() is None
        assert result['server_url']==url and not result['browser_errors']
        for row in result['timings']:
            assert row['browser']['server_environment']['python']==platform.python_version()
            assert row['browser']['workload']['nodes']==12
            assert row['browser']['workload']['dimension']==row['dimension']
    finally:
        process.terminate()
        try:process.wait(timeout=10)
        except subprocess.TimeoutExpired:process.kill();process.wait()
        log.close()


def _button_text_contrast(button):
    return button.evaluate(r"""e => {
      const s=getComputedStyle(e);
      const luminance=color => {
        const channels=color.match(/[\d.]+/g).slice(0,3).map(Number).map(v=>{
          v/=255; return v<=.04045 ? v/12.92 : ((v+.055)/1.055)**2.4;
        });
        return channels[0]*.2126+channels[1]*.7152+channels[2]*.0722;
      };
      const a=luminance(s.color), b=luminance(s.backgroundColor);
      return (Math.max(a,b)+.05)/(Math.min(a,b)+.05);
    }""")


def test_primary_actions_have_sufficient_text_contrast(viewer):
    """Use computed styles: native platform defaults vary across Panel versions."""
    for tab in ("General", "Camera"):
        viewer.get_by_role("tab", name=tab, exact=True).click()
        actions = viewer.locator("button.bk-btn-primary:visible").all()
        assert actions, f"No primary action checked in {tab}"
        for action in actions:
            assert _button_text_contrast(action) >= 4.5


@pytest.mark.parametrize('tab_name,label,layer',[('Nodes','Node color','nodes'),('Nodes','Text color','nodes'),('Edges','Edge color','edges')])
def test_keyboard_color_entry_is_the_complete_accessible_edit_route(viewer,tab_name,label,layer):
    tab(viewer,tab_name)
    picker=viewer.get_by_label(label,exact=True)
    entry=viewer.get_by_label(label+' hex',exact=True)
    expect(picker).to_have_attribute('aria-hidden','true')
    expect(picker).to_have_attribute('tabindex','-1')
    assert entry.get_attribute('aria-hidden') is None
    # Traverse from the actual tab stop; do not programmatically focus the entry.
    viewer.get_by_role('tab',name=tab_name,exact=True).focus()
    candidates = viewer.locator('input, select, textarea, button, a[href], summary, [tabindex]').count()
    for _ in range(candidates + 2):
        viewer.keyboard.press('Tab')
        if entry.evaluate("e=>e.getRootNode().activeElement===e"):
            break
    expect(entry).to_be_focused()
    # Shadow-root styles and keyboard focus presentation can settle after the
    # input itself appears. Await the same required state, then assert it intact.
    expect(entry.and_(viewer.locator(':focus-visible'))).to_be_visible()
    expect(entry).to_have_css('outline-style','solid')
    expect(entry).to_have_css('outline-width',re.compile(r'^(?:[2-9](?:\.\d+)?|[1-9]\d+(?:\.\d+)?)px$'))
    assert entry.evaluate("e=>{const s=getComputedStyle(e);return e.matches(':focus-visible')&&s.outlineStyle==='solid'&&parseFloat(s.outlineWidth)>=2}")
    before=diagnostics(viewer)['publications']
    entry.fill('#ff0000');entry.press('Tab')
    wait_state(viewer,'publications',before+1)
    expect(picker).to_have_value('#ff0000')
    predicate=("p=>p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').textfont.color==='#ff0000'" if label=='Text color' else
               "p=>p.data.filter(t=>t.meta?.alg_graphs?.layer==='edges'&&t.mode==='lines').every(t=>t.line.color==='rgb(255,0,0)')" if layer=='edges' else
               "p=>p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').marker.color==='rgb(255,0,0)'")
    if label=='Node color':
        # Fixture starts with signal colorization; disable it to observe base color.
        tab(viewer,'Signal');viewer.get_by_label('Node signal colorize',exact=True).uncheck()
    wait_plot(viewer,predicate)
    tab(viewer,tab_name)
    entry.fill('not-a-color');entry.press('Tab')
    expect(viewer.locator('[data-gv-error]')).to_be_visible()
    expect(entry).to_have_attribute('aria-invalid','true')
    entry.fill('#0000ff');entry.press('Tab')
    expect(entry).not_to_have_attribute('aria-invalid','true')
    expect(picker).to_have_value('#0000ff')
    expect(viewer.locator('[data-gv-error]')).to_have_count(0)


def test_color_entries_and_palettes_fit_the_control_sidebar(viewer):
    for section, labels in [('Nodes',['Node color hex','Text color hex','Node cmap']),
                             ('Edges',['Edge color hex','Edge cmap'])]:
        tab(viewer,section)
        sidebar=viewer.get_by_role('tablist',name='Viewer controls',exact=True).evaluate(
            "e=>e.getRootNode().host.getBoundingClientRect().toJSON()")
        for label in labels:
            bounds=viewer.get_by_label(label,exact=True).bounding_box()
            assert bounds['x']>=sidebar['x']-1
            assert bounds['x']+bounds['width']<=sidebar['right']+1, label


@pytest.mark.parametrize('height',[180,500])
def test_signal_tab_contains_scroll_and_keeps_lower_controls_reachable(viewer,viewer_url,height):
    """The Signal viewport owns overflow; keyboard/pointer edits survive resize/load."""
    dimension=diagnostics(viewer)['dimension']
    viewer.goto(viewer_url+f'?dimension={dimension}&height={height}')
    plot(viewer).wait_for();tab(viewer,'Signal')
    panel=viewer.get_by_role('tabpanel',name='Signal',exact=True)
    panel.evaluate("e=>e.dataset.gvSignalIdentity='retained'")
    def sidebar():
        return viewer.get_by_role('tablist',name='Viewer controls',exact=True).evaluate(
            "e=>e.getRootNode().host.getBoundingClientRect().toJSON()")
    def bounded():
        expect(panel).to_have_css('overflow-y',re.compile('^(auto|scroll)$'))
        geometry=panel.evaluate("e=>({rect:e.getBoundingClientRect().toJSON(),h:e.clientHeight,total:e.scrollHeight,overflow:getComputedStyle(e).overflowY})")
        bounds=sidebar()
        assert geometry['overflow'] in ('auto','scroll')
        assert 0<geometry['h']<geometry['total']
        assert geometry['rect']['top']>=bounds['top']
        assert geometry['rect']['bottom']<=bounds['bottom']+1
        following=viewer.get_by_role('button',name='Command camera then reject stale event',exact=True).bounding_box()
        assert following['y']>=bounds['bottom']-1
    def reachable(control):
        state=control.evaluate("""e=>{
          const r=e.getBoundingClientRect();let a=e;
          while(a && !['auto','scroll'].includes(getComputedStyle(a).overflowY)) a=a.parentElement??a.getRootNode()?.host;
          if(!a)return false;
          const v=a.getBoundingClientRect(), x=r.x+r.width/2,y=r.y+r.height/2;
          const hit=e.getRootNode().elementFromPoint(x,y);
          return {ok:r.top>=v.top && r.bottom<=v.bottom && r.left>=v.left && r.right<=v.right && (hit===e||e.contains(hit)),rect:r.toJSON(),viewport:v.toJSON(),hit:hit?.tagName,scroll:a.scrollTop};
        }""")
        assert state['ok'],state
    bounded()
    header=viewer.get_by_role('tab',name='Signal',exact=True).bounding_box()
    before_bars=diagnostics(viewer)['publications']
    viewer.get_by_label('Node signal vertical bars',exact=True).check()
    wait_plot(viewer,"p=>p.data.some(t=>t.meta?.alg_graphs?.layer==='gui_signal')")
    wait_state(viewer,'publications',before_bars+1)
    before_scroll=panel.evaluate('e=>e.scrollTop')
    panel.hover(position={'x':panel.bounding_box()['width']-20,'y':60})
    viewer.mouse.wheel(0,1600)
    viewer.wait_for_function('e=>e.scrollTop>=e.scrollHeight-e.clientHeight-1',arg=panel.element_handle())
    assert panel.evaluate('e=>e.scrollTop')>before_scroll
    assert viewer.get_by_role('tab',name='Signal',exact=True).bounding_box()['y']==pytest.approx(header['y'],abs=1)
    assert diagnostics(viewer)['publications']==before_bars+1
    lower=viewer.get_by_label('Signal edge scalefactor',exact=True)
    reachable(lower)
    before=diagnostics(viewer)['publications']
    lower.fill('2.5');lower.press('Tab')
    wait_state(viewer,'signal_edge_scalefactor',2.5);wait_state(viewer,'publications',before+1)
    show=viewer.get_by_label('Show signal',exact=True)
    for _ in range(8):
        if show.evaluate('e=>e.getRootNode().activeElement===e'):break
        viewer.keyboard.press('Tab')
    expect(show).to_be_focused();reachable(show)
    show.press('Space');wait_state(viewer,'show_signal',False)
    wait_plot(viewer,"p=>!p.data.some(t=>t.meta?.alg_graphs?.layer==='gui_signal')")
    # Reverse keyboard traversal must scroll the first control back into view.
    for _ in range(80):
        if viewer.get_by_label('Allow signal',exact=True).evaluate('e=>e.getRootNode().activeElement===e'):break
        viewer.keyboard.press('Shift+Tab')
    first=viewer.get_by_label('Allow signal',exact=True)
    expect(first).to_be_focused();reachable(first)
    tab(viewer,'General')
    save=viewer.get_by_role('button',name='Save Setting',exact=True)
    with viewer.expect_download() as downloaded:save.click()
    saved=Path(downloaded.value.path()).read_bytes()
    viewer.get_by_label('Height',exact=True).press('Home');wait_state(viewer,'height',100)
    tab(viewer,'Signal');bounded()
    expect(panel).to_have_attribute('data-gv-signal-identity','retained')
    show.scroll_into_view_if_needed();reachable(show)
    tab(viewer,'General')
    viewer.get_by_label('Load settings',exact=True).set_input_files({'name':'signal-settings.json','mimeType':'application/json','buffer':saved})
    wait_state(viewer,'height',height)
    tab(viewer,'Signal');bounded()
    expect(panel).to_have_attribute('data-gv-signal-identity','retained')
    lower.scroll_into_view_if_needed();reachable(lower)
    assert float(lower.input_value())==2.5


def test_interrupted_cleanup_reports_failure_and_preserves_surviving_viewer(viewer):
    """R45: failed cleanup releases the victim without breaking a live viewer."""
    viewer.get_by_role('button', name='Mount cleanup victim', exact=True).click()
    expect(viewer.locator('.js-plotly-plot:visible')).to_have_count(2)
    viewer.get_by_role('button', name='Check interrupted cleanup', exact=True).click()
    expect(viewer.get_by_text('Cleanup: application cleanup observer; released=True', exact=True)).to_be_visible()
    expect(viewer.locator('.js-plotly-plot:visible')).to_have_count(1)
    viewer.get_by_role('tab', name='Nodes', exact=True).click()
    expect(viewer.get_by_role('tabpanel', name='Nodes', exact=True)).to_be_visible()


def test_weighted_diameter_reports_exact_public_helper_result(viewer):
    """R46: a live notebook-style control reports the weighted counterexample."""
    viewer.get_by_role('button', name='Check weighted diameter', exact=True).click()
    expect(viewer.get_by_text('Weighted diameter: 20', exact=True)).to_be_visible()


def test_server_driven_tab_changes_update_aria_and_roving_keyboard_focus(viewer):
    """R47: Python activation synchronizes tab semantics on both supported stacks."""
    tabs = viewer.get_by_role('tablist', name='Viewer controls', exact=True).get_by_role('tab')
    for _ in range(2):
        viewer.get_by_role('button', name='Activate Signal from Python', exact=True).click()
        selected = viewer.get_by_role('tab', name='Signal', exact=True)
        expect(selected).to_have_attribute('aria-selected', 'true')
        expect(selected).to_have_attribute('tabindex', '0')
        expect(viewer.get_by_role('tab', name='General', exact=True)).to_have_attribute('aria-selected', 'false')
        expect(viewer.get_by_role('tabpanel', name='Signal', exact=True)).to_be_visible()
        assert tabs.evaluate_all("items=>items.filter(t=>t.tabIndex===0).length") == 1
        selected.focus()
        viewer.keyboard.press('ArrowRight')
        camera = viewer.get_by_role('tab', name='Camera', exact=True)
        expect(camera).to_be_focused()
        expect(camera).to_have_attribute('aria-selected', 'true')
        viewer.get_by_role('button', name='Activate General from Python', exact=True).click()
        general = viewer.get_by_role('tab', name='General', exact=True)
        expect(general).to_have_attribute('aria-selected', 'true')
        expect(general).to_have_attribute('tabindex', '0')
        expect(camera).to_have_attribute('aria-selected', 'false')


@pytest.mark.parametrize('height', [100, 180, 500])
def test_all_tabs_contain_controls_and_focus_without_overlapping_following_content(viewer, viewer_url, height):
    """R48: every viewport contains its last editable control at short heights."""
    dimension = diagnostics(viewer)['dimension']
    viewer.goto(viewer_url + f'?dimension={dimension}&height={height}')
    plot(viewer).wait_for()
    for name in TABS:
        tab(viewer, name)
        panel = viewer.get_by_role('tabpanel', name=name, exact=True)
        sidebar = viewer.get_by_role('tablist', name='Viewer controls', exact=True).evaluate(
            "e=>e.getRootNode().host.getBoundingClientRect().toJSON()")
        bounds = panel.bounding_box()
        assert bounds['y'] + bounds['height'] <= sidebar['bottom'] + 1, name
        assert panel.evaluate("e=>getComputedStyle(e).overflowY") in ('auto', 'scroll')
        following = viewer.get_by_role('button', name='Command camera then reject stale event', exact=True).bounding_box()
        assert bounds['y'] + bounds['height'] <= following['y'] + 1, name
        fields = panel.locator('input:visible:not([disabled]):not([aria-hidden=true]):not([tabindex="-1"]), select:visible:not([disabled]), [role=slider]:visible:not([aria-disabled=true])')
        if fields.count():
            last = fields.last
            last.focus()
            expect(last).to_be_focused()
            rect = last.bounding_box()
            assert rect['y'] >= bounds['y'] - 1, name
            assert rect['y'] + rect['height'] <= bounds['y'] + bounds['height'] + 1, name
    tab(viewer, 'General')
    viewer.get_by_label('Height', exact=True).press('Home')
    wait_state(viewer, 'height', 100)
    for name in TABS:
        tab(viewer, name)
        expect(viewer.get_by_role('tabpanel', name=name, exact=True)).to_have_css('height', '100px')


def test_runtime_palette_registration_replacement_removal_and_live_recovery(viewer):
    """R49: registry changes reach rendered colors while preserving camera and values."""
    is_3d = diagnostics(viewer)['dimension'] == 3
    before_camera = camera(viewer) if is_3d else None
    viewer.get_by_role('button', name='Register runtime palette', exact=True).click()
    expect(viewer.get_by_text('Runtime palette register complete', exact=True)).to_be_visible()
    wait_plot(viewer, "p=>p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').marker.colorscale[0][1]==='rgb(255,0,0)'")
    initial = layers(viewer, 'nodes')[0]
    viewer.get_by_role('button', name='Replace runtime palette', exact=True).click()
    expect(viewer.get_by_text('Runtime palette replace complete', exact=True)).to_be_visible()
    wait_plot(viewer, "p=>p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').marker.colorscale[0][1]==='rgb(0,128,0)'")
    replaced = layers(viewer, 'nodes')[0]
    assert replaced['marker']['color'] == initial['marker']['color']
    assert replaced['uid'] == initial['uid']
    if is_3d:
        assert coordinates(camera(viewer)) == pytest.approx(coordinates(before_camera), abs=1e-6)
    viewer.get_by_role('button', name='Remove runtime palette', exact=True).click()
    expect(viewer.get_by_text('Runtime palette removed; lookup rejected; recovered', exact=True)).to_be_visible()
    wait_plot(viewer, "p=>p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').marker.colorscale[0][1]!=='rgb(0,128,0)'")
    assert layers(viewer, 'nodes')[0]['marker']['color'] == initial['marker']['color']


def test_masked_signal_rejection_and_live_recovery(viewer,viewer_url):
    """R50: reject masked storage, retain the figure and publish valid recovery."""
    dimension = diagnostics(viewer)['dimension']
    viewer.goto(viewer_url+f'?remediation=r50&dimension={dimension}')
    plot(viewer).wait_for()
    viewer.get_by_role('button',name='Check remediation',exact=True).click()
    state = viewer.locator('[data-remediation-state]')
    expect(state).to_contain_text('"rejected_and_preserved": true')
    expect(state).to_contain_text('"recovered": [2.0, 4.0, 6.0]')
    viewer.get_by_role('tab',name='Nodes',exact=True).click()
    expect(viewer.get_by_label('Node size',exact=True)).to_be_visible()


def test_renamed_control_names_match_visible_labels_and_preserve_editing(viewer,viewer_url):
    """R51: live semantic names survive literal validation and recovery."""
    dimension=diagnostics(viewer)['dimension']
    viewer.goto(viewer_url+f'?remediation=r51&dimension={dimension}')
    plot(viewer).wait_for()
    viewer.get_by_role('button',name='Check remediation',exact=True).click()
    viewer.get_by_role('tab',name='Nodes',exact=True).click()
    field=viewer.get_by_label('Radius (mm)',exact=True)
    expect(viewer.get_by_text('Radius (mm)',exact=True)).to_be_visible()
    field.fill('23');field.press('Tab')
    wait_plot(viewer,"p=>{const s=p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').marker.size;return typeof s==='number'?s===23:Array.from(s).length===3&&Array.from(s).every(v=>v===23)}")
    viewer.get_by_role('tab',name='Signal',exact=True).click()
    literal=viewer.get_by_label('Stem tint',exact=True)
    literal.fill('not-a-literal');literal.press('Tab')
    expect(viewer.get_by_text('Stem tint (invalid)',exact=True)).to_be_visible()
    expect(literal).to_have_attribute('aria-invalid','true')
    literal.fill("'red'");literal.press('Tab')
    expect(literal).not_to_have_attribute('aria-invalid','true')
    expect(viewer.get_by_text('Stem tint',exact=True)).to_be_visible()
    viewer.get_by_role('tab',name='General',exact=True).click()
    slider=viewer.get_by_label('Plot height (px)',exact=True)
    slider.press('Home')
    wait_plot(viewer, 'p=>p.layout.height===100')


def test_shortest_path_remediation_uses_consistent_reachable_results(viewer,viewer_url):
    """R52: live helper queries remain stable after unrelated isolates and reversal."""
    dimension=diagnostics(viewer)['dimension']
    viewer.goto(viewer_url+f'?remediation=r52&dimension={dimension}');plot(viewer).wait_for()
    viewer.get_by_role('button',name='Check remediation',exact=True).click()
    state=viewer.locator('[data-remediation-state]')
    expect(state).to_contain_text('"reachable": [0, 1]')
    expect(state).to_contain_text('"unchanged": true')
    expect(state).to_contain_text('"reverse_distance": 2')


def test_diameter_weight_remediation_rejects_nonfinite_cost_and_recovers(viewer,viewer_url):
    """R53: invalid helper data stay rejected while the valid viewer remains usable."""
    dimension=diagnostics(viewer)['dimension']
    viewer.goto(viewer_url+f'?remediation=r53&dimension={dimension}');plot(viewer).wait_for()
    viewer.get_by_role('button',name='Check remediation',exact=True).click()
    state=viewer.locator('[data-remediation-state]')
    expect(state).to_contain_text('"rejected": true')
    expect(state).to_contain_text('"figure_preserved": true')
    expect(state).to_contain_text('"valid_diameter": 4')
    viewer.get_by_role('tab',name='Nodes',exact=True).click()
    expect(viewer.get_by_label('Node size',exact=True)).to_be_visible()


@pytest.mark.parametrize('dynamic',[False,True],ids=['static','dynamic'])
def test_tab_order_enters_active_panel_and_exits_without_header_cycle(viewer,viewer_url,dynamic):
    """R54: native Tab/Shift+Tab follow header, active content, then following content."""
    dimension=diagnostics(viewer)['dimension']
    viewer.goto(viewer_url+f'?dimension={dimension}&dynamic={int(dynamic)}');plot(viewer).wait_for()
    if dynamic:
        viewer.locator('.bk-tab').filter(has_text='Away').click()
        viewer.locator('.bk-tab').filter(has_text='Viewer').click()
        plot(viewer).wait_for()
    selector='input:visible:not([type=hidden]):not(:disabled):not([aria-hidden=true]):not([tabindex="-1"]), select:visible:not(:disabled), textarea:visible:not(:disabled), button:visible:not(:disabled):not(.bk-spin-btn):not([tabindex="-1"]), [role=slider]:visible:not([aria-disabled=true]):not([tabindex="-1"])'
    def panel_focused(panel):
        return panel.evaluate("e=>{let a=document.activeElement;while(a?.shadowRoot?.activeElement)a=a.shadowRoot.activeElement;return a===e}")
    def inside(panel):
        return panel.evaluate("e=>{let a=document.activeElement;while(a?.shadowRoot?.activeElement)a=a.shadowRoot.activeElement;while(a){if(a===e)return true;a=a.parentElement??a.getRootNode()?.host;}return false}")
    for name in TABS:
        header=viewer.get_by_role('tab',name=name,exact=True);header.click()
        panel=viewer.get_by_role('tabpanel',name=name,exact=True);expect(panel).to_be_visible()
        fields=panel.locator(selector)
        # A dynamic panel can become visible before its native children mount.
        expect(fields.first).to_be_visible()
        assert fields.count()>0,name
        header.focus();viewer.keyboard.press('Tab')
        if panel_focused(panel):viewer.keyboard.press('Tab')
        expect(fields.first).to_be_focused()
        viewer.keyboard.press('Shift+Tab')
        if panel_focused(panel):viewer.keyboard.press('Shift+Tab')
        expect(header).to_be_focused()
        viewer.keyboard.press('Tab')
        budget=viewer.locator('input, select, textarea, button, a[href], summary, [tabindex]').count()+2
        visited=[]
        for _ in range(budget):
            if not inside(panel):
                break
            active=viewer.evaluate_handle("()=>{let e=document.activeElement;while(e?.shadowRoot?.activeElement)e=e.shadowRoot.activeElement;return e}")
            assert not any(previous.evaluate('e=>e.getRootNode().activeElement===e') for previous in visited),name
            visited.append(active)
            viewer.keyboard.press('Tab')
        assert visited,name
        assert not inside(panel),name
        expect(header).not_to_be_focused()
        viewer.keyboard.press('Shift+Tab')
        assert visited[-1].evaluate('e=>e.getRootNode().activeElement===e'),name
        for handle in visited:
            handle.dispose()
        bounds=panel.bounding_box();hb=header.bounding_box()
        assert bounds['y']>=hb['y']+hb['height']-1,name


def test_reversed_palette_case_renders_without_losing_values_layers_or_camera(viewer,viewer_url):
    """R55: uppercase provider/name/suffix resolve in the live numeric pipeline."""
    dimension=diagnostics(viewer)['dimension']
    viewer.goto(viewer_url+f'?remediation=r55&dimension={dimension}');plot(viewer).wait_for()
    viewer.get_by_role('button',name='Check remediation',exact=True).click()
    state=viewer.locator('[data-remediation-state]')
    for key in ('uids_preserved','camera_preserved','values_preserved'):
        expect(state).to_contain_text('"'+key+'": true')
    wait_plot(viewer,"p=>{const m=p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').marker;return m.colorscale[0][1]==='rgb(253,231,37)'&&JSON.stringify(Array.from(m.color))==='[0,0.5,1]'}")
    viewer.get_by_role('tab',name='Nodes',exact=True).click()
    field=viewer.get_by_label('Node size',exact=True)
    field.fill('21');field.press('Tab')
    wait_plot(viewer,"p=>{const s=p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').marker.size;return typeof s==='number'?s===21:Array.from(s).every(v=>v===21)}")


def test_shortest_path_cost_arithmetic_rejects_overflow_and_keeps_viewer_usable(viewer,viewer_url):
    """R56: exact integer queries and explicit float rejection reach the live app."""
    dimension=diagnostics(viewer)['dimension']
    viewer.goto(viewer_url+f'?remediation=r56&dimension={dimension}');plot(viewer).wait_for()
    viewer.get_by_role('button',name='Check remediation',exact=True).click()
    state=viewer.locator('[data-remediation-state]')
    expect(state).to_contain_text('"distance": "9223372036854775808"')
    for key in ('exact_integer','overflow_rejected','figure_preserved','caller_cost_preserved'):
        expect(state).to_contain_text('"'+key+'": true')
    viewer.get_by_role('tab',name='Nodes',exact=True).click()
    field=viewer.get_by_label('Node size',exact=True)
    field.fill('22');field.press('Tab')
    wait_plot(viewer,"p=>{const s=p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').marker.size;return typeof s==='number'?s===22:Array.from(s).every(v=>v===22)}")


@pytest.mark.parametrize('dimension',[2,3],ids=['2D','3D'])
def test_session_expiration_releases_owned_resources_and_preserves_caller_resources(page,lifecycle_viewer_url,dimension):
    """R57: actual session destruction releases owners and reports backend failures."""
    import time
    from uuid import uuid4
    token=uuid4().hex
    errors=[];page.on('pageerror',lambda error:errors.append(str(error)))
    page.goto(lifecycle_viewer_url+f'?remediation=r57&dimension={dimension}&cleanup_audit={token}')
    expect(page.locator('.js-plotly-plot:visible')).to_have_count(3)
    page.get_by_role('button',name='Check remediation',exact=True).click()
    state=page.locator('[data-remediation-state]')
    expect(state).to_contain_text('"owners": 3')
    session_key=json.loads(state.inner_text())['session_key']
    path=Path(__file__).resolve().parents[2]/'build'/'browser-lifecycle'/(token+'.'+session_key+'.json')
    caller=path.with_suffix('.caller.json')
    assert not path.exists(),'The connected session was already disposed'
    page.close()
    deadline=time.monotonic()+10
    while time.monotonic()<deadline and not (path.exists() and caller.exists()):
        time.sleep(.02)
    assert path.exists() and caller.exists(),'Session cleanup did not complete'
    assert json.loads(path.read_text(encoding='utf-8'))==dict(closed=True,roots_released=True,owned_palette_removed=True,caller_palette_preserved=True)
    assert json.loads(caller.read_text(encoding='utf-8'))=={'caller_callback_ran':True}
    assert errors==[]


def test_explicit_validation_preserves_status_words_and_clears_owned_names(viewer,viewer_url):
    """R58: labels are independent of real literal errors, type errors and recovery."""
    dimension=diagnostics(viewer)['dimension']
    viewer.goto(viewer_url+f'?remediation=r58&dimension={dimension}');plot(viewer).wait_for()
    viewer.get_by_role('button',name='Check remediation',exact=True).click()
    viewer.get_by_role('tab',name='Nodes',exact=True).click()
    number=viewer.get_by_label('Gain (invalid) channel',exact=True)
    expect(number).not_to_have_attribute('aria-invalid','true')
    number.fill('24');number.press('Tab')
    wait_plot(viewer,"p=>{const s=p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').marker.size;return typeof s==='number'?s===24:Array.from(s).every(v=>v===24)}")
    viewer.get_by_role('tab',name='Signal',exact=True).click()
    literal=viewer.get_by_label('Motor (invalid)',exact=True)
    expect(literal).not_to_have_attribute('aria-invalid','true')
    literal.fill('not-a-literal');literal.press('Tab')
    expect(literal).to_have_attribute('aria-invalid','true')
    expect(viewer.get_by_text('Motor (invalid) (invalid)',exact=True)).to_be_visible()
    literal.fill("'red'");literal.press('Tab')
    expect(literal).not_to_have_attribute('aria-invalid','true')
    expect(viewer.get_by_text('Motor (invalid)',exact=True)).to_be_visible()
    typed=viewer.get_by_label('Object (invalid)',exact=True)
    typed.fill('5');typed.press('Tab')
    expect(typed).to_have_attribute('aria-invalid','true')
    expect(typed).to_have_attribute('aria-description',re.compile('required type'))
    typed.fill('{}');typed.press('Tab')
    expect(typed).not_to_have_attribute('aria-invalid','true')
    viewer.get_by_role('tab',name='General',exact=True).click()
    expect(viewer.get_by_label('Height',exact=True)).to_be_visible()
    viewer.get_by_role('button',name='Clear review labels',exact=True).click()
    expect(viewer.get_by_label('Height',exact=True)).to_have_count(0)
    expect(viewer.get_by_label('Gain (invalid) channel',exact=True)).to_have_count(0)
    expect(viewer.get_by_label('Motor (invalid)',exact=True)).to_have_count(0)


def test_nested_container_control_retirement_releases_without_unrelated_refresh(viewer,viewer_url):
    """R59: dynamic nested fields edit normally and release after their own removal."""
    dimension=diagnostics(viewer)['dimension']
    viewer.goto(viewer_url+f'?remediation=r59&dimension={dimension}');plot(viewer).wait_for()
    viewer.get_by_role('button',name='Check remediation',exact=True).click()
    expect(viewer.locator('[data-remediation-state]')).to_contain_text('"added": 4')
    viewer.get_by_role('tab',name='Signal',exact=True).click()
    for name in ('FlexBox','GridBox','Accordion','GridSpec'):
        field=viewer.get_by_label('Nested '+name,exact=True)
        expect(field).to_be_visible()
        field.fill('edited');field.press('Tab')
    viewer.get_by_role('button',name='Remove nested controls',exact=True).click()
    expect(viewer.locator('[data-remediation-state]')).to_contain_text('"removed": true')
    for name in ('FlexBox','GridBox','Accordion','GridSpec'):
        expect(viewer.get_by_label('Nested '+name,exact=True)).to_have_count(0)
    viewer.get_by_role('button',name='Check nested collection',exact=True).click()
    state=viewer.locator('[data-remediation-state]')
    expect(state).to_contain_text('"collected": 4')
    expect(state).to_contain_text('"owned_remaining": 0')
    expect(state).to_contain_text('"edits": ["Accordion", "FlexBox", "GridBox", "GridSpec"]')
    viewer.get_by_role('tab',name='Nodes',exact=True).click()
    expect(viewer.get_by_label('Node size',exact=True)).to_be_visible()


@pytest.mark.parametrize('hold_revision',[False,True])
def test_saved_feedback_contrast_survives_keyboard_restore_hover_and_reset(viewer,request,hold_revision):
    """Saved contrast/focus checks follow the acknowledged RESTORE epoch, before the next gesture."""
    with _camera_failure_evidence(viewer,request.node.nodeid,defer_release=request.addfinalizer) as witness:
        try:
            dimension=diagnostics(viewer)['dimension']
            tab(viewer,'Camera')
            save=viewer.get_by_role('button',name='SAVE',exact=True)
            if dimension==2:
                expect(save).to_be_disabled()
                viewer.get_by_role('button',name='Switch to 3D',exact=True).click()
                wait_state(viewer,'dimension',3)
            expect(save).to_be_enabled()
            save.press('Enter')
            saved=viewer.get_by_role('button',name='SAVED',exact=True)
            expect(saved).to_be_focused()
            assert _button_text_contrast(saved)>=4.5
            saved.hover()
            assert _button_text_contrast(saved)>=4.5
            saved.press('Tab')
            restore=viewer.get_by_role('button',name='RESTORE',exact=True)
            expect(restore).to_be_focused()
            if hold_revision:
                witness.evaluate("""state=>{
                  const model=window.Bokeh.documents.flatMap(doc=>[...doc._all_models.values()]).find(m=>m.properties?.commit&&m.properties?.revision);
                  const own=Object.getOwnPropertyDescriptor(model,'revision'),old=model.revision;
                  let released=false;state.gate_checks=0;
                  state.release_revision_gate=()=>{
                    if(released)return;released=true;
                    if(own)Object.defineProperty(model,'revision',own);else delete model.revision;
                  };
                  Object.defineProperty(model,'revision',{configurable:true,get(){return old;}});
                  const ready=state.revision_ready;
                  state.revision_ready=expected=>{
                    state.gate_checks++;if(state.gate_checks>=2)state.release_revision_gate();
                    return ready(expected);
                  };
                }""")
            completed=diagnostics(viewer)['restore_completions']
            restore.press('Enter')
            wait_state(viewer,'restore_completions',completed+1)
            epoch=diagnostics(viewer)['camera_epoch']
            viewer.wait_for_function('(args)=>args.state.revision_ready(args.epoch)',arg=dict(state=witness,epoch=epoch))
            if hold_revision:assert witness.evaluate('state=>state.gate_checks')>=2
            expect(saved).to_be_visible()
            assert _button_text_contrast(saved)>=4.5
            restore.press('Shift+Tab')
            expect(saved).to_be_focused()
            assert saved.evaluate("e=>{const s=getComputedStyle(e);return s.outlineStyle!=='none'&&parseFloat(s.outlineWidth)>=2}")
            viewer.get_by_label('Camera r',exact=True).press('ArrowRight')
            expect(save).to_be_visible()
            assert _button_text_contrast(save)>=4.5

        finally:
            if hold_revision:witness.evaluate('state=>state.release_revision_gate?.()')


_TAB_VIEW = """name => {
 const seen=new Set(),walk=v=>{
  if(!v||seen.has(v))return null;seen.add(v);
  if(v.model?.tabs?.some(t=>t.title===name))return v;
  const children=typeof v.children==='function'?v.children():(v.child_views??v._child_views??[]);
  for(const c of (typeof children.values==='function'?children.values():(Symbol.iterator in Object(children)?children:Object.values(children)))){const found=walk(c);if(found)return found;}
  return null;
 };
 for(const root of Bokeh.index.roots){const found=walk(root);if(found)return found;}
 return null;
}"""

@pytest.mark.parametrize('surface',['controls','host'])
def test_unchanged_tab_headers_preserve_native_pointer_gesture_during_child_update(page,viewer_url,surface):
    """Native child patches between pointer-down/up must not replace the target header."""
    errors=[];page.on('pageerror',lambda error:errors.append(str(error)))
    page.set_default_timeout(10000)
    page.goto(viewer_url+'?dimension=3&dynamic='+str(int(surface=='host')))
    plot(page).wait_for()
    name='Nodes' if surface=='controls' else 'Away'
    target=page.get_by_role('tab',name=name,exact=True) if surface=='controls' else page.locator('.bk-tab').filter(has_text=name)
    bounds=target.bounding_box();page.mouse.move(bounds['x']+bounds['width']/2,bounds['y']+bounds['height']/2)
    page.mouse.down()
    page.evaluate('name=>{const v=('+_TAB_VIEW+')(name);v._update_headers();}',name)
    page.mouse.up()
    if surface=='controls':
        expect(target).to_have_attribute('aria-selected','true')
        expect(page.get_by_label('Node size',exact=True)).to_be_visible()
    else:
        plot(page).wait_for(state='hidden')
        page.locator('.bk-tab').filter(has_text='Viewer').click()
        plot(page).wait_for()
        tab(page,'Nodes');number(page,'Node size',27);wait_state(page,'node_size',27)
    assert errors==[]



def test_hidden_viewer_close_restores_containing_native_tab_hooks(page,viewer_url):
    """The root-owned bridge releases native caller hooks even with no child view."""
    errors=[];page.on('pageerror',lambda error:errors.append(str(error)))
    page.goto(viewer_url+'?dimension=3&dynamic=1&tab_reliability=1');plot(page).wait_for()
    page.evaluate('()=>{window.tabHost=('+_TAB_VIEW+")('Away');window.originalTabHeaders=tabHost._alg_graphs_tab_headers.methods.get('_update_headers').original;}")
    page.locator('.bk-tab').filter(has_text='Away').click();plot(page).wait_for(state='hidden')
    page.get_by_role('button',name='Close main viewer',exact=True).click()
    expect(page.get_by_role('button',name='Close main viewer',exact=True)).to_be_disabled()
    page.wait_for_function('()=>!tabHost._alg_graphs_tab_headers&&tabHost._update_headers===originalTabHeaders')
    page.locator('.bk-tab').filter(has_text='Viewer').click()
    page.locator('.bk-tab').filter(has_text='Away').click()
    expect(page.get_by_text('Away content',exact=True)).to_be_visible()
    assert errors==[]



@pytest.mark.parametrize('dimension',[2,3],ids=['2D','3D'])
def test_repeated_publication_and_dynamic_remount_keep_native_tabs_operable(page,viewer_url,dimension):
    """Rapid real publications/remounts preserve activation, editable values and camera."""
    errors=[];page.on('pageerror',lambda error:errors.append(str(error)))
    page.set_default_timeout(10000)
    page.goto(viewer_url+f'?dimension={dimension}&dynamic=1');plot(page).wait_for()
    tab(page,'Signal');page.get_by_label('Allow signal',exact=True).uncheck()
    before=camera(page) if dimension==3 else None
    for step in range(12):
        page.get_by_role('button',name='Apply mixed renderer styles',exact=True).press('Enter')
        tab(page,'Nodes')
        expect(page.get_by_label('Node size',exact=True)).to_have_value('')
        number(page,'Node size',24+step);wait_state(page,'node_size',24+step)
        page.locator('.bk-tab').filter(has_text='Away').click();plot(page).wait_for(state='hidden')
        page.locator('.bk-tab').filter(has_text='Viewer').click();plot(page).wait_for()
        tab(page,'Nodes')
        assert float(page.get_by_label('Node size',exact=True).input_value())==24+step
        if dimension==3:
            assert coordinates(camera(page))==pytest.approx(coordinates(before),abs=1e-6)
    assert errors==[]



def test_control_header_reordering_waits_for_native_pointer_release(page,viewer_url):
    """Accessibility DOM-order repair must not detach a tab during its native gesture."""
    errors=[];page.on('pageerror',lambda error:errors.append(str(error)))
    page.goto(viewer_url+'?dimension=3');plot(page).wait_for()
    target=page.get_by_role('tab',name='Nodes',exact=True)
    bounds=target.bounding_box();page.mouse.move(bounds['x']+bounds['width']/2,bounds['y']+bounds['height']/2)
    page.mouse.down()
    moved=page.evaluate("""async () => {
      const v=("""+_TAB_VIEW+""")('Nodes'),root=v.shadow_el;
      const top=node=>{while(node.parentNode!==root)node=node.parentNode;return node;};
      const header=top(v.headers_wrapper_el??v.header_el),panel=top(v.child_views[0].el);
      root.insertBefore(panel,header); // Native child insertion, leaving the pressed header attached.
      await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
      return [...root.children].indexOf(header)<[...root.children].indexOf(panel);
    }""")
    page.mouse.up()
    expect(target).to_have_attribute('aria-selected','true')
    assert not moved,'Header normalization detached the pressed header before native release'
    expect(page.get_by_label('Node size',exact=True)).to_be_visible()
    assert errors==[]


def test_shared_host_factory_has_no_viewer_scope_and_survives_owner_close(page,viewer_url,browser_name):
    """R61: hot-mount owners after document-ready; retain B while releasing A."""
    import re
    errors=[];page.on('pageerror',lambda error:errors.append(str(error)))
    page.goto(viewer_url+'?shared_tabs=1')
    expect(page.get_by_text('Away content',exact=True)).to_be_visible()
    page.locator('.bk-tab').filter(has_text=re.compile('^A$')).click();plot(page).wait_for()
    page.evaluate("()=>{window.sharedTabHost=("+_TAB_VIEW+")('Away');}")
    page.wait_for_function('()=>sharedTabHost._alg_graphs_tab_headers?.owners.size===1')
    if browser_name=='chromium':
        cdp=page.context.new_cdp_session(page)
        remote=cdp.send('Runtime.evaluate',{'expression':"sharedTabHost._alg_graphs_tab_headers.methods.get('_update_headers').wrapper",'objectGroup':'binding-scopes'})
        props=cdp.send('Runtime.getProperties',{'objectId':remote['result']['objectId']})
        scopes=next(prop['value']['objectId'] for prop in props['internalProperties'] if prop['name']=='[[Scopes]]')
        chain=cdp.send('Runtime.getProperties',{'objectId':scopes,'ownProperties':True})
        for scope in chain['result']:
            obj=scope.get('value',{}).get('objectId')
            if not obj or scope['value'].get('description')=='Global':continue
            names={prop['name'] for prop in cdp.send('Runtime.getProperties',{'objectId':obj,'ownProperties':True})['result']}
            assert not names.intersection({'view','owner','state','data'}),names
        cdp.send('Runtime.releaseObjectGroup',{'objectGroup':'binding-scopes'});cdp.detach()
    page.locator('.bk-tab').filter(has_text=re.compile('^B$')).click();plot(page).wait_for()
    page.wait_for_function('()=>sharedTabHost._alg_graphs_tab_headers?.owners.size===2')
    page.get_by_role('button',name='Close A',exact=True).click()
    expect(page.get_by_role('button',name='Close A',exact=True)).to_be_disabled()
    page.wait_for_function('()=>sharedTabHost._alg_graphs_tab_headers?.owners.size===1')
    tab(page,'Nodes');number(page,'Node size',29)
    page.locator('.bk-tab').filter(has_text=re.compile('^Away$')).click()
    expect(page.get_by_text('Away content',exact=True)).to_be_visible()
    page.locator('.bk-tab').filter(has_text=re.compile('^B$')).click();plot(page).wait_for()
    tab(page,'Nodes');assert float(page.get_by_label('Node size',exact=True).input_value())==29
    assert errors==[]


def test_last_owner_close_during_native_build_serializes_later_caller_update(page,viewer_url):
    """R62: a gated real build must finish before caller work enters after close."""
    import re
    errors=[];page.on('pageerror',lambda error:errors.append(str(error)))
    page.goto(viewer_url+'?shared_tabs=1')
    expect(page.get_by_text('Away content',exact=True)).to_be_visible()
    page.locator('.bk-tab').filter(has_text=re.compile('^A$')).click();plot(page).wait_for()
    page.evaluate("""()=>{
      const host=("""+_TAB_VIEW+""")('Away');window.retiringHost=host;
      window.retiringOriginal=host._alg_graphs_tab_headers.methods.get('update_children')?.original??host.update_children;
      const build=host.build_child_views;window.buildCounts={entered:0,active:0,max:0};
      host.build_child_views=async function(...args){
        buildCounts.entered++;buildCounts.active++;buildCounts.max=Math.max(buildCounts.max,buildCounts.active);
        try{if(buildCounts.entered===1)await new Promise(resolve=>window.releaseBuild=resolve);return await build.apply(this,args);}
        finally{buildCounts.active--;}
      };
      window.firstBuild=host.update_children();
    }""")
    page.wait_for_function('()=>buildCounts.entered===1')
    page.get_by_role('button',name='Close A',exact=True).click()
    expect(page.get_by_role('button',name='Close A',exact=True)).to_be_disabled()
    entered=page.evaluate("""async()=>{
      window.callerBuild=retiringHost.update_children();
      await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
      return buildCounts.entered;
    }""")
    assert entered==1
    page.evaluate('async()=>{releaseBuild();await Promise.all([firstBuild,callerBuild]);}')
    assert page.evaluate('()=>buildCounts.max')==1
    page.wait_for_function('()=>!retiringHost._alg_graphs_tab_headers&&retiringHost.update_children===retiringOriginal')
    page.locator('.bk-tab').filter(has_text=re.compile('^B$')).click();plot(page).wait_for()
    tab(page,'Nodes');number(page,'Node size',31)
    assert float(page.get_by_label('Node size',exact=True).input_value())==31
    assert errors==[]


def test_registration_observer_failure_rolls_back_and_live_controls_recover(viewer,viewer_url):
    """R63: exercise transactional Bokeh attachment alongside mounted controls."""
    dimension=diagnostics(viewer)['dimension']
    viewer.goto(viewer_url+f'?remediation=r63&dimension={dimension}');plot(viewer).wait_for()
    viewer.get_by_role('button',name='Check remediation',exact=True).click()
    result=viewer.locator('[data-remediation-state]')
    expect(result).to_contain_text('"error": "registration observer"')
    expect(result).to_contain_text('"signals_closed": true')
    expect(result).to_contain_text('"caller_preserved": true')
    tab(viewer,'Nodes');number(viewer,'Node size',28)
    assert float(viewer.get_by_label('Node size',exact=True).input_value())==28


@pytest.mark.parametrize('release',['clear','close'])
def test_caller_semantics_survive_real_refresh_and_release(viewer,viewer_url,release):
    """R64: later native DOM edits become the restoration baseline after refresh."""
    dimension=diagnostics(viewer)['dimension']
    viewer.goto(viewer_url+f'?dimension={dimension}&tab_reliability=1');plot(viewer).wait_for()
    tab(viewer,'Nodes')
    viewer.get_by_label('Node size',exact=True).evaluate("""input=>{
      window.callerSemanticInput=input;
      const seen=new Set(),walk=v=>{
        if(!v||seen.has(v))return null;seen.add(v);
        if(v._state?.reconcile&&v.model.data?.fields?.node_size)return v;
        const c=typeof v.children==='function'?v.children():(v.child_views??v._child_views??[]);
        for(const child of (typeof c.values==='function'?c.values():(Symbol.iterator in Object(c)?c:Object.values(c)))){
          const found=walk(child);if(found)return found;
        }return null;
      };
      for(const root of Bokeh.index.roots){const found=walk(root);if(found){window.callerSemanticService=found;break;}}
      const service=callerSemanticService;
      window.callerSemanticId=service.model.data.fields.node_size[0];
      service.model.data.validation={[callerSemanticId]:'invalid'};
      input.setAttribute('aria-label','Caller custom name');
      input.setAttribute('aria-invalid','false');
      input.setAttribute('aria-description','Caller custom status');
      service.run_script('after_layout');service.run_script('after_layout');
    }""")
    expect(viewer.get_by_label('Node size',exact=True)).to_have_attribute('aria-invalid','true')
    if release=='clear':
        viewer.evaluate("()=>{const s=callerSemanticService;s.model.data.labels={...s.model.data.labels,[callerSemanticId]:''};s.model.data.validation={};}")
        expect(viewer.get_by_label('Caller custom name',exact=True)).to_have_attribute('aria-invalid','false')
    else:
        viewer.get_by_role('button',name='Close main viewer',exact=True).click()
        expect(viewer.get_by_role('button',name='Close main viewer',exact=True)).to_be_disabled()
    assert viewer.evaluate("()=>['aria-label','aria-invalid','aria-description'].map(name=>callerSemanticInput.getAttribute(name))")==['Caller custom name','false','Caller custom status']


def test_disabled_tabs_skip_keyboard_targets_and_track_runtime_changes(viewer):
    """R65: native pointer CSS, enabled-only activation and live repair agree."""
    viewer.evaluate("()=>{window.disabledTabs=("+_TAB_VIEW+")('General');disabledTabs.model.tabs[1].disabled=true;}")
    signal=viewer.get_by_role('tab',name='Signal',exact=True)
    expect(signal).to_have_attribute('aria-disabled','true')
    expect(signal).to_have_class(re.compile('bk-disabled'))
    general=viewer.get_by_role('tab',name='General',exact=True)
    general.focus();general.press('ArrowRight')
    camera_tab=viewer.get_by_role('tab',name='Camera',exact=True)
    expect(camera_tab).to_have_attribute('aria-selected','true');expect(camera_tab).to_be_focused()
    camera_tab.press('ArrowLeft');expect(general).to_have_attribute('aria-selected','true')
    general.press('End');expect(viewer.get_by_role('tab',name='Dense',exact=True)).to_be_focused()
    viewer.get_by_role('tab',name='Dense',exact=True).press('Home');expect(general).to_be_focused()
    viewer.evaluate('()=>{disabledTabs.model.tabs[0].disabled=true;}')
    expect(camera_tab).to_have_attribute('aria-selected','true');expect(camera_tab).to_be_focused()
    viewer.evaluate('()=>{for(const panel of disabledTabs.model.tabs)panel.disabled=true;}')
    expect(viewer.locator('[role=tab][tabindex="0"]')).to_have_count(0)
    active=viewer.evaluate('()=>disabledTabs.model.active')
    camera_tab.focus();camera_tab.press('ArrowRight')
    assert viewer.evaluate('()=>disabledTabs.model.active')==active
    viewer.evaluate('()=>{disabledTabs.model.tabs[3].disabled=false;}')
    nodes=viewer.get_by_role('tab',name='Nodes',exact=True)
    expect(nodes).to_have_attribute('aria-disabled','false')
    expect(nodes).to_have_attribute('aria-selected','true')
    nodes.click();number(viewer,'Node size',30);wait_state(viewer,'node_size',30)
    expect(nodes).to_have_attribute('tabindex','0')


@pytest.mark.parametrize('location',['left','right'])
def test_vertical_tabs_track_location_focus_disabled_targets_and_remount(viewer,viewer_url,location):
    """R66: native orientation, activation, remounts and camera remain consistent."""
    dimension=diagnostics(viewer)['dimension']
    viewer.goto(viewer_url+f'?dimension={dimension}&dynamic=1');plot(viewer).wait_for()
    before=camera(viewer) if dimension==3 else None
    viewer.evaluate("location=>{window.orientedTabs=("+_TAB_VIEW+")('General');orientedTabs.model.tabs_location=location;}",location)
    tablist=viewer.get_by_role('tablist',name='Viewer controls',exact=True)
    expect(tablist).to_have_attribute('aria-orientation','vertical')
    viewer.wait_for_function("location=>orientedTabs.el.classList.contains('bk-'+location)",arg=location)
    general=viewer.get_by_role('tab',name='General',exact=True)
    general.focus();general.press('ArrowDown')
    signal=viewer.get_by_role('tab',name='Signal',exact=True)
    expect(signal).to_have_attribute('aria-selected','true');expect(signal).to_be_focused()
    signal.press('ArrowUp');expect(general).to_be_focused()
    general.press('End');expect(viewer.get_by_role('tab',name='Dense',exact=True)).to_be_focused()
    viewer.get_by_role('tab',name='Dense',exact=True).press('Home');expect(general).to_be_focused()
    viewer.evaluate('()=>{orientedTabs.model.tabs[1].disabled=true;}')
    expect(signal).to_have_attribute('aria-disabled','true')
    general.press('ArrowDown')
    camera_tab=viewer.get_by_role('tab',name='Camera',exact=True)
    expect(camera_tab).to_have_attribute('aria-selected','true');expect(camera_tab).to_be_focused()
    for horizontal in ('above','below'):
        viewer.evaluate('location=>{orientedTabs.model.tabs_location=location;}',horizontal)
        expect(tablist).to_have_attribute('aria-orientation','horizontal')
        viewer.wait_for_function("location=>orientedTabs.el.classList.contains('bk-'+location)",arg=horizontal)
        camera_tab.focus();camera_tab.press('ArrowDown')
        expect(camera_tab).to_have_attribute('aria-selected','true')
        camera_tab.press('ArrowRight')
        nodes=viewer.get_by_role('tab',name='Nodes',exact=True)
        expect(nodes).to_have_attribute('aria-selected','true');expect(nodes).to_be_focused()
        nodes.press('ArrowLeft');expect(camera_tab).to_be_focused()
    viewer.evaluate('location=>{orientedTabs.model.tabs_location=location;}',location)
    expect(tablist).to_have_attribute('aria-orientation','vertical')
    camera_tab.focus();camera_tab.press('ArrowDown')
    number(viewer,'Node size',32);wait_state(viewer,'node_size',32)
    viewer.locator('.bk-tab').filter(has_text='Away').click();plot(viewer).wait_for(state='hidden')
    viewer.locator('.bk-tab').filter(has_text='Viewer').click();plot(viewer).wait_for()
    expect(tablist).to_have_attribute('aria-orientation','vertical')
    viewer.wait_for_function("location=>("+_TAB_VIEW+")('General').el.classList.contains('bk-'+location)",arg=location)
    assert viewer.evaluate("""()=>{const v=("""+_TAB_VIEW+""")('General'),host=v.el.getBoundingClientRect(),header=(v.headers_wrapper_el??v.header_el).getBoundingClientRect();return header.left>=host.left-1&&header.right<=host.right+1;}""")
    tab(viewer,'Nodes');assert float(viewer.get_by_label('Node size',exact=True).input_value())==32
    if dimension==3:assert coordinates(camera(viewer))==pytest.approx(coordinates(before),abs=1e-6)


def test_queued_caller_tab_publication_survives_last_gui_close(page,viewer_url):
    """R67: published caller content must render without a post-close repair request."""
    errors=[];page.on('pageerror',lambda error:errors.append(str(error)))
    page.goto(viewer_url+'?shared_tabs=1')
    expect(page.get_by_text('Away content',exact=True)).to_be_visible()
    page.locator('.bk-tab').filter(has_text=re.compile('^A$')).click();plot(page).wait_for()
    page.evaluate("""()=>{
      window.callerHost=("""+_TAB_VIEW+""")('Away');
      const build=callerHost.build_child_views;window.callerBuilds=0;
      callerHost.build_child_views=async function(...args){
        callerBuilds++;const result=await build.apply(this,args);
        if(callerBuilds===1)await new Promise(resolve=>window.releaseCallerBuild=resolve);
        return result;
      };
      window.enteredCallerBuild=callerHost.update_children();
    }""")
    page.wait_for_function('()=>typeof releaseCallerBuild==="function"')
    page.get_by_role('button',name='Append caller',exact=True).click()
    expect(page.get_by_role('button',name='Append caller',exact=True)).to_be_disabled()
    page.locator('.bk-tab').filter(has_text=re.compile('^Caller$')).click()
    page.wait_for_function("()=>callerHost.model.tabs[3]?.child.text?.includes('Caller added')")
    page.get_by_role('button',name='Close A',exact=True).click()
    expect(page.get_by_role('button',name='Close A',exact=True)).to_be_disabled()
    page.wait_for_function('()=>callerHost._alg_graphs_tab_headers?.disposed===true||!callerHost._alg_graphs_tab_headers')
    page.evaluate('async()=>{releaseCallerBuild();await enteredCallerBuild;}')
    expect(page.get_by_text('Caller added',exact=True)).to_be_visible()
    assert page.evaluate('()=>callerHost.model.active')==3
    assert page.evaluate('()=>callerBuilds')>=2
    page.wait_for_function('()=>!callerHost._alg_graphs_tab_headers')
    page.locator('.bk-tab').filter(has_text=re.compile('^B$')).click();plot(page).wait_for()
    tab(page,'Nodes');number(page,'Node size',29)
    assert float(page.get_by_label('Node size',exact=True).input_value())==29
    assert errors==[]


@pytest.mark.parametrize('mode',['remount','unowned','composed'])
def test_retained_native_hooks_share_queue_across_owner_generations(page,viewer_url,mode):
    """R68: old handles and new native callers must share one real build boundary."""
    errors=[];page.on('pageerror',lambda error:errors.append(str(error)))
    page.goto(viewer_url+'?shared_tabs=1')
    expect(page.get_by_text('Away content',exact=True)).to_be_visible()
    page.locator('.bk-tab').filter(has_text=re.compile('^A$')).click();plot(page).wait_for()
    page.evaluate("""()=>{window.generationHost=("""+_TAB_VIEW+""")('Away');
      window.retainedGenerationUpdate=generationHost.update_children;
      window.expectedGenerationUpdate=generationHost._alg_graphs_tab_headers.methods.get('update_children')?.original??generationHost.update_children;
    }""")
    page.get_by_role('button',name='Close A',exact=True).click()
    expect(page.get_by_role('button',name='Close A',exact=True)).to_be_disabled()
    page.wait_for_function('()=>!generationHost._alg_graphs_tab_headers')
    if mode=='composed':
        page.evaluate("""()=>{window.generationHookCalls=0;generationHost.update_children=function(...args){generationHookCalls++;return retainedGenerationUpdate.apply(this,args);};expectedGenerationUpdate=generationHost.update_children;}""")
    if mode!='unowned':
        page.locator('.bk-tab').filter(has_text=re.compile('^B$')).click();plot(page).wait_for()
        page.wait_for_function('()=>generationHost._alg_graphs_tab_headers?.owners.size===1')
    before_camera=camera(page) if mode!='unowned' else None
    page.evaluate("""mode=>{const build=generationHost.build_child_views;window.generationCounts={entered:0,active:0,max:0};window.generationHookCalls=0;
      generationHost.build_child_views=async function(...args){
        generationCounts.entered++;generationCounts.active++;generationCounts.max=Math.max(generationCounts.max,generationCounts.active);
        try{if(generationCounts.entered===1)await new Promise(resolve=>window.releaseGenerationBuild=resolve);return await build.apply(this,args);}
        finally{generationCounts.active--;}
      };
      window.generationFirst=mode==='unowned'?retainedGenerationUpdate.call(generationHost):generationHost.update_children();
    }""",mode)
    page.wait_for_function('()=>generationCounts.entered===1')
    entered=page.evaluate("""async mode=>{
      window.generationSecond=mode==='unowned'?generationHost.update_children():retainedGenerationUpdate.call(generationHost);
      await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));return generationCounts.entered;
    }""",mode)
    assert entered==1
    page.evaluate('async()=>{releaseGenerationBuild();await Promise.all([generationFirst,generationSecond]);}')
    assert page.evaluate('()=>generationCounts.max')==1
    if mode=='composed':assert page.evaluate('()=>generationHookCalls')==1
    if mode=='unowned':
        page.wait_for_function('()=>generationHost.update_children===expectedGenerationUpdate')
        page.locator('.bk-tab').filter(has_text=re.compile('^B$')).click();plot(page).wait_for()
    tab(page,'Nodes');number(page,'Node size',26)
    assert float(page.get_by_label('Node size',exact=True).input_value())==26
    if before_camera is not None:assert coordinates(camera(page))==pytest.approx(coordinates(before_camera),abs=1e-6)
    page.get_by_role('button',name='Close B',exact=True).click()
    expect(page.get_by_role('button',name='Close B',exact=True)).to_be_disabled()
    page.wait_for_function('()=>!generationHost._alg_graphs_tab_headers&&generationHost.update_children===expectedGenerationUpdate')
    page.locator('.bk-tab').filter(has_text=re.compile('^Away$')).click()
    expect(page.get_by_text('Away content',exact=True)).to_be_visible()
    assert errors==[]


@pytest.mark.parametrize('kind,expected',[('keyboard','KeyboardInterrupt'),('exit','SystemExit')])
def test_cancelled_registration_controls_recover_and_preserve_caller(viewer,viewer_url,kind,expected):
    """R69: cancelled Bokeh acquisition drains ownership before normal editing resumes."""
    dimension=diagnostics(viewer)['dimension']
    viewer.goto(viewer_url+f'?remediation=r69&dimension={dimension}&interrupt={kind}');plot(viewer).wait_for()
    viewer.get_by_role('button',name='Check remediation',exact=True).click()
    result=viewer.locator('[data-remediation-state]')
    expect(result).to_contain_text('"error_type": "'+expected+'"')
    expect(result).to_contain_text('"signals_closed": true')
    expect(result).to_contain_text('"caller_preserved": true')
    tab(viewer,'Nodes');number(viewer,'Node size',28)
    assert float(viewer.get_by_label('Node size',exact=True).input_value())==28


@pytest.mark.parametrize('stage',['source','root'])
def test_reentrant_registration_close_drains_victim_and_preserves_survivor(viewer,viewer_url,stage):
    """R70: close during acquisition removes the mounted victim and its pending root."""
    dimension=diagnostics(viewer)['dimension']
    viewer.goto(viewer_url+f'?remediation=r70&dimension={dimension}&close_stage={stage}')
    expect(viewer.locator('.js-plotly-plot:visible')).to_have_count(2)
    viewer.get_by_role('button',name='Check remediation',exact=True).click()
    result=viewer.locator('[data-remediation-state]')
    expect(result).to_contain_text('closed')
    for key in ('signals_closed','victim_closed','ownership_drained','models_drained','caller_preserved','main_open'):
        expect(result).to_contain_text('"'+key+'": true')
    expect(viewer.locator('.js-plotly-plot:visible')).to_have_count(1)
    tab(viewer,'Nodes');number(viewer,'Node size',27)
    assert float(viewer.get_by_label('Node size',exact=True).input_value())==27


@pytest.mark.parametrize('release',['retire','close'])
@pytest.mark.parametrize('refresh',[False,True])
@pytest.mark.parametrize('edit',['write','remove'])
def test_supplemental_color_attributes_restore_later_caller_state(viewer,viewer_url,release,refresh,edit):
    """R71: native reflected properties and ARIA share compare-before-restore ownership."""
    dimension=diagnostics(viewer)['dimension']
    viewer.goto(viewer_url+f'?dimension={dimension}&tab_reliability=1');plot(viewer).wait_for()
    tab(viewer,'Nodes')
    picker=viewer.get_by_role('tabpanel',name='Nodes',exact=True).locator('input[type=color]').first
    picker.evaluate("""(input,options)=>{
      const views=[],seen=new Set(),walk=v=>{
        if(!v||seen.has(v))return;seen.add(v);views.push(v);
        const c=typeof v.children==='function'?v.children():(v.child_views??v._child_views??[]);
        for(const child of (typeof c.values==='function'?c.values():(Symbol.iterator in Object(c)?c:Object.values(c))))walk(child);
      };Bokeh.index.roots.forEach(walk);
      const service=views.find(v=>v._state?.reconcile&&v.model.data?.color_entries);
      const field=views.find(v=>(v.el?.shadowRoot??v.shadow_el)?.contains(input));
      if(!field||!service.model.data.color_entries[field.model.id])throw new Error('Expected paired native color input');
      window.laterCallerPicker=input;window.colorAttributeService=service;
      const paired={...service.model.data.color_entries},unpaired={...paired};delete unpaired[field.model.id];
      window.retiredColorEntries=unpaired;
      service.model.data.color_entries=unpaired;service.run_script('color_entries');
      input.setAttribute('aria-hidden','true');input.tabIndex=5;
      service.model.data.color_entries=paired;service.run_script('color_entries');
      if(input.tabIndex!==-1)throw new Error('Expected owned supplemental tab stop');
      if(options.edit==='write'){input.setAttribute('aria-hidden','false');input.tabIndex=4;}
      else{input.removeAttribute('aria-hidden');input.removeAttribute('tabindex');}
      if(options.refresh){service.run_script('after_layout');service.run_script('after_layout');}
    }""",{'refresh':refresh,'edit':edit})
    if release=='retire':
        viewer.evaluate('()=>{colorAttributeService.model.data.color_entries=retiredColorEntries;colorAttributeService.run_script("color_entries");}')
    else:
        viewer.get_by_role('button',name='Close main viewer',exact=True).click()
        expect(viewer.get_by_role('button',name='Close main viewer',exact=True)).to_be_disabled()
    expected=['false','4',4] if edit=='write' else [None,None,0]
    assert viewer.evaluate("()=>[laterCallerPicker.getAttribute('aria-hidden'),laterCallerPicker.getAttribute('tabindex'),laterCallerPicker.tabIndex]")==expected
    if release=='retire':
        number(viewer,'Node size',24);wait_state(viewer,'node_size',24)


def test_idle_native_destruction_preserves_native_update_identity(page,viewer_url):
    """R68 final boundary: native destruction remains final after idle hook restoration."""
    errors=[];page.on('pageerror',lambda error:errors.append(str(error)))
    page.goto(viewer_url+'?shared_tabs=1')
    expect(page.get_by_text('Away content',exact=True)).to_be_visible()
    page.locator('.bk-tab').filter(has_text=re.compile('^A$')).click();plot(page).wait_for()
    page.evaluate("""()=>{window.destroyedHost=("""+_TAB_VIEW+""")('Away');
      window.retainedDestroyUpdate=destroyedHost.update_children;
      window.originalDestroyUpdate=destroyedHost._alg_graphs_tab_headers.methods.get('update_children')?.original??destroyedHost.update_children;
      window.destroyedBuilds=0;const build=destroyedHost.build_child_views;
      destroyedHost.build_child_views=function(...args){destroyedBuilds++;return build.apply(this,args);};
      if(destroyedHost._alg_graphs_tab_headers.methods.has('update_children'))throw new Error('Child update method was wrapped');
    }""")
    page.get_by_role('button',name='Close A',exact=True).click()
    expect(page.get_by_role('button',name='Close A',exact=True)).to_be_disabled()
    page.wait_for_function('()=>!destroyedHost._alg_graphs_tab_headers&&destroyedHost.update_children===originalDestroyUpdate')
    page.get_by_role('button',name='Remove caller host',exact=True).click()
    expect(page.get_by_role('button',name='Remove caller host',exact=True)).to_be_disabled()
    page.wait_for_function('()=>destroyedHost.is_destroyed')
    assert page.evaluate('()=>retainedDestroyUpdate===originalDestroyUpdate&&!destroyedHost._alg_graphs_tab_queue')
    assert page.evaluate('()=>destroyedBuilds')==0
    assert page.evaluate('()=>destroyedHost.update_children===originalDestroyUpdate')
    page.get_by_role('button',name='Close B',exact=True).click()
    expect(page.get_by_role('button',name='Close B',exact=True)).to_be_disabled()
    assert errors==[]

@pytest.mark.parametrize('dimension', [2, 3], ids=['2D', '3D'])
def test_lifecycle_server_survives_automatic_page_close(page, lifecycle_viewer_url, dimension):
    """R72: leave a live dedicated-server page for ordinary pytest teardown."""
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.goto(lifecycle_viewer_url + f'?dimension={dimension}')
    plot(page).wait_for()
    tab(page, 'Nodes')
    number(page, 'Node size', 24)
    assert float(page.get_by_label('Node size', exact=True).input_value()) == 24
    wait_plot(page, "p=>{const s=p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').marker.size;return typeof s==='number'?s===24:Array.from(s).every(v=>v===24)}")
    assert errors == []

@pytest.mark.parametrize('composed', [False, True])
def test_retained_native_notifications_serialize_at_real_build_boundary(page, viewer_url, composed):
    """R73: notifications emitted by native builds queue old handles across remounts."""
    page.goto(viewer_url + '?shared_tabs=1')
    expect(page.get_by_text('Away content', exact=True)).to_be_visible()
    page.locator('.bk-tab').filter(has_text=re.compile('^A$')).click()
    plot(page).wait_for()
    page.evaluate("()=>{window.notifyHost=(" + _TAB_VIEW + ")('Away');window.notifyRetained=notifyHost.update_children;}")
    page.get_by_role('button', name='Close A', exact=True).click()
    expect(page.get_by_role('button', name='Close A', exact=True)).to_be_disabled()
    page.wait_for_function('()=>!notifyHost._alg_graphs_tab_headers')
    if composed:
        page.evaluate('()=>{notifyHost.update_children=function(...args){return notifyRetained.apply(this,args);};}')
    page.locator('.bk-tab').filter(has_text=re.compile('^B$')).click()
    plot(page).wait_for()
    before = camera(page)
    page.evaluate("""()=>{
      const build=notifyHost.build_child_views;window.notifyCounts={entered:0,active:0,max:0};
      notifyHost.build_child_views=async function(...args){
        notifyCounts.entered++;notifyCounts.active++;notifyCounts.max=Math.max(notifyCounts.max,notifyCounts.active);
        try{
          if(notifyCounts.entered===1){
            window.notifySecond=notifyRetained.call(notifyHost);
            await new Promise(resolve=>window.releaseNotify=resolve);
          }
          return await build.apply(this,args);
        }finally{notifyCounts.active--;}
      };
      window.notifyFirst=notifyHost.update_children();
    }""")
    page.wait_for_function('()=>typeof releaseNotify==="function"')
    entered = page.evaluate('()=>notifyCounts.entered')
    page.evaluate('async()=>{releaseNotify();await Promise.all([notifyFirst,notifySecond]);}')
    assert entered == 1
    assert page.evaluate('()=>notifyCounts.max') == 1
    assert coordinates(camera(page)) == pytest.approx(coordinates(before), abs=1e-6)
    tab(page, 'Nodes')
    number(page, 'Node size', 28)
    assert float(page.get_by_label('Node size', exact=True).input_value()) == 28
    page.get_by_role('button', name='Close B', exact=True).click()
    expect(page.get_by_role('button', name='Close B', exact=True)).to_be_disabled()

@pytest.mark.parametrize('action', ['close', 'error', 'cancel', 'child'])
def test_pending_construction_refresh_failure_preserves_caller_and_survivor(viewer, viewer_url, action):
    """R74: pre-lifetime close/cancellation drains models and normal controls recover."""
    dimension = diagnostics(viewer)['dimension']
    viewer.goto(viewer_url + f'?remediation=r74&dimension={dimension}&refresh_action={action}')
    plot(viewer).wait_for()
    viewer.get_by_role('button', name='Check remediation', exact=True).click()
    result = viewer.locator('[data-remediation-state]')
    expect(result).to_contain_text('"final_models_drained": true')
    state = json.loads(result.inner_text())
    assert state['error_type'] == {'close':'RuntimeError','error':'ValueError','cancel':'KeyboardInterrupt','child':'RuntimeError'}[action]
    assert all(state[field] for field in ['error_preserved','models_drained','pending_drained','lifetime_drained','caller_preserved','recovered','final_models_drained','main_open'])
    assert state['closed'] == (action in ('close','child'))
    expect(viewer.locator('.r74-caller input')).to_have_value('caller after refresh failure')
    tab(viewer, 'Nodes')
    number(viewer, 'Node size', 25)
    assert float(viewer.get_by_label('Node size', exact=True).input_value()) == 25
    wait_plot(viewer, "p=>{const s=p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').marker.size;return typeof s==='number'?s===25:Array.from(s).every(v=>v===25)}")

@pytest.mark.parametrize('depth', [1, 2])
@pytest.mark.parametrize('phase', ['before','during','after'])
def test_forwarded_native_notifications_stay_serialized(page, viewer_url, depth, phase):
    """R85: native queues own before/during/after notifications across composed caller hooks."""
    page.goto(viewer_url + '?shared_tabs=1')
    expect(page.get_by_text('Away content', exact=True)).to_be_visible()
    page.locator('.bk-tab').filter(has_text=re.compile('^A$')).click(); plot(page).wait_for()
    page.evaluate("()=>{window.forwardHost=("+_TAB_VIEW+")('Away');window.forwardRetained=forwardHost.update_children;}")
    page.get_by_role('button', name='Close A', exact=True).click()
    expect(page.get_by_role('button', name='Close A', exact=True)).to_be_disabled()
    page.wait_for_function('()=>!forwardHost._alg_graphs_tab_headers')
    page.evaluate("""({depth,phase})=>{
      window.forwardPhase=phase;
      const notify=receiver=>{if(window.forwardProbe&&!window.forwardNotified){forwardNotified=true;window.forwardSecond=forwardRetained.call(receiver);}};
      const decorate=delegate=>function(...args){
        if(phase==='before')notify(this);
        const result=delegate.apply(this,args);
        if(phase==='after')notify(this);
        return result;
      };
      let hook=forwardRetained;
      for(let i=0;i<depth;i++)hook=decorate(hook);
      forwardHost.update_children=hook;window.forwardExpected=hook;
    }""", dict(depth=depth,phase=phase))
    page.locator('.bk-tab').filter(has_text=re.compile('^B$')).click(); plot(page).wait_for()
    before = camera(page)
    page.evaluate("""()=>{
      const build=forwardHost.build_child_views;window.forwardCounts={entered:0,active:0,max:0};
      forwardHost.build_child_views=async function(...args){
        forwardCounts.entered++;forwardCounts.active++;forwardCounts.max=Math.max(forwardCounts.max,forwardCounts.active);
        try{
          if(forwardPhase==='during'&&!forwardNotified){forwardNotified=true;window.forwardSecond=forwardRetained.call(forwardHost);}
          if(forwardCounts.entered===1)await new Promise(resolve=>window.releaseForward=resolve);
          return await build.apply(this,args);
        }finally{forwardCounts.active--;}
      };
      window.forwardProbe=true;window.forwardNotified=false;window.forwardFirst=forwardHost.update_children();
    }""")
    page.wait_for_function('()=>typeof releaseForward==="function"')
    entered = page.evaluate('()=>forwardCounts.entered')
    page.evaluate('async()=>{releaseForward();await Promise.all([forwardFirst,forwardSecond]);forwardProbe=false;}')
    assert entered == 1 and page.evaluate('()=>forwardCounts.max') == 1
    assert page.evaluate("()=>forwardHost.update_children===forwardExpected&&!forwardHost._alg_graphs_tab_queue&&!forwardHost._alg_graphs_tab_headers.methods.has('update_children')")
    assert coordinates(camera(page)) == pytest.approx(coordinates(before), abs=1e-6)
    tab(page, 'Nodes'); number(page, 'Node size', 27)
    wait_plot(page,"p=>{const s=p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').marker.size;return typeof s==='number'?s===27:Array.from(s).every(v=>v===27)}")
    page.get_by_role('button', name='Close B', exact=True).click()
    expect(page.get_by_role('button', name='Close B', exact=True)).to_be_disabled()
    page.wait_for_function('()=>!forwardHost._alg_graphs_tab_headers&&forwardHost.update_children===forwardExpected')

@pytest.mark.parametrize('action', ['close', 'error', 'cancel'])
@pytest.mark.parametrize('remediation', ['r79', 'r82'])
def test_nested_construction_preserves_committed_roots_and_live_controls(viewer, viewer_url, action, remediation):
    """R79: outer rollback preserves nested roots, caller controls and a live published view."""
    dimension = diagnostics(viewer)['dimension']
    viewer.goto(viewer_url + f'?remediation={remediation}&dimension={dimension}&nested_action={action}')
    plot(viewer).wait_for()
    viewer.get_by_role('button', name='Check remediation', exact=True).click()
    result=viewer.locator('[data-remediation-state]')
    expect(result).to_contain_text('"inner_count": 2')
    state=json.loads(result.inner_text())
    assert state['error_type']=={'close':'RuntimeError','error':'ValueError','cancel':'KeyboardInterrupt'}[action]
    assert all(state[field] for field in ['error_preserved','exact_roots','pending_drained','caller_preserved','inner_models_live'])
    assert state['closed']==(action=='close')
    expect(viewer.locator('.r79-caller input')).to_have_value('caller after nested rollback')
    if action!='close':
        child=viewer.locator('.r79-inner');plot(child).wait_for()
        tab(child,'Nodes');number(child,'Node size',30)
        viewer.wait_for_function("p=>{const s=p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').marker.size;return typeof s==='number'?s===30:Array.from(s).every(v=>v===30)}",arg=plot(child).element_handle())
        viewer.get_by_role('button',name='Close nested viewer',exact=True).click()
        expect(viewer.get_by_role('button',name='Close nested viewer',exact=True)).to_be_disabled()
        expect(child.locator('.js-plotly-plot:visible')).to_have_count(0)
    main=viewer.locator('.r79-main');tab(main,'Nodes');number(main,'Node size',26)
    viewer.wait_for_function("p=>{const s=p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').marker.size;return typeof s==='number'?s===26:Array.from(s).every(v=>v===26)}",arg=plot(main).element_handle())

@pytest.mark.parametrize('kind', ['plain','2','3'], ids=['plain-Panel','viewer-2D','viewer-3D'])
def test_inflight_disconnect_preserves_all_write_futures(page, lifecycle_viewer_url, kind):
    """R81: close a native socket during real publication; strict owned logs must remain clean."""
    import time
    from uuid import uuid4
    def await_file(path):
        deadline = time.monotonic() + 15
        while not path.exists():
            assert time.monotonic() < deadline, f'Missing disconnect audit: {path}'
            time.sleep(.01)
    for _ in range(3):
        token = str(uuid4())
        audit = Path('build/browser-proof') / ('inflight-' + token)
        audit.parent.mkdir(parents=True,exist_ok=True)
        victim = page.context.new_page()
        try:
            victim.goto(lifecycle_viewer_url + f'?disconnect_probe={kind}&token={token}')
            if kind != 'plain':
                plot(victim).wait_for()
            victim.get_by_role('button',name='Publish after disconnect',exact=True).click()
            await_file(audit.with_suffix('.started'))
            victim.close()
        finally:
            audit.with_suffix('.release').write_text('peer closed',encoding='utf-8')
            if not victim.is_closed():
                victim.close()
        await_file(audit.with_suffix('.published'))
        packet=json.loads(audit.with_suffix('.published').read_text(encoding='utf-8'))
        if kind=='plain':assert packet==dict(kind='plain',length=200000)
        else:assert packet==dict(kind='viewer',dimension=int(kind),node_size=26.0,trace_size=26)
    # A subsequent live session proves callbacks and transport processing have resumed.
    page.goto(lifecycle_viewer_url + '?dimension=3')
    plot(page).wait_for()
    tab(page,'Nodes');number(page,'Node size',28)
    wait_plot(page,"p=>{const s=p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').marker.size;return typeof s==='number'?s===28:Array.from(s).every(v=>v===28)}")


@pytest.mark.parametrize('action', ['error','cancel','close'])
@pytest.mark.parametrize('pane_kind', ['standalone','gui'])
def test_pane_acquisition_recovery_preserves_live_controls_and_survivor(viewer, viewer_url, action, pane_kind):
    """R83: failed pane bootstraps cleanly roll back while prior/caller/survivor views work."""
    dimension=diagnostics(viewer)['dimension']
    viewer.goto(viewer_url+f'?remediation=r83&dimension={dimension}&nested_action={action}&pane_kind={pane_kind}')
    plot(viewer).wait_for();viewer.get_by_role('button',name='Check remediation',exact=True).click()
    result=viewer.locator('[data-remediation-state]');expect(result).to_contain_text('bootstrap_released')
    state=json.loads(result.inner_text())
    assert state['error_type']=={'error':'ValueError','cancel':'KeyboardInterrupt','close':'RuntimeError'}[action]
    assert all(state[field] for field in ['error_preserved','exact_roots','pending_drained','bootstrap_released','caller_preserved'])
    expect(viewer.locator('.r79-caller input')).to_have_value('caller after pane rollback')
    if action!='close':
        child=viewer.locator('.r79-inner');plot(child).wait_for()
        viewer.get_by_role('button',name='Update probe style',exact=True).click()
        viewer.wait_for_function("p=>{const s=p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').marker.size;return typeof s==='number'?s===29:Array.from(s).every(v=>v===29)}",arg=plot(child).element_handle())
        viewer.get_by_role('button',name='Close nested viewer',exact=True).click()
        expect(child.locator('.js-plotly-plot:visible')).to_have_count(0)
    main=viewer.locator('.r79-main');tab(main,'Nodes');number(main,'Node size',26)
    viewer.wait_for_function("p=>{const s=p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').marker.size;return typeof s==='number'?s===26:Array.from(s).every(v=>v===26)}",arg=plot(main).element_handle())


@pytest.mark.parametrize('existing',[False,True],ids=['new-page','existing-page'])
def test_frontend_guard_rejects_native_runtime_page_errors(browser,frontend_error_recorder,tmp_path,existing):
    """R84: real frontend exceptions fail the guard even when no backend error exists."""
    from contextlib import closing
    with closing(browser.new_context()) as context:
        page=context.new_page() if existing else None
        recorder=frontend_error_recorder(context,'native-negative-probe')
        if page is None:page=context.new_page()
        page.goto('data:text/html,<title>Frontend negative probe</title>')
        page.evaluate("()=>setTimeout(()=>{window.injected=true;throw new Error('expected frontend negative probe')},0)")
        page.wait_for_function('()=>window.injected===true')
    report=tmp_path/'expected-frontend-errors.json'
    with pytest.raises(AssertionError,match='frontend'):recorder.finish(report)
    packet=json.loads(report.read_text(encoding='utf-8'))
    assert packet['closed'] and any('expected frontend negative probe' in error['message'] for error in packet['errors'])
    assert all(error['event']=='pageerror' and error.get('stack') for error in packet['errors'])


@pytest.mark.parametrize('pane_kind',['standalone','gui'])
@pytest.mark.parametrize('phase,action',[('preprocess','error'),('registration','cancel'),('preprocess','close')])
def test_primary_acquisition_preserves_indirect_parent_controls(viewer,viewer_url,pane_kind,phase,action):
    """R86: public caller parents remain live after failure of the outer invocation."""
    dimension=diagnostics(viewer)['dimension']
    viewer.goto(viewer_url+f'?remediation=r86&dimension={dimension}&pane_kind={pane_kind}&phase={phase}&nested_action={action}')
    plot(viewer).wait_for();viewer.get_by_role('button',name='Check remediation',exact=True).click()
    result=viewer.locator('[data-remediation-state]');expect(result).to_contain_text('caller_live')
    state=json.loads(result.inner_text())
    assert state['error_type']=={'error':'ValueError','cancel':'KeyboardInterrupt','close':'RuntimeError'}[action]
    assert all(state[field] for field in ['error_preserved','exact_roots','callbacks_exact','prewarm_roots_exact','public_drained','pending_drained','caller_live']), state
    expect(viewer.get_by_label('Nested parent caller',exact=True)).to_have_value('caller after indirect rollback')
    viewer.get_by_label('Nested parent caller',exact=True).fill('caller still editable')
    child=viewer.locator('.r79-inner')
    if action!='close':
        plot(child).wait_for();viewer.get_by_role('button',name='Update retained graph',exact=True).click()
        viewer.wait_for_function("p=>{const s=p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').marker.size;return typeof s==='number'?s===29:Array.from(s).every(v=>v===29)}",arg=plot(child).element_handle())
        viewer.get_by_role('button',name='Close nested viewer',exact=True).click()
        expect(child.locator('.js-plotly-plot:visible')).to_have_count(0)
    main=viewer.locator('.r79-main');tab(main,'Nodes');number(main,'Node size',26)
    viewer.wait_for_function("p=>{const s=p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').marker.size;return typeof s==='number'?s===26:Array.from(s).every(v=>v===26)}",arg=plot(main).element_handle())


@pytest.mark.parametrize('pane_kind',['standalone','gui'])
@pytest.mark.parametrize('outcome',['recover','cancel','remove'])
def test_pending_reuse_keeps_shared_wrapper_and_final_cleanup(viewer,viewer_url,pane_kind,outcome):
    """R87: pending reentry rejects safely; committed sharing and final-parent cleanup remain native."""
    dimension=diagnostics(viewer)['dimension']
    viewer.goto(viewer_url+f'?remediation=r87&dimension={dimension}&pane_kind={pane_kind}&outcome={outcome}')
    plot(viewer).wait_for();viewer.get_by_role('button',name='Check remediation',exact=True).click()
    result=viewer.locator('[data-remediation-state]');expect(result).to_contain_text('wrapper_shared')
    state=json.loads(result.inner_text())
    assert all(state[field] for field in ['rejected','error_preserved','wrapper_shared','pending_drained','open']) and state['parents']==2
    plot(viewer.locator('.r87-left')).wait_for();plot(viewer.locator('.r87-right')).wait_for()
    if dimension==2:
        plot(viewer.locator('.r87-left')).evaluate("p=>Plotly.relayout(p,{'xaxis.range':[0.25,1.75]})")
        viewer.wait_for_function("p=>JSON.stringify(p._fullLayout.xaxis.range)===JSON.stringify([0.25,1.75])",arg=plot(viewer.locator('.r87-right')).element_handle())
    viewer.get_by_role('button',name='Remove first parent',exact=True).click()
    state=viewer.locator('[data-shared-state]');expect(state).to_contain_text('one-parent')
    assert json.loads(state.inner_text())['parents']==1 and not json.loads(state.inner_text())['closed']
    viewer.get_by_role('button',name='Edit remaining graph',exact=True).click();expect(state).to_contain_text('edited')
    viewer.wait_for_function("p=>{const s=p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').marker.size;return typeof s==='number'?s===29:Array.from(s).every(v=>v===29)}",arg=plot(viewer.locator('.r87-right')).element_handle())
    viewer.get_by_role('button',name='Remove final parent',exact=True).click();expect(state).to_contain_text('removed')
    packet=json.loads(state.inner_text());assert packet['closed'] and packet['models']==packet['mounts']==packet['parents']==0 and packet['pending_drained']
    expect(viewer.locator('.r87-right .js-plotly-plot:visible')).to_have_count(0)
    viewer.get_by_label('Shared caller control',exact=True).fill('caller survives')
    main=viewer.locator('.r87-main');tab(main,'Nodes');number(main,'Node size',26)
    viewer.wait_for_function("p=>{const s=p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').marker.size;return typeof s==='number'?s===26:Array.from(s).every(v=>v===26)}",arg=plot(main).element_handle())


@pytest.mark.parametrize('existing_page',[False,True])
def test_owned_chromium_crash_probe(existing_page):
    """R88: actual renderer termination is rejected for both existing and new pages.

    Always uses an isolated Chromium CDP process, including in a WebKit CI job;
    the engine is explicit in its report. No WebKit-CDP or hardware claim is made.
    """
    import subprocess
    import sys
    from uuid import uuid4
    output=Path('build/browser-proof')/f'chromium-crash-{existing_page}-{uuid4().hex}.json'
    command=[sys.executable,str(Path(__file__).with_name('crash_probe.py')),'--output',str(output)]
    if existing_page:command.append('--existing-page')
    result=subprocess.run(command,text=True,capture_output=True,timeout=45)
    assert result.returncode==0,result.stdout+'\n'+result.stderr
    report=json.loads(output.read_text(encoding='utf-8'))
    assert report['closed'] and [error['event'] for error in report['errors']]==['crash'],report


@pytest.mark.parametrize('pane_kind',['standalone','gui'])
@pytest.mark.parametrize('phase,outcome',[('bootstrap','success'),('linking','error'),('bootstrap','cancel')])
def test_parent_publication_keeps_native_caller_control(viewer,viewer_url,pane_kind,phase,outcome):
    """R89: primary parent reentry retains a visible live caller and the committed graph."""
    dimension=diagnostics(viewer)['dimension']
    viewer.goto(viewer_url+f'?ownership_probe=r89&dimension={dimension}&pane_kind={pane_kind}&phase={phase}&outcome={outcome}')
    viewer.get_by_role('button',name='Construct with caller edit',exact=True).click()
    state=viewer.locator('[data-v2-state]');expect(state).to_contain_text('constructed')
    packet=json.loads(state.inner_text());assert packet['objects']==packet['children']==2 and packet['pending_drained'] and not packet['closed']
    caller=viewer.get_by_label('Caller added during construction',exact=True);caller.fill('caller before cleanup')
    plot(viewer).wait_for();viewer.get_by_role('button',name='Edit reconciled graph',exact=True).click()
    viewer.wait_for_function("p=>{const s=p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').marker.size;return typeof s==='number'?s===29:Array.from(s).every(v=>v===29)}",arg=plot(viewer).element_handle())
    viewer.get_by_role('button',name='Close reconciled graph',exact=True).click()
    expect(state).to_contain_text(re.compile(r'"closed"\s*:\s*true'))
    expect(plot(viewer)).to_have_count(0);caller.fill('caller after cleanup')
    assert json.loads(state.inner_text())['closed']


_RENDERER_VIEWS = """() => {
 const result=[],seen=new Set(),walk=v=>{
  if(!v||seen.has(v))return;seen.add(v);
  if(v.container?.classList?.contains('js-plotly-plot')&&v.model.data?.some(t=>t.meta?.alg_graphs?.layer==='nodes'))result.push(v);
  const children=typeof v.children==='function'?v.children():(v.child_views??v._child_views??[]);
  for(const c of (typeof children.values==='function'?children.values():(Symbol.iterator in Object(children)?children:Object.values(children))))walk(c);
 };Bokeh.index.roots.forEach(walk);return result;
}"""

@pytest.mark.parametrize('shared',[False,True])
@pytest.mark.parametrize('render_overlap',[False,True])
def test_viewport_latest_request_survives_overlap_and_close(page,viewer_url,shared,render_overlap):
    """R90: real Plotly operations serialize through render overlap and cancel queued work on close."""
    page.goto(viewer_url+f'?ownership_probe=r90&shared={int(shared)}');plot(page).first.wait_for()
    page.evaluate('()=>{window.viewportViews=('+_RENDERER_VIEWS+')();}')
    page.wait_for_function('()=>viewportViews.length && viewportViews.every(v=>v._plotInitialized&&!v._reacting)')
    page.evaluate("""()=>{window.viewportOriginal=Plotly.relayout;window.viewportCalls=0;window.viewportActive=0;window.viewportMax=0;window.deferViewport=true;
     Plotly.relayout=function(el,values,...args){
      if(el!==viewportViews[0].container||!values['xaxis.range'])return viewportOriginal.call(this,el,values,...args);
      viewportCalls++;viewportActive++;viewportMax=Math.max(viewportMax,viewportActive);
      let result=Promise.resolve(viewportOriginal.call(this,el,values,...args));
      if(deferViewport){deferViewport=false;result=result.then(()=>new Promise(resolve=>window.releaseViewport=resolve));}
      return result.finally(()=>viewportActive--);
     };viewportViews[0].model.viewport={'xaxis.range':[1,3]};window.firstViewportChain=viewportViews[0]._plot_promise;
    }""")
    try:
        page.wait_for_function('()=>typeof releaseViewport==="function"')
        if render_overlap:
            page.get_by_role('button',name='Refresh viewport graph',exact=True).click()
            expect(page.locator('[data-viewport-state]')).to_have_text('refreshed')
            page.wait_for_function('()=>viewportViews[0]._plot_scheduled||viewportViews[0]._plot_promise!==firstViewportChain')
        page.evaluate("()=>{viewportViews[0].model.viewport={'xaxis.range':[2,4]};viewportViews[0].model.viewport={'xaxis.range':[4,6]};releaseViewport();}")
        page.wait_for_function("()=>viewportViews.every(v=>JSON.stringify(v.container._fullLayout.xaxis.range)==='[4,6]')&&JSON.stringify(viewportViews[0].model.viewport['xaxis.range'])==='[4,6]'")
        assert page.evaluate('()=>viewportMax')==1
        if render_overlap:
            page.wait_for_function("p=>{const s=p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').marker.size;return typeof s==='number'?s===29:Array.from(s).every(v=>v===29)}",arg=plot(page).first.element_handle())
        page.evaluate("()=>{window.callsBeforeClose=viewportCalls;releaseViewport=undefined;deferViewport=true;viewportViews[0].model.viewport={'xaxis.range':[7,9]};}")
        page.wait_for_function('()=>typeof releaseViewport==="function"')
        page.evaluate("()=>{viewportViews[0].model.viewport={'xaxis.range':[10,12]};}")
        page.get_by_role('button',name='Close viewport graph',exact=True).click()
        expect(page.locator('[data-viewport-state]')).to_have_text('closed')
        page.evaluate('async()=>{releaseViewport();await viewportViews[0]._plot_promise;}')
        assert page.evaluate('()=>viewportCalls-callsBeforeClose')==1
        expect(plot(page)).to_have_count(0)
        page.get_by_label('Independent viewport caller',exact=True).fill('caller after close')
    finally:page.evaluate('()=>{if(window.viewportOriginal)Plotly.relayout=viewportOriginal;}')


def test_viewport_rejection_is_reported_and_native_queue_recovers(browser,viewer_url,frontend_error_recorder,tmp_path):
    """R90: keeping the native chain usable must not hide a rejected viewport operation."""
    from contextlib import closing
    with closing(browser.new_context()) as context:
        page=context.new_page();recorder=frontend_error_recorder(context,'viewport-negative')
        page.goto(viewer_url+'?ownership_probe=r90');plot(page).first.wait_for()
        page.evaluate('()=>{window.viewportViews=('+_RENDERER_VIEWS+')();}')
        page.wait_for_function('()=>viewportViews.length&&viewportViews[0]._plotInitialized&&!viewportViews[0]._reacting')
        page.evaluate("""()=>{window.viewportOriginal=Plotly.relayout;window.viewportRejected=false;
         Plotly.relayout=function(el,values,...args){if(el===viewportViews[0].container&&JSON.stringify(values['xaxis.range'])==='[7,9]'){
          viewportRejected=true;return Promise.reject(new Error('expected viewport rejection'));}return viewportOriginal.call(this,el,values,...args);};
         viewportViews[0].model.viewport={'xaxis.range':[7,9]};
        }""")
        page.wait_for_function('()=>viewportRejected&&!viewportViews[0]._settingViewport')
        page.evaluate("()=>{Plotly.relayout=viewportOriginal;viewportViews[0].model.viewport={'xaxis.range':[4,6]};}")
        page.wait_for_function("()=>JSON.stringify(viewportViews[0].container._fullLayout.xaxis.range)==='[4,6]'")
        page.get_by_role('button',name='Close viewport graph',exact=True).click();expect(plot(page)).to_have_count(0)
    report=tmp_path/'viewport-rejection.json'
    with pytest.raises(AssertionError,match='expected viewport rejection'):recorder.finish(report)
    packet=json.loads(report.read_text(encoding='utf-8'))
    assert packet['closed'] and len(packet['errors'])==1 and packet['errors'][0]['event']=='pageerror'


@pytest.mark.parametrize('initial_dimension',[2,3])
def test_shared_viewport_survives_dimensional_cycles_and_camera_controls(page,viewer_url,initial_dimension):
    """R91: the same shared native views handle repeated dimensional cycles, axes and camera edits."""
    page.set_viewport_size(dict(width=2200,height=1100))
    page.goto(viewer_url+f'?ownership_probe=r91&dimension={initial_dimension}');plot(page).first.wait_for()
    page.evaluate('()=>{window.dimensionViews=('+_RENDERER_VIEWS+')();window.dimensionMethods=dimensionViews.map(v=>v._updateViewportFromProperty);}')
    page.wait_for_function('()=>dimensionViews.length===2&&dimensionViews.every(v=>v._plotInitialized&&!v._reacting)')
    for dimension in [initial_dimension,5-initial_dimension,initial_dimension,5-initial_dimension]:
        if page.get_by_role('button',name=f'Switch to {dimension}D',exact=True).count():
            page.get_by_role('button',name=f'Switch to {dimension}D',exact=True).first.click()
        page.wait_for_function('(d)=>dimensionViews.every(v=>!!v.model.layout.scene===(d===3)&&!!v.container._fullLayout.scene===(d===3)&&!v._reacting&&!v._plot_scheduled)',arg=dimension)
        assert page.evaluate('()=>dimensionViews.every((v,i)=>v._updateViewportFromProperty===dimensionMethods[i]&&!!v._alg_graphs_dispose_viewport)')
        if dimension==2:
            page.evaluate("()=>{dimensionViews[0].model.viewport={'xaxis.range':[0.25,1.75]};}")
            page.wait_for_function("()=>dimensionViews.every(v=>JSON.stringify(v.container._fullLayout.xaxis.range)==='[0.25,1.75]')")
        else:
            main=page.locator('.dimension-main');tab(main,'Camera')
            radius=main.get_by_label('Camera r',exact=True);before=float(radius.get_attribute('aria-valuenow'));step=float(radius.get_attribute('aria-valuestep') or '.1')
            radius.press('ArrowRight');expected=before+step
            try:
                page.wait_for_function('(r)=>dimensionViews.every(v=>Math.abs(Math.hypot(...Object.values(v.container._fullLayout.scene._scene.getCamera().eye))-r)<1e-5)',arg=expected)
            except Exception:
                print('Camera diagnostic',dict(before=before,expected=expected,aria=radius.get_attribute('aria-valuenow'),views=page.evaluate('()=>dimensionViews.map(v=>({eye:v.container._fullLayout.scene._scene.getCamera().eye,requested:v.model.layout.scene.camera}))')))
                raise
            page.evaluate("()=>{dimensionViews[0].model.viewport={'xaxis.range':[99,101]};}")
            page.evaluate('async()=>{await Promise.all(dimensionViews.map(v=>v._plot_promise));}')
            assert page.evaluate('()=>dimensionViews.every(v=>!v.container._fullLayout.xaxis)')
            tab(main,'General')
    page.get_by_role('button',name='Refresh viewport graph',exact=True).click()
    expect(page.locator('[data-viewport-state]')).to_have_text('refreshed')
    page.wait_for_function("()=>dimensionViews.every(v=>{const s=v.container.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').marker.size;return typeof s==='number'?s===29:Array.from(s).every(x=>x===29);})")
    if dimension==3:
        page.wait_for_function('(r)=>dimensionViews.every(v=>Math.abs(Math.hypot(...Object.values(v.container._fullLayout.scene._scene.getCamera().eye))-r)<1e-5)',arg=expected)
    page.get_by_role('button',name='Close viewport graph',exact=True).click();expect(plot(page)).to_have_count(0)
    page.get_by_label('Independent viewport caller',exact=True).fill('caller after dimensional close')


@pytest.mark.parametrize('dimension',[2,3])
@pytest.mark.parametrize('wrapped',[False,True])
@pytest.mark.parametrize('fault',[False,True])
def test_composed_adapter_retirement_preserves_native_caller_ownership(page,viewer_url,dimension,wrapped,fault):
    """R92: actual composed retirement keeps caller delegates, drains frames and survives independent failures."""
    page.set_viewport_size(dict(width=2200,height=1100))
    page.goto(viewer_url+f'?ownership_probe=r92&dimension={dimension}');plot(page).first.wait_for()
    page.evaluate('()=>{window.cleanupViews=('+_RENDERER_VIEWS+')();}')
    page.wait_for_function('()=>cleanupViews.length===2&&cleanupViews.every(v=>v._alg_graphs_dispose&&v._alg_graphs_dispose_viewport)')
    packet=page.evaluate("""options=>{
      const target=cleanupViews[0],native=Object.getPrototypeOf(target);
      window.callerRemoveCount=0;
      const delegateRemove=options.wrapped?target.remove:native.remove;
      const delegateLayout=options.wrapped?target._layout_data:native._layout_data;
      window.callerRemove=function(...args){callerRemoveCount++;return delegateRemove.apply(this,args);};
      window.callerLayout=function(...args){return delegateLayout.apply(this,args);};
      target.remove=callerRemove;target._layout_data=callerLayout;
      const initializers=cleanupViews.map(v=>Array.from(v.parent._child_views.values()).find(child=>child.model.data?.target===v.model));
      if(initializers.some(v=>!v))throw Error('Missing owned initializer view');
      window.cancelledCameraFrames=0;const cancel=window.cancelAnimationFrame;
      window.cancelAnimationFrame=function(id){cancelledCameraFrames++;return cancel.call(this,id);};
      const failures=[];
      try {
        for(const v of cleanupViews)v.container.dispatchEvent(new Event('pointerup'));
        if(options.fault){
          const container=target.container,remove=container.removeEventListener;let injected=false;
          container.removeEventListener=function(event,callback,...args){remove.call(this,event,callback,...args);if(event==='wheel'&&!injected){injected=true;throw Error('expected listener cleanup failure');}};
          try {
            // This ownership control calls explicit disposers, whose errors
            // remain synchronous. Native framework reporting is tested below.
            for(const v of cleanupViews)for(const retire of [v._alg_graphs_dispose,v._alg_graphs_dispose_viewport]){
              try{retire?.();}catch(error){if(error.message!=='expected listener cleanup failure')throw error;failures.push(error.message);}
            }
          } finally {container.removeEventListener=remove;}
        }
        // Healthy cases execute the real ReactiveHTML disposed event. In the
        // fault case the actual shipped callback has already retired both views.
        initializers[0].model.data.disposed=true;
      } finally {window.cancelAnimationFrame=cancel;}
      return {failures,cancelled:cancelledCameraFrames,caller_remove:target.remove===callerRemove,caller_layout:target._layout_data===callerLayout,
        retired:cleanupViews.every(v=>!v._alg_graphs_dispose&&!v._alg_graphs_dispose_viewport&&!v._alg_graphs_submit_relayout)};
    }""",dict(wrapped=wrapped,fault=fault))
    assert packet['failures']==(['expected listener cleanup failure'] if fault else [])
    assert packet['cancelled']>=2 and packet['caller_remove'] and packet['caller_layout'] and packet['retired']
    page.get_by_role('button',name='Close viewport graph',exact=True).click();expect(plot(page)).to_have_count(0)
    assert page.evaluate('()=>callerRemoveCount')==1
    assert page.evaluate('()=>cleanupViews[0].remove===callerRemove&&cleanupViews[0]._layout_data===callerLayout')
    page.get_by_label('Independent viewport caller',exact=True).fill('caller after composed cleanup')


def test_retired_queued_generation_settles_and_replacement_controls_recover(page,viewer_url):
    """R93: replacing an adapter behind actual native rendering must not cycle its promise chain."""
    page.goto(viewer_url+'?ownership_probe=r90');plot(page).first.wait_for()
    page.evaluate('()=>{window.generationView=('+_RENDERER_VIEWS+')()[0];}')
    page.wait_for_function('()=>generationView?._plotInitialized&&!generationView._reacting')
    page.evaluate("""()=>{window.generationReact=Plotly.react;
      Plotly.react=function(el,...args){const result=generationReact.call(this,el,...args);
       return el===generationView.container?Promise.resolve(result).then(()=>new Promise(resolve=>window.releaseGeneration=resolve)):result;};
    }""")
    try:
        page.get_by_role('button',name='Refresh viewport graph',exact=True).click()
        page.wait_for_function('()=>typeof releaseGeneration==="function"')
        page.evaluate("""()=>{
          const v=generationView,init=Array.from(v.parent._child_views.values()).find(child=>child.model.data?.target===v.model);
          v.model.viewport={'xaxis.range':[1,3]};const old=v._plot_promise;
          init.model.data.disposed=true;init.model.data.disposed=false;
          v.model.viewport={'xaxis.range':[4,6]};const live=v._plot_promise;
          window.generationsSettled=false;Promise.all([old,live]).then(()=>generationsSettled=true);releaseGeneration();
        }""")
        page.wait_for_function("()=>generationsSettled&&JSON.stringify(generationView.container._fullLayout.xaxis.range)==='[4,6]'")
        page.evaluate("()=>{generationView.model.viewport={'xaxis.range':[7,9]};}")
        page.wait_for_function("()=>JSON.stringify(generationView.container._fullLayout.xaxis.range)==='[7,9]'")
    finally:
        page.evaluate('()=>{Plotly.react=generationReact;if(window.releaseGeneration)releaseGeneration();}')
    page.get_by_role('button',name='Close viewport graph',exact=True).click();expect(plot(page)).to_have_count(0)
    page.get_by_label('Independent viewport caller',exact=True).fill('caller after generation replacement')


@pytest.mark.parametrize('container',['Column','Tabs','FlexBox','GridBox','GridSpec'])
@pytest.mark.parametrize('pane_kind',['standalone','gui'])
def test_primary_container_contract_keeps_reconciled_controls_live(page,viewer_url,container,pane_kind):
    """R94: direct retry hosts and explicit ReactiveHTML retry preserve visible caller and viewer controls."""
    page.set_viewport_size(dict(width=1800,height=1200))
    page.goto(viewer_url+f'?ownership_probe=r94&container={container}&pane_kind={pane_kind}')
    page.get_by_role('button',name='Construct with caller edit',exact=True).click()
    state=page.locator('[data-v2-state]');expect(state).to_contain_text('constructed')
    packet=json.loads(state.inner_text());assert packet['children']==packet['objects']==2 and packet['pending_drained']
    plot(page).first.wait_for()
    page.get_by_role('button',name='Edit reconciled graph',exact=True).click()
    page.wait_for_function("p=>{const s=p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').marker.size;return typeof s==='number'?s===29:Array.from(s).every(v=>v===29)}",arg=plot(page).first.element_handle())
    if container=='Tabs':page.locator('.v2-holder .bk-tab').filter(has_text=re.compile('^Caller$')).click()
    caller=page.get_by_label('Caller added during construction',exact=True);caller.fill('caller after primary publication')
    page.get_by_role('button',name='Close reconciled graph',exact=True).click();expect(state).to_contain_text('closed')
    caller.fill('caller after cleanup')



def test_owned_camera_burst_is_bounded_and_shared_controls_converge(page,viewer_url):
    """R95: real GUI snapshots behind a real render coalesce without losing shared-view camera intent."""
    page.set_viewport_size(dict(width=2200,height=1200))
    page.goto(viewer_url+'?ownership_probe=r95&dimension=3');plot(page).first.wait_for()
    page.evaluate('()=>{window.burstViews=('+_RENDERER_VIEWS+')();window.burstTarget=burstViews[0];}')
    page.wait_for_function('()=>burstViews.length===2&&burstViews.every(v=>v._plotInitialized&&!v._reacting)')
    page.evaluate("""()=>{window.burstReact=Plotly.react;window.burstRelayout=Plotly.relayout;window.cameraBurstCalls=[];
     Plotly.react=function(el,...args){const result=burstReact.call(this,el,...args);
      return el===burstTarget.container?Promise.resolve(result).then(()=>new Promise(resolve=>window.releaseBurst=resolve)):result;};
     Plotly.relayout=function(el,payload,...args){if(el===burstTarget.container&&Object.keys(payload).some(k=>k.startsWith('scene.camera')))cameraBurstCalls.push(payload);return burstRelayout.call(this,el,payload,...args);};
    }""")
    try:
        page.get_by_role('button',name='Refresh viewport graph',exact=True).click()
        page.wait_for_function('()=>typeof releaseBurst==="function"')
        page.get_by_role('button',name='Emit viewer camera burst',exact=True).click()
        expect(page.locator('[data-viewport-state]')).to_have_text('burst sent')
        page.wait_for_function("()=>Array.from(burstTarget.parent._child_views.values()).find(v=>v.model.data?.target===burstTarget.model).model.data.relayout_request.sequence>=10")
        result=page.evaluate("""async()=>{const before=cameraBurstCalls.length;releaseBurst();await burstTarget._plot_promise;
         return {before,calls:cameraBurstCalls.length,last:cameraBurstCalls.at(-1)};}""")
        assert result['before']==0 and result['calls']==1 and result['last']['scene.uirevision']=='gui-camera-10'
        page.wait_for_function('()=>burstViews.every(v=>Math.abs(Math.hypot(...Object.values(v.container._fullLayout.scene._scene.getCamera().eye))-3.9)<1e-5)')
        main=page.locator('.dimension-main');tab(main,'Camera')
        expect(main.get_by_label('Camera r',exact=True)).to_have_attribute('aria-valuenow','3.9')
    finally:
        page.evaluate('()=>{Plotly.react=burstReact;Plotly.relayout=burstRelayout;if(window.releaseBurst)releaseBurst();}')
    page.get_by_role('button',name='Close viewport graph',exact=True).click();expect(plot(page)).to_have_count(0)
    page.get_by_label('Independent viewport caller',exact=True).fill('caller after camera burst')



@pytest.mark.parametrize('dimension',[2,3])
@pytest.mark.parametrize('camera_fault',[False,True])
@pytest.mark.parametrize('native_fault',[False,True])
def test_viewport_cleanup_fault_attempts_native_removal_and_allows_retry(browser,viewer_url,frontend_error_recorder,tmp_path,dimension,camera_fault,native_fault):
    """R98: unmodified native parent publication completes before observable removal errors are reported."""
    from contextlib import closing
    with closing(browser.new_context(viewport=dict(width=2200,height=1200))) as context:
        recorder=frontend_error_recorder(context,'native-parent-cleanup-negative');page=context.new_page()
        page.add_init_script("""window.removalFailures=[];addEventListener('error',event=>{
          const messages=[];const collect=error=>{if(error?.errors)for(const item of error.errors)collect(item);else messages.push(error?.message??String(error));};
          collect(event.error);removalFailures.push({name:event.error?.name,messages});
        });""")
        page.goto(viewer_url+f'?ownership_probe=r92&dimension={dimension}');plot(page).first.wait_for()
        page.evaluate('()=>{window.faultViews=('+_RENDERER_VIEWS+')();window.faultTarget=faultViews[0];}')
        page.wait_for_function('()=>faultViews.length===2&&faultViews.every(v=>v._alg_graphs_dispose&&v._alg_graphs_dispose_viewport&&!v._reacting)')
        page.evaluate("""options=>{
          const target=faultTarget,container=target.container,removeListener=container.removeEventListener,purge=Plotly.purge;
          window.failureParent=target.parent;window.replacementCaller=Bokeh.index.roots[0].model.children[1];
          window.retireViewport=target._alg_graphs_dispose_viewport;window.retireCamera=target._alg_graphs_dispose;
          let current=target._updateViewportFromProperty,armed=true,wheelArmed=options.camera_fault,nativeArmed=options.native_fault;
          window.nativePurges=0;
          Object.defineProperty(target,'_updateViewportFromProperty',{configurable:true,get:()=>current,set:value=>{current=value;if(armed){armed=false;throw Error('expected viewport restoration failure');}}});
          container.removeEventListener=function(event,...args){removeListener.call(this,event,...args);if(wheelArmed&&event==='wheel'){wheelArmed=false;throw Error('expected camera listener failure');}};
          Plotly.purge=function(el,...args){if(el===container){nativePurges++;const result=purge.call(this,el,...args);if(nativeArmed){nativeArmed=false;throw Error('expected native removal failure');}return result;}return purge.call(this,el,...args);};
          window.restoreCleanupProbe=()=>{Object.defineProperty(target,'_updateViewportFromProperty',{value:current,writable:true,configurable:true});container.removeEventListener=removeListener;Plotly.purge=purge;};
          // No recovery wrapper is installed on remove. Bokeh performs the
          // independent old-child removals and replacement builds itself.
          failureParent.model.children=[replacementCaller];
        }""",dict(camera_fault=camera_fault,native_fault=native_fault))
        try:
            page.wait_for_function('()=>removalFailures.length===1&&failureParent._child_views.has(replacementCaller)')
            packet=page.evaluate('()=>({failures:removalFailures,primary:nativePurges,children:failureParent._child_views.size,expected:failureParent.model.children.length})')
            expected=['expected viewport restoration failure']
            if camera_fault:expected.append('expected camera listener failure')
            if native_fault:expected.append('expected native removal failure')
            assert len(packet['failures'])==1 and sorted(packet['failures'][0]['messages'])==sorted(expected)
            assert packet['primary']==1 and packet['children']==packet['expected']==1
            # This retry happens after verified production publication. A native
            # provider's failed remove is reported, not fabricated as success.
            page.evaluate("""nativeFault=>{retireCamera();retireCamera();retireViewport();retireViewport();if(nativeFault)faultTarget.remove();}""",native_fault)
            assert page.evaluate('()=>!faultTarget._alg_graphs_dispose&&!faultTarget._alg_graphs_dispose_viewport&&!faultTarget._alg_graphs_submit_relayout')
        finally:page.evaluate('()=>restoreCleanupProbe()')
        caller=page.get_by_label('Independent viewport caller',exact=True)
        expect(caller).to_have_count(3);caller.last.fill('caller after failed removal')
        expect(caller.first).to_have_value('caller after failed removal')
        page.get_by_role('button',name='Close viewport graph',exact=True).first.click();expect(page.locator('[data-viewport-state]')).to_have_text('closed')
        expect(plot(page)).to_have_count(0);expect(caller).to_have_count(1)
        page.get_by_label('Independent viewport caller',exact=True).fill('caller after final close')
    report=tmp_path/'native-parent-removal.json'
    with pytest.raises(AssertionError,match='frontend'):recorder.finish(report)
    packet=json.loads(report.read_text(encoding='utf-8'));assert packet['closed'] and len(packet['errors'])==1
    assert packet['errors'][0]['event']=='pageerror'


@pytest.mark.parametrize('dimension',[2,3])
@pytest.mark.parametrize('retire_first',[False,True])
def test_native_work_stops_after_parent_removal_independent_of_adapter_lifetime(page,viewer_url,dimension,retire_first):
    """R97: native resize/render/completion work stays inert after removal, even after live retirement."""
    page.set_viewport_size(dict(width=2200,height=1200))
    page.goto(viewer_url+f'?ownership_probe=r92&dimension={dimension}');plot(page).first.wait_for()
    page.evaluate('()=>{window.nativeViews=('+_RENDERER_VIEWS+')();window.nativeTarget=nativeViews[0];}')
    page.wait_for_function('()=>nativeViews.length===2&&nativeViews.every(v=>v._plotInitialized&&!v._reacting)')
    page.evaluate("""retireFirst=>{
      const v=nativeTarget;window.nativeMethods=[v.plot,v.resize_layout];
      if(retireFirst){const initializer=Array.from(v.parent._child_views.values()).find(c=>c.model.data?.target===v.model);initializer.model.data.disposed=true;}
      window.nativeRelayout=Plotly.relayout;window.invalidNativeCalls=0;
      Plotly.relayout=function(el,...args){if(el===v.container&&!el._fullLayout)invalidNativeCalls++;return nativeRelayout.call(this,el,...args);};
      v._throttled_resize();v._throttled_resize();v.parent.model.children=v.parent.model.children.filter(m=>m!==v.model);
    }""",retire_first)
    try:
        page.wait_for_function('()=>nativeTarget.is_destroyed&&nativeTarget.abort_signal.aborted')
        result=page.evaluate("""async()=>{const v=nativeTarget;await v.plot();await v._apply_pending_updates();v.resize_layout();v._updateViewportProperty();v._install_callbacks();
          return {rendered:v._rendered,layout:!!v.container._fullLayout,invalid:invalidNativeCalls,stable:v.plot===nativeMethods[0]&&v.resize_layout===nativeMethods[1]};}""")
        assert result==dict(rendered=False,layout=False,invalid=0,stable=True)
    finally:page.evaluate('()=>{Plotly.relayout=nativeRelayout;}')
    page.get_by_role('button',name='Close viewport graph',exact=True).click();expect(plot(page)).to_have_count(0)
    page.get_by_label('Independent viewport caller',exact=True).fill('caller after native removal')


@pytest.mark.parametrize('dimension',[2,3])
@pytest.mark.parametrize('initial',[False,True],ids=['refresh','initial'])
def test_public_close_cancels_new_native_work_behind_active_render(page,viewer_url,dimension,initial):
    """R97: releasing an actual render after public close must not dispatch another Plotly render."""
    page.set_viewport_size(dict(width=2200,height=1200))
    if initial:
        page.add_init_script("""let library;Object.defineProperty(window,'Plotly',{configurable:true,get:()=>library,set:value=>{
          library=value;window.initialNativeNewPlot=value.newPlot;let held=false;
          value.newPlot=function(el,...args){const data=args[0]?.data??args[0];const result=initialNativeNewPlot.call(this,el,...args);
            if(!held&&Array.isArray(data)&&data.some(trace=>trace.meta?.alg_graphs?.layer==='nodes')){held=true;window.initialContainer=el;
              return Promise.resolve(result).then(()=>new Promise(resolve=>window.releaseInitialPlot=resolve));}return result;};
        }});""")
    page.goto(viewer_url+f'?ownership_probe=r92&dimension={dimension}')
    if initial:page.wait_for_function('()=>typeof releaseInitialPlot==="function"')
    else:plot(page).first.wait_for()
    page.evaluate('()=>{window.closeViews=('+_RENDERER_VIEWS+')();window.closeTarget=window.initialContainer?closeViews.find(v=>v.container===initialContainer):closeViews[0];}')
    if initial:page.wait_for_function('()=>closeTarget?._alg_graphs_native_lifecycle')
    else:page.wait_for_function('()=>closeViews.every(v=>v._plotInitialized&&!v._reacting)')
    page.evaluate("""initial=>{window.closeReact=Plotly.react;window.closePurge=Plotly.purge;window.closePurges=0;window.rendersAfterPurge=0;let held=initial;
      Plotly.purge=function(el,...args){if(el===closeTarget.container)closePurges++;return closePurge.call(this,el,...args);};
      Plotly.react=function(el,...args){if(el===closeTarget.container&&closePurges)rendersAfterPurge++;
       const result=closeReact.call(this,el,...args);if(el===closeTarget.container&&!held){held=true;return Promise.resolve(result).then(()=>new Promise(resolve=>window.releaseCloseRender=resolve));}return result;};
    }""",initial)
    try:
        if not initial:
            page.get_by_role('button',name='Refresh viewport graph',exact=True).click();page.wait_for_function('()=>typeof releaseCloseRender==="function"')
        page.get_by_role('button',name='Close viewport graph',exact=True).click();expect(page.locator('[data-viewport-state]')).to_have_text('closed')
        expect(plot(page)).to_have_count(0)
        page.evaluate('()=>{if(window.releaseInitialPlot)releaseInitialPlot();else releaseCloseRender();}')
        page.wait_for_function('()=>!closeTarget._reacting&&!closeTarget._plot_scheduled')
        result=page.evaluate('()=>({calls:rendersAfterPurge,purges:closePurges,connected:closeTarget.container.isConnected,layout:!!closeTarget.container._fullLayout})')
        assert result==dict(calls=0,purges=1,connected=False,layout=False)
    finally:page.evaluate('()=>{Plotly.react=closeReact;Plotly.purge=closePurge;if(window.releaseCloseRender)releaseCloseRender();if(window.releaseInitialPlot)releaseInitialPlot();if(window.initialNativeNewPlot)Plotly.newPlot=initialNativeNewPlot;}')
    page.get_by_label('Independent viewport caller',exact=True).fill('caller after held render close')



@pytest.mark.parametrize('dimension',[2,3])
@pytest.mark.parametrize('event',['wheel','plotly_relayout'])
@pytest.mark.parametrize('after_effect',[False,True])
def test_camera_retirement_retries_detach_and_old_callbacks_stay_inert(browser,viewer_url,frontend_error_recorder,tmp_path,dimension,event,after_effect):
    """R99: failed camera detach is retriable, and retained old callbacks cannot revive capture or publication."""
    from contextlib import closing
    with closing(browser.new_context(viewport=dict(width=2200,height=1200))) as context:
        recorder=frontend_error_recorder(context,'camera-retirement-negative');page=context.new_page()
        page.add_init_script("""window.cameraRetirementErrors=[];addEventListener('error',event=>cameraRetirementErrors.push(event.error?.message??event.message));""")
        page.goto(viewer_url+f'?ownership_probe=r92&dimension={dimension}');plot(page).first.wait_for()
        page.evaluate('()=>{window.cameraViews=('+_RENDERER_VIEWS+')();window.cameraTarget=cameraViews[0];window.cameraInitializers=cameraViews.map(v=>Array.from(v.parent._child_views.values()).find(c=>c.model.data?.target===v.model));}')
        page.wait_for_function('()=>cameraViews.length===2&&cameraViews.every(v=>v._alg_graphs_dispose&&!v._reacting)')
        page.evaluate("""options=>{
          const v=cameraTarget,el=v.container,name=options.event==='wheel'?'removeEventListener':'removeListener',remove=el[name];let armed=true;
          window.oldCameraRetire=v._alg_graphs_dispose;window.cameraPublications=0;
          v.model.properties.relayout_data.change.connect(()=>cameraPublications++);
          el[name]=function(event,...args){if(armed&&event===options.event){window.oldCameraCallback=args[0];if(options.after_effect)remove.call(this,event,...args);throw Error('expected camera retirement failure');}return remove.call(this,event,...args);};
          window.restoreCameraRemover=()=>{armed=false;el[name]=remove;};
          cameraInitializers[0].model.data.disposed=true;
        }""",dict(event=event,after_effect=after_effect))
        try:
            page.wait_for_function('()=>cameraRetirementErrors.length>=1')
            assert page.evaluate('()=>cameraTarget._alg_graphs_dispose===oldCameraRetire')
            result=page.evaluate("""()=>{let count=0,tracking=false;const raf=requestAnimationFrame;
              window.requestAnimationFrame=function(...args){if(tracking)count++;return raf.apply(this,args);};
              try{tracking=true;oldCameraCallback({'scene.camera':{}});}finally{tracking=false;window.requestAnimationFrame=raf;}
              cameraInitializers[0].model.data.disposed=false;for(const initializer of cameraInitializers)initializer.after_layout();
              return {scheduled:count,published:cameraPublications,blocked:cameraTarget._alg_graphs_dispose===oldCameraRetire};
            }""")
            assert result==dict(scheduled=0,published=0,blocked=True)
            page.evaluate('()=>{restoreCameraRemover();oldCameraRetire();oldCameraRetire();for(const initializer of cameraInitializers)initializer.after_layout();}')
            assert page.evaluate('()=>cameraTarget._alg_graphs_dispose&&cameraTarget._alg_graphs_dispose!==oldCameraRetire')
            assert page.evaluate("""()=>{const fresh=cameraTarget._alg_graphs_dispose,layout=cameraTarget._layout_data;
              oldCameraRetire();oldCameraCallback({'scene.camera':{}});
              return cameraTarget._alg_graphs_dispose===fresh&&cameraTarget._layout_data===layout;
            }""")
            if dimension==3:
                page.evaluate("()=>{cameraTarget.container.dispatchEvent(new Event('pointerdown'));cameraTarget.container.dispatchEvent(new Event('pointerup'));}")
                page.wait_for_function('()=>cameraPublications>0')
            page.get_by_role('button',name='Refresh viewport graph',exact=True).click()
            page.wait_for_function("()=>cameraViews.every(v=>{const size=v.container.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').marker.size;return typeof size==='number'?size===29:Array.from(size).every(n=>n===29);})")
        finally:page.evaluate('()=>restoreCameraRemover()')
        page.get_by_role('button',name='Close viewport graph',exact=True).click();expect(page.locator('[data-viewport-state]')).to_have_text('closed')
        expect(plot(page)).to_have_count(0);page.get_by_label('Independent viewport caller',exact=True).fill('caller after camera recovery')
    report=tmp_path/'camera-retirement.json'
    with pytest.raises(AssertionError,match='expected camera retirement failure'):recorder.finish(report)
    packet=json.loads(report.read_text(encoding='utf-8'));assert packet['closed'] and packet['errors']
    assert all(error['event']=='pageerror' and 'expected camera retirement failure' in error['message'] for error in packet['errors'])


@pytest.mark.parametrize('already_applied',[False,True])
def test_commit_phase_adapter_replacement_preserves_latest_viewport(page,viewer_url,already_applied):
    """R100: final publication can replace the adapter and accept a successor intent."""
    page.set_viewport_size(dict(width=2200,height=1200))
    page.goto(viewer_url+'?ownership_probe=r92&dimension=2');plot(page).first.wait_for()
    page.evaluate('()=>{window.commitViews=('+_RENDERER_VIEWS+')();window.commitTarget=commitViews[0];window.commitInit=Array.from(commitTarget.parent._child_views.values()).find(c=>c.model.data?.target===commitTarget.model);}')
    page.wait_for_function('()=>commitViews.length===2&&commitViews.every(v=>v._plotInitialized&&!v._reacting)')
    if already_applied:
        page.evaluate("async()=>{await Plotly.relayout(commitTarget.container,{'xaxis.range':[1,3]});}")
    page.evaluate("""()=>{window.commitObserved=false;window.commitCalls=0;window.originalCommitReact=Plotly.react;window.originalCommitRelayout=Plotly.relayout;
      let held=false;
      Plotly.react=function(el,...args){const result=originalCommitReact.call(this,el,...args);if(el===commitTarget.container&&!held){held=true;return Promise.resolve(result).then(()=>new Promise(resolve=>window.releaseCommitRender=resolve));}return result;};
      Plotly.relayout=function(el,payload,...args){if(el===commitTarget.container&&payload['xaxis.range'])commitCalls++;return originalCommitRelayout.call(this,el,payload,...args);};
    }""")
    try:
        page.get_by_role('button',name='Refresh viewport graph',exact=True).click();page.wait_for_function('()=>typeof releaseCommitRender==="function"')
        page.evaluate("""()=>{
          window.commitObserver=()=>{
            if(!commitObserved&&commitTarget._settingViewport&&JSON.stringify(commitTarget.model.viewport['xaxis.range'])==='[1,3]'){
              commitObserved=true;commitInit.model.data.disposed=true;commitInit.model.data.disposed=false;
              commitTarget.model.viewport={'xaxis.range':[7,9]};window.successorCommitChain=commitTarget._plot_promise;
            }
          };
          commitTarget.model.properties.viewport.change.connect(commitObserver);
          // Ensure a signal even when the native/model range is already [1,3].
          // Both intents wait behind the held render and coalesce before dispatch.
          commitTarget.model.viewport={'xaxis.range':[-2,0]};
          commitTarget.model.viewport={'xaxis.range':[1,3]};window.initialCommitChain=commitTarget._plot_promise;releaseCommitRender();
        }""")
        page.wait_for_function("()=>commitObserved&&!commitTarget._settingViewport&&JSON.stringify(commitTarget.container._fullLayout.xaxis.range)==='[7,9]'")
        result=page.evaluate("""async()=>{await Promise.all([initialCommitChain,successorCommitChain]);return {requested:commitTarget.model.viewport['xaxis.range'],display:commitTarget.container._fullLayout.xaxis.range,calls:commitCalls};}""")
        assert result['requested']==result['display']==[7,9] and result['calls']>=1
        page.evaluate("()=>{commitTarget.model.viewport={'xaxis.range':[9,11]};}")
        page.wait_for_function("()=>JSON.stringify(commitTarget.container._fullLayout.xaxis.range)==='[9,11]'&&!commitTarget._settingViewport")
    finally:
        page.evaluate('()=>{Plotly.react=originalCommitReact;Plotly.relayout=originalCommitRelayout;if(window.releaseCommitRender)releaseCommitRender();if(window.commitObserver)commitTarget.model.properties.viewport.change.disconnect(commitObserver);}')
    page.get_by_role('button',name='Close viewport graph',exact=True).click();expect(page.locator('[data-viewport-state]')).to_have_text('closed')
    expect(plot(page)).to_have_count(0);page.get_by_label('Independent viewport caller',exact=True).fill('caller after commit replacement')


@pytest.mark.parametrize('dimension',[2,3])
@pytest.mark.parametrize('kind',['relayout','restyle','mixed'])
@pytest.mark.parametrize('ending',['close','native'])
def test_active_native_pending_drain_cancels_remaining_work_on_removal(page,viewer_url,dimension,kind,ending):
    """R101: a drain already awaiting Plotly must not dispatch its next ordered operation after removal."""
    page.set_viewport_size(dict(width=2200,height=1200))
    page.goto(viewer_url+f'?ownership_probe=r92&dimension={dimension}');plot(page).first.wait_for()
    page.evaluate('()=>{window.drainViews=('+_RENDERER_VIEWS+')();window.drainTarget=drainViews[0];}')
    page.wait_for_function('()=>drainViews.length===2&&drainViews.every(v=>v._plotInitialized&&!v._reacting)')
    page.evaluate("""kind=>{
      window.drainRelayout=Plotly.relayout;window.drainRestyle=Plotly.restyle;window.drainPurge=Plotly.purge;
      window.drainAfterPurge=0;window.drainPurged=false;window.drainCalls=[];let held=false;
      for(const name of ['relayout','restyle']){const original=Plotly[name];Plotly[name]=function(el,...args){
        if(el!==drainTarget.container)return original.call(this,el,...args);
        drainCalls.push(name);if(name==='restyle'&&!held)window.firstDrainRestyleTraces=Array.from(args[1]);if(drainPurged)drainAfterPurge++;
        const result=original.call(this,el,...args);
        if(!held){held=true;return Promise.resolve(result).then(()=>new Promise(resolve=>window.releaseNativeDrain=resolve));}return result;
      };}
      Plotly.purge=function(el,...args){if(el===drainTarget.container)drainPurged=true;return drainPurge.call(this,el,...args);};
      const insertion=text=>({kind:'relayout',data:{'annotations[0]':{text,x:0,y:0,xref:'paper',yref:'paper',showarrow:false}}});
      const style={kind:'restyle',trace:0,data:{'marker.opacity':0.7}};
      // Item-array insertions remain ordered in Panel's native queue.
      drainTarget._pending_updates=kind==='relayout'?[insertion('first'),insertion('second')]:kind==='restyle'?[style,{kind:'restyle',trace:1,data:{'marker.opacity':0.8}},{kind:'restyle',trace:0,data:{'marker.size':19}}]:[insertion('before style'),style];
      window.activeNativeDrain=drainTarget._apply_pending_updates();
    }""",kind)
    try:
        page.wait_for_function('()=>typeof releaseNativeDrain==="function"')
        if kind=='restyle':assert page.evaluate('()=>firstDrainRestyleTraces')==[0,1]
        if ending=='native':
            page.evaluate('()=>{const v=drainTarget;v._alg_graphs_dispose();v._alg_graphs_dispose_viewport();v.parent.model.children=v.parent.model.children.filter(m=>m!==v.model);}')
            page.wait_for_function('()=>drainTarget.is_destroyed&&drainTarget.abort_signal.aborted')
        else:
            page.get_by_role('button',name='Close viewport graph',exact=True).click();expect(page.locator('[data-viewport-state]')).to_have_text('closed')
        result=page.evaluate('async()=>{releaseNativeDrain();await activeNativeDrain;return {calls:drainCalls,after:drainAfterPurge,aborted:drainTarget.abort_signal.aborted};}')
        assert result==dict(calls=['restyle' if kind=='restyle' else 'relayout'],after=0,aborted=True)
    finally:page.evaluate('()=>{Plotly.relayout=drainRelayout;Plotly.restyle=drainRestyle;Plotly.purge=drainPurge;if(window.releaseNativeDrain)releaseNativeDrain();}')
    if ending=='native':
        page.get_by_role('button',name='Refresh viewport graph',exact=True).click()
        page.get_by_role('button',name='Close viewport graph',exact=True).click();expect(page.locator('[data-viewport-state]')).to_have_text('closed')
    expect(plot(page)).to_have_count(0);page.get_by_label('Independent viewport caller',exact=True).fill('caller after native drain close')


@pytest.mark.parametrize('dimension',[2,3])
def test_native_pending_drain_rejection_is_observable_and_recovers(browser,viewer_url,frontend_error_recorder,tmp_path,dimension):
    """R101: lease cleanup must not consume an ignored native rejection, and later drains still work."""
    from contextlib import closing
    with closing(browser.new_context(viewport=dict(width=2200,height=1200))) as context:
        recorder=frontend_error_recorder(context,'native-drain-negative');page=context.new_page()
        page.goto(viewer_url+f'?ownership_probe=r92&dimension={dimension}');plot(page).first.wait_for()
        page.evaluate('()=>{window.rejectDrainViews=('+_RENDERER_VIEWS+')();window.rejectDrain=rejectDrainViews[0];window.nativeDrainErrors=[];addEventListener("unhandledrejection",event=>nativeDrainErrors.push(String(event.reason)));}')
        page.wait_for_function('()=>rejectDrainViews.every(v=>v._plotInitialized&&!v._reacting)')
        page.evaluate("""()=>{window.rejectDrainRelayout=Plotly.relayout;Plotly.relayout=function(el,...args){return el===rejectDrain.container?Promise.reject(Error('expected native pending failure')):rejectDrainRelayout.call(this,el,...args);};
          rejectDrain._pending_updates=[{kind:'relayout',data:{'annotations[0]':{text:'rejected',showarrow:false}}}];rejectDrain._apply_pending_updates();
        }""")
        try:page.wait_for_function('()=>nativeDrainErrors.length===1')
        finally:page.evaluate('()=>{Plotly.relayout=rejectDrainRelayout;}')
        page.evaluate("async()=>{rejectDrain._pending_updates=[{kind:'relayout',data:{'annotations[0]':{text:'recovered',showarrow:false}}}];await rejectDrain._apply_pending_updates();}")
        page.get_by_role('button',name='Refresh viewport graph',exact=True).click()
        page.get_by_role('button',name='Close viewport graph',exact=True).click();expect(page.locator('[data-viewport-state]')).to_have_text('closed')
        expect(plot(page)).to_have_count(0);page.get_by_label('Independent viewport caller',exact=True).fill('caller after native rejection')
    report=tmp_path/'native-drain-rejection.json'
    with pytest.raises(AssertionError,match='expected native pending failure'):recorder.finish(report)
    packet=json.loads(report.read_text(encoding='utf-8'));assert packet['closed'] and len(packet['errors'])==1


@pytest.mark.parametrize('already_applied',[False,True])
@pytest.mark.parametrize('nested',[False,True])
def test_same_adapter_commit_phase_preserves_latest_viewport(page,viewer_url,already_applied,nested):
    """R102: final publication accepts distinct same-adapter intent while suppressing only its own echo."""
    page.set_viewport_size(dict(width=2200,height=1200))
    page.goto(viewer_url+'?ownership_probe=r92&dimension=2');plot(page).first.wait_for()
    page.evaluate('()=>{window.commitViews=('+_RENDERER_VIEWS+')();window.commitTarget=commitViews[0];window.commitInit=Array.from(commitTarget.parent._child_views.values()).find(c=>c.model.data?.target===commitTarget.model);}')
    page.wait_for_function('()=>commitViews.length===2&&commitViews.every(v=>v._plotInitialized&&!v._reacting)')
    if already_applied:
        page.evaluate("async()=>{await Plotly.relayout(commitTarget.container,{'xaxis.range':[1,3]});}")
    page.evaluate("""()=>{window.commitObserved=false;window.commitCalls=0;window.originalCommitReact=Plotly.react;window.originalCommitRelayout=Plotly.relayout;
      let held=false;
      Plotly.react=function(el,...args){const result=originalCommitReact.call(this,el,...args);if(el===commitTarget.container&&!held){held=true;return Promise.resolve(result).then(()=>new Promise(resolve=>window.releaseCommitRender=resolve));}return result;};
      Plotly.relayout=function(el,payload,...args){if(el===commitTarget.container&&payload['xaxis.range'])commitCalls++;return originalCommitRelayout.call(this,el,payload,...args);};
    }""")
    try:
        page.get_by_role('button',name='Refresh viewport graph',exact=True).click();page.wait_for_function('()=>typeof releaseCommitRender==="function"')
        page.evaluate("""nested=>{
          window.commitObserver=()=>{
            if(!commitObserved&&commitTarget._settingViewport&&JSON.stringify(commitTarget.model.viewport['xaxis.range'])==='[1,3]'){
              commitObserved=true;
              commitTarget.model.viewport={'xaxis.range':[7,9]};if(nested)commitTarget.model.viewport={'xaxis.range':[11,13]};window.successorCommitChain=commitTarget._plot_promise;
            }
          };
          commitTarget.model.properties.viewport.change.connect(commitObserver);
          // Ensure a signal even when the native/model range is already [1,3].
          // Both intents wait behind the held render and coalesce before dispatch.
          commitTarget.model.viewport={'xaxis.range':[-2,0]};
          commitTarget.model.viewport={'xaxis.range':[1,3]};window.initialCommitChain=commitTarget._plot_promise;releaseCommitRender();
        }""",nested)
        page.wait_for_function("()=>commitObserved&&!commitTarget._settingViewport&&JSON.stringify(commitTarget.container._fullLayout.xaxis.range)===JSON.stringify(commitTarget.model.viewport['xaxis.range'])")
        result=page.evaluate("""async()=>{await Promise.all([initialCommitChain,successorCommitChain]);return {requested:commitTarget.model.viewport['xaxis.range'],display:commitTarget.container._fullLayout.xaxis.range,calls:commitCalls};}""")
        assert result['requested']==result['display']==([11,13] if nested else [7,9]) and result['calls']>=1
        page.evaluate("()=>{commitTarget.model.viewport={'xaxis.range':[9,11]};}")
        page.wait_for_function("()=>JSON.stringify(commitTarget.container._fullLayout.xaxis.range)==='[9,11]'&&!commitTarget._settingViewport")
    finally:
        page.evaluate('()=>{Plotly.react=originalCommitReact;Plotly.relayout=originalCommitRelayout;if(window.releaseCommitRender)releaseCommitRender();if(window.commitObserver)commitTarget.model.properties.viewport.change.disconnect(commitObserver);}')
    page.get_by_role('button',name='Close viewport graph',exact=True).click();expect(page.locator('[data-viewport-state]')).to_have_text('closed')
    expect(plot(page)).to_have_count(0);page.get_by_label('Independent viewport caller',exact=True).fill('caller after commit replacement')



@pytest.mark.parametrize('dimension',[2,3])
def test_owned_prewarm_native_work_stops_after_gui_close(page,viewer_url,dimension):
    """R102 validation follow-up: the hidden GUI-owned prewarm renderer must obey terminal work cancellation too."""
    page.goto(viewer_url+f'?ownership_probe=r92&dimension={dimension}');plot(page).first.wait_for()
    page.evaluate("""()=>{const seen=new Set(),result=[];const visit=v=>{if(!v||seen.has(v))return;seen.add(v);
      if(v.container?.data?.some(t=>t.name==='__prewarm__'))result.push(v);
      const children=typeof v.children==='function'?v.children():(v.child_views??v._child_views??[]);
      for(const child of (typeof children.values==='function'?children.values():(Symbol.iterator in Object(children)?children:Object.values(children))))visit(child);
    };Bokeh.index.roots.forEach(visit);window.prewarmViews=result;window.prewarmTarget=result[0];}""")
    page.wait_for_function('()=>prewarmViews.length===1&&prewarmTarget._plotInitialized&&!prewarmTarget._reacting')
    page.evaluate("""()=>{window.prewarmRelayout=Plotly.relayout;window.prewarmReact=Plotly.react;window.prewarmNewPlot=Plotly.newPlot;window.prewarmDispatch=0;
      for(const name of ['relayout','react','newPlot']){const original=Plotly[name];Plotly[name]=function(el,...args){if(el===prewarmTarget.container)prewarmDispatch++;return original.call(this,el,...args);};}
      window.beforePrewarmClose=prewarmDispatch;
    }""")
    try:
        page.get_by_role('button',name='Close viewport graph',exact=True).click();expect(page.locator('[data-viewport-state]')).to_have_text('closed')
        result=page.evaluate("""async()=>{const before=prewarmDispatch;prewarmTarget.resize_layout();await prewarmTarget.plot();await prewarmTarget._apply_pending_updates();
          return {after:prewarmDispatch-before,layout:!!prewarmTarget.container._fullLayout,destroyed:prewarmTarget.is_destroyed};}""")
        assert result==dict(after=0,layout=False,destroyed=True)
    finally:page.evaluate('()=>{Plotly.relayout=prewarmRelayout;Plotly.react=prewarmReact;Plotly.newPlot=prewarmNewPlot;}')
    page.get_by_label('Independent viewport caller',exact=True).fill('caller after prewarm close')


@pytest.mark.parametrize('dimension',[2,3])
@pytest.mark.parametrize('event',['wheel','plotly_relayouting'])
@pytest.mark.parametrize('mode',['throw_before','throw_after','retire_before','retire_after'])
def test_camera_installation_rolls_back_every_acquired_resource(page,viewer_url,dimension,event,mode):
    """R103: a failed/cancelled registration leaves no unowned callback; a later install and controls recover."""
    page.set_viewport_size(dict(width=2200,height=1200))
    page.goto(viewer_url+f'?ownership_probe=r92&dimension={dimension}');plot(page).first.wait_for()
    page.evaluate('()=>{window.installViews=('+_RENDERER_VIEWS+')();window.installTarget=installViews[0];window.installInit=Array.from(installTarget.parent._child_views.values()).find(v=>v.model.data?.target===installTarget.model);}')
    page.wait_for_function('()=>installViews.length===2&&installViews.every(v=>v._plotInitialized&&!v._reacting&&v._alg_graphs_dispose)')
    result=page.evaluate("""options=>{
      const v=installTarget,el=v.container;v._alg_graphs_dispose();
      const add=el.addEventListener,remove=el.removeEventListener,on=el.on;
      window.failedCameraCallbacks=new Set();window.installDOM=new Map();window.installPublications=0;
      v.model.properties.relayout_data.change.connect(()=>installPublications++);
      let armed=true;
      const attempt=(event,fn,action)=>{
        failedCameraCallbacks.add(fn);
        if(!armed||event!==options.event)return action();armed=false;
        if(options.mode.endsWith('after'))action();
        if(options.mode.startsWith('throw'))throw Error('expected camera acquisition failure');
        v._alg_graphs_dispose();
        if(options.mode.endsWith('before'))action();
      };
      el.addEventListener=function(event,fn,...args){return attempt(event,fn,()=>{if(!installDOM.has(event))installDOM.set(event,new Set());installDOM.get(event).add(fn);return add.call(this,event,fn,...args);});};
      el.removeEventListener=function(event,fn,...args){installDOM.get(event)?.delete(fn);return remove.call(this,event,fn,...args);};
      el.on=function(event,fn,...args){return attempt(event,fn,()=>on.call(this,event,fn,...args));};
      window.restoreInstallProvider=()=>{el.addEventListener=add;el.removeEventListener=remove;el.on=on;};
      let error;try{installInit.after_layout();}catch(e){error=e.message;}
      let frames=0;const raf=requestAnimationFrame;window.requestAnimationFrame=function(...args){frames++;return raf.apply(this,args);};
      try{for(const callback of failedCameraCallbacks)callback({'scene.camera':{}});}finally{window.requestAnimationFrame=raf;}
      return {error,helper:!!v._alg_graphs_dispose,marker:!!v._alg_graphs_camera_layout,listeners:[...installDOM.values()].reduce((n,s)=>n+s.size,0),frames,published:installPublications};
    }""",dict(event=event,mode=mode))
    try:
        assert result==dict(error='expected camera acquisition failure' if mode.startswith('throw') else 'Camera adapter retired during installation',helper=False,marker=False,listeners=0,frames=0,published=0)
        page.evaluate('()=>{restoreInstallProvider();installInit.after_layout();}')
        assert page.evaluate('()=>typeof installTarget._alg_graphs_dispose==="function"')
        if dimension==3:
            page.evaluate("()=>{installTarget.container.dispatchEvent(new Event('pointerdown'));installTarget.container.dispatchEvent(new Event('pointerup'));}")
            page.wait_for_function('()=>installPublications>0')
        page.get_by_role('button',name='Refresh viewport graph',exact=True).click()
        page.wait_for_function("()=>installViews.every(v=>{const size=v.container.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').marker.size;return typeof size==='number'?size===29:Array.from(size).every(n=>n===29);})")
    finally:page.evaluate('()=>restoreInstallProvider()')
    page.get_by_role('button',name='Close viewport graph',exact=True).click();expect(page.locator('[data-viewport-state]')).to_have_text('closed')
    assert page.evaluate("""()=>{let frames=0;const raf=requestAnimationFrame;window.requestAnimationFrame=function(...args){frames++;return raf.apply(this,args);};
      try{for(const callback of failedCameraCallbacks)callback({'scene.camera':{}});}finally{window.requestAnimationFrame=raf;}return frames===0;}""")
    expect(plot(page)).to_have_count(0);page.get_by_label('Independent viewport caller',exact=True).fill('caller after transactional camera recovery')


@pytest.mark.parametrize('dimension',[2,3])
def test_camera_installation_preserves_setup_and_rollback_failures_for_retry(page,viewer_url,dimension):
    """R103: both exact failures stay observable and incomplete rollback blocks replacement until retry."""
    page.goto(viewer_url+f'?ownership_probe=r92&dimension={dimension}');plot(page).first.wait_for()
    page.evaluate('()=>{window.rollbackViews=('+_RENDERER_VIEWS+')();window.rollbackTarget=rollbackViews[0];window.rollbackInit=Array.from(rollbackTarget.parent._child_views.values()).find(v=>v.model.data?.target===rollbackTarget.model);}')
    page.wait_for_function('()=>rollbackViews.every(v=>v._plotInitialized&&!v._reacting&&v._alg_graphs_dispose)')
    result=page.evaluate("""()=>{const v=rollbackTarget,el=v.container;v._alg_graphs_dispose();const on=el.on,remove=el.removeEventListener;
      window.setupFailure=Error('expected setup failure');window.rollbackFailure=Error('expected rollback failure');let failSetup=true,failRollback=true;
      el.on=function(...args){const value=on.apply(this,args);if(failSetup){failSetup=false;throw setupFailure;}return value;};
      el.removeEventListener=function(event,...args){if(event==='wheel'&&failRollback){failRollback=false;throw rollbackFailure;}return remove.call(this,event,...args);};
      window.restoreRollbackProvider=()=>{el.on=on;el.removeEventListener=remove;};
      let exact=false;try{rollbackInit.after_layout();}catch(error){exact=error.errors?.[0]===setupFailure&&error.errors?.[1]===rollbackFailure;}
      window.pendingCameraRollback=v._alg_graphs_dispose;rollbackInit.after_layout();
      return {exact,pending:typeof pendingCameraRollback==='function',blocked:v._alg_graphs_dispose===pendingCameraRollback};
    }""")
    try:
        assert result==dict(exact=True,pending=True,blocked=True)
        page.evaluate('()=>{restoreRollbackProvider();pendingCameraRollback();pendingCameraRollback();rollbackInit.after_layout();}')
        assert page.evaluate('()=>rollbackTarget._alg_graphs_dispose&&rollbackTarget._alg_graphs_dispose!==pendingCameraRollback')
        page.get_by_role('button',name='Refresh viewport graph',exact=True).click()
        page.get_by_role('button',name='Close viewport graph',exact=True).click();expect(page.locator('[data-viewport-state]')).to_have_text('closed')
    finally:page.evaluate('()=>restoreRollbackProvider()')
    expect(plot(page)).to_have_count(0);page.get_by_label('Independent viewport caller',exact=True).fill('caller after rollback retry')


@pytest.mark.parametrize('dimension',[2,3])
@pytest.mark.parametrize(('route','timing'),[('explicit','none'),('explicit','before'),('explicit','after'),('framework','none')])
def test_camera_cleanup_joins_reentrant_requests_and_later_retry(page,viewer_url,dimension,route,timing):
    """R104: cleanup interposition cannot recursively detach or lose a later retry/owner."""
    page.set_viewport_size(dict(width=2200,height=1200))
    page.goto(viewer_url+f'?ownership_probe=r92&dimension={dimension}');plot(page).first.wait_for()
    page.evaluate('()=>{window.reentrantViews=('+_RENDERER_VIEWS+')();window.reentrantTarget=reentrantViews[0];window.reentrantInit=Array.from(reentrantTarget.parent._child_views.values()).find(v=>v.model.data?.target===reentrantTarget.model);}')
    page.wait_for_function('()=>reentrantViews.every(v=>v._plotInitialized&&!v._reacting&&v._alg_graphs_dispose)')
    page.evaluate("""timing=>{const v=reentrantTarget,el=v.container,remove=el.removeEventListener;
      window.reentrantRetire=v._alg_graphs_dispose;window.reentrantFault=Error('expected reentrant detach failure');
      window.reentrantDetachCalls=0;window.reentrantWheel=null;let failed=false;
      el.removeEventListener=function(event,fn,...args){
        if(event!=='wheel'||(reentrantWheel&&fn!==reentrantWheel))return remove.call(this,event,fn,...args);
        reentrantWheel??=fn;reentrantDetachCalls++;reentrantRetire();
        if(timing==='before'&&!failed){failed=true;throw reentrantFault;}
        const result=remove.call(this,event,fn,...args);
        if(timing==='after'&&!failed){failed=true;throw reentrantFault;}return result;
      };
      window.restoreReentrantProvider=()=>{el.removeEventListener=remove;};
    }""",timing)
    try:
        if route=='framework':
            page.get_by_role('button',name='Close viewport graph',exact=True).click();expect(page.locator('[data-viewport-state]')).to_have_text('closed')
            assert page.evaluate('()=>reentrantDetachCalls===1&&!reentrantTarget._alg_graphs_dispose&&reentrantTarget.abort_signal.aborted')
        else:
            result=page.evaluate("""()=>{let exact=false,failed=false;try{reentrantRetire();}catch(error){failed=true;exact=error===reentrantFault;}return {failed,exact,calls:reentrantDetachCalls};}""")
            assert result==dict(failed=timing!='none',exact=timing!='none',calls=1)
            page.evaluate('()=>{reentrantRetire();reentrantRetire();}')
            assert page.evaluate('()=>reentrantDetachCalls')==(1 if timing=='none' else 2)
            page.evaluate('()=>{restoreReentrantProvider();reentrantInit.after_layout();}')
            assert page.evaluate('()=>reentrantTarget._alg_graphs_dispose&&reentrantTarget._alg_graphs_dispose!==reentrantRetire')
            page.get_by_role('button',name='Refresh viewport graph',exact=True).click()
            page.get_by_role('button',name='Close viewport graph',exact=True).click();expect(page.locator('[data-viewport-state]')).to_have_text('closed')
        assert page.evaluate("""()=>{let count=0;const raf=requestAnimationFrame;window.requestAnimationFrame=function(...args){count++;return raf.apply(this,args);};
          try{reentrantRetire();reentrantWheel();}finally{window.requestAnimationFrame=raf;}return count===0;}""")
    finally:page.evaluate('()=>restoreReentrantProvider()')
    expect(plot(page)).to_have_count(0);page.get_by_label('Independent viewport caller',exact=True).fill('caller after reentrant cleanup')


@pytest.mark.parametrize('policy',['continuous','mouseup','throttle'])
@pytest.mark.parametrize('observer_mode',['intent','nested','replace','error'])
def test_native_viewport_publication_preserves_intent_and_recovery(page,viewer_url,policy,observer_mode):
    """R105: actual Plotly publication accepts nested intent and an observer error cannot strand the flag."""
    page.goto(viewer_url+'?ownership_probe=r92&dimension=2');plot(page).first.wait_for()
    page.evaluate('()=>{window.nativeViews=('+_RENDERER_VIEWS+')();window.nativeTarget=nativeViews[0];}')
    page.wait_for_function('()=>nativeViews.length===2&&nativeViews.every(v=>v._plotInitialized&&!v._reacting&&v._alg_graphs_dispose_viewport)')
    result=page.evaluate("""async options=>{const v=nativeTarget,error=Error('expected native observer failure');let seen=false,exact=false;
      v.model.viewport_update_throttle=10000;v.model.viewport_update_policy=options.policy;
      const observer=()=>{if(!seen&&v._settingViewport&&JSON.stringify(v.model.viewport['xaxis.range'])==='[1,3]'){
        seen=true;if(options.mode==='error')throw error;
        if(options.mode==='replace'){
          v._alg_graphs_dispose();v._alg_graphs_dispose_viewport();
          Array.from(v.parent._child_views.values()).find(c=>c.model.data?.target===v.model).after_layout();
        }
        v.model.viewport={'xaxis.range':[7,9]};
        if(options.mode==='nested')v.model.viewport={'xaxis.range':[11,13]};}};
      v.model.properties.viewport.change.connect(observer);
      try{await Plotly.relayout(v.container,{'xaxis.range':[1,3]});}catch(e){if(e!==error)throw e;exact=true;}
      finally{v.model.properties.viewport.change.disconnect(observer);}
      if(options.mode==='error')v.model.viewport={'xaxis.range':[7,9]};
      await Promise.all(nativeViews.map(v=>v._plot_promise));
      return {seen,exact,setting:!!v._settingViewport,model:v.model.viewport['xaxis.range'],display:v.container._fullLayout.xaxis.range};
    }""",dict(policy=policy,mode=observer_mode))
    expected=[11,13] if observer_mode=='nested' else [7,9]
    assert result==dict(seen=True,exact=observer_mode=='error',setting=False,model=expected,display=expected)
    page.get_by_role('button',name='Refresh viewport graph',exact=True).click()
    page.get_by_role('button',name='Close viewport graph',exact=True).click();expect(page.locator('[data-viewport-state]')).to_have_text('closed')
    page.get_by_label('Independent viewport caller',exact=True).fill('native publication recovered')


def test_native_viewport_throttle_cancelled_on_public_close(page,viewer_url):
    """R105: closing the owner cancels the real native trailing timer and its saved callback is inert."""
    page.goto(viewer_url+'?ownership_probe=r92&dimension=2');plot(page).first.wait_for()
    page.evaluate('()=>{window.nativeViews=('+_RENDERER_VIEWS+')();window.nativeTarget=nativeViews[0];}')
    page.wait_for_function('()=>nativeViews.length===2&&nativeViews.every(v=>v._plotInitialized&&!v._reacting&&v._alg_graphs_dispose_viewport)')
    page.evaluate("""async()=>{const v=nativeTarget;v.model.viewport_update_throttle=10000;v.model.viewport_update_policy='throttle';
      await Plotly.relayout(v.container,{'xaxis.range':[1,3]});await Promise.all(nativeViews.map(v=>v._plot_promise));
      window.nativeSet=setTimeout;window.nativeClear=clearTimeout;window.nativeTimer=null;window.nativeCancelled=false;
      window.setTimeout=function(callback,delay,...args){const id=nativeSet(callback,delay,...args);if(delay>=9000&&delay<=10000)nativeTimer={id,callback,args};return id;};
      window.clearTimeout=function(id){if(nativeTimer?.id===id)nativeCancelled=true;return nativeClear(id);};
      try{await Plotly.relayout(v.container,{'xaxis.range':[7,9]});}finally{window.setTimeout=nativeSet;}
    }""")
    try:
        assert page.evaluate('()=>!!nativeTimer')
        page.get_by_role('button',name='Close viewport graph',exact=True).click();expect(page.locator('[data-viewport-state]')).to_have_text('closed')
        result=page.evaluate("""()=>{const before=JSON.stringify(nativeTarget.model.viewport);nativeTimer.callback(...nativeTimer.args);
          return {cancelled:nativeCancelled,inert:JSON.stringify(nativeTarget.model.viewport)===before,aborted:nativeTarget.abort_signal.aborted};}""")
        assert result==dict(cancelled=True,inert=True,aborted=True)
    finally:page.evaluate('()=>{window.setTimeout=nativeSet;window.clearTimeout=nativeClear;if(nativeTimer)nativeClear(nativeTimer.id);}')
    page.get_by_label('Independent viewport caller',exact=True).fill('caller after throttle cancellation')


@pytest.mark.parametrize('dimension',[2,3])
@pytest.mark.parametrize('timing',['none','before','after'])
def test_viewport_cleanup_joins_reentrant_restoration_and_retry(page,viewer_url,dimension,timing):
    """R106: uncapped native restoration reentry joins once, preserves exact failures and allows fresh controls."""
    page.set_viewport_size(dict(width=2200,height=1200))
    page.goto(viewer_url+f'?ownership_probe=r92&dimension={dimension}');plot(page).first.wait_for()
    page.evaluate('()=>{window.cleanupViews=('+_RENDERER_VIEWS+')();window.cleanupTarget=cleanupViews[0];window.cleanupInit=Array.from(cleanupTarget.parent._child_views.values()).find(v=>v.model.data?.target===cleanupTarget.model);}')
    page.wait_for_function('()=>cleanupViews.length===2&&cleanupViews.every(v=>v._plotInitialized&&!v._reacting&&v._alg_graphs_dispose_viewport)')
    result=page.evaluate("""timing=>{const v=cleanupTarget;v._alg_graphs_dispose();
      const retire=v._alg_graphs_dispose_viewport,error=Error('expected viewport restore failure');
      let value=v._updateViewportFromProperty,calls=0,armed=true,exact=false;
      Object.defineProperty(v,'_updateViewportFromProperty',{configurable:true,get:()=>value,set:next=>{
        calls++;retire();if(armed&&timing==='before'){armed=false;throw error;}
        value=next;if(armed&&timing==='after'){armed=false;throw error;}
      }});
      try{try{retire();}catch(e){if(e!==error)throw e;exact=true;}const first=calls;retire();retire();
        return {first,total:calls,exact,helper:!!v._alg_graphs_dispose_viewport};
      }finally{Object.defineProperty(v,'_updateViewportFromProperty',{value,writable:true,configurable:true});retire();cleanupInit.after_layout();}
    }""",timing)
    assert result==dict(first=1,total=2 if timing=='before' else 1,exact=timing!='none',helper=False)
    assert page.evaluate('()=>typeof cleanupTarget._alg_graphs_dispose_viewport==="function"')
    page.get_by_role('button',name='Refresh viewport graph',exact=True).click()
    page.wait_for_function("()=>cleanupViews.every(v=>{const size=v.container.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').marker.size;return typeof size==='number'?size===29:Array.from(size).every(n=>n===29);})")
    page.get_by_role('button',name='Close viewport graph',exact=True).click();expect(page.locator('[data-viewport-state]')).to_have_text('closed')
    expect(plot(page)).to_have_count(0);page.get_by_label('Independent viewport caller',exact=True).fill('caller after viewport retry')


@pytest.mark.parametrize('dimension',[2,3])
@pytest.mark.parametrize('binding',['remove','_alg_graphs_submit_relayout'])
@pytest.mark.parametrize('timing',['before','after','retire_before','retire_after'])
def test_viewport_installation_is_transactional_and_retryable(page,viewer_url,dimension,binding,timing):
    """R107: the actual viewport-only initializer rolls back partial effects and never captures an orphan on retry."""
    page.set_viewport_size(dict(width=2200,height=1200))
    page.goto(viewer_url+f'?ownership_probe=r92&dimension={dimension}');plot(page).first.wait_for()
    page.evaluate('()=>{window.transactionViews=('+_RENDERER_VIEWS+')();window.transactionTarget=transactionViews[0];window.transactionInit=Array.from(transactionTarget.parent._child_views.values()).find(v=>v.model.data?.target===transactionTarget.model);}')
    page.wait_for_function('()=>transactionViews.length===2&&transactionViews.every(v=>v._plotInitialized&&!v._reacting&&v._alg_graphs_dispose_viewport)')
    result=page.evaluate("""async options=>{const v=transactionTarget;v._alg_graphs_dispose();v._alg_graphs_dispose_viewport();
      const originalUpdate=v._updateViewportFromProperty,originalRemove=v.remove,originalSubmit=v._alg_graphs_submit_relayout,error=Error('expected viewport acquisition failure');
      let value=v[options.binding],update=originalUpdate,armed=true,attempted,exact=false;
      Object.defineProperty(v,'_updateViewportFromProperty',{configurable:true,get:()=>update,set:next=>{if(next!==originalUpdate)attempted=next;update=next;}});
      Object.defineProperty(v,options.binding,{configurable:true,get:()=>value,set:next=>{
        if(!armed){value=next;return;}armed=false;if(options.timing.endsWith('after'))value=next;
        if(options.timing.startsWith('retire')){v._alg_graphs_dispose_viewport();if(options.timing.endsWith('before'))value=next;}
        else throw error;
      }});
      const payload=options.dimension===2?{'xaxis.range':[2,4]}:{'scene.camera.eye.x':1.6};
      try{transactionInit.model.data.relayout_request={sequence:900,payload};}
      catch(e){if(options.timing.startsWith('retire')){if(!e.message.includes('retired during installation'))throw e;exact=true;}else{if(e!==error)throw e;exact=true;}}
      const restored=update===originalUpdate&&v.remove===originalRemove&&v._alg_graphs_submit_relayout===originalSubmit;
      const missing=!v._alg_graphs_dispose_viewport;
      Object.defineProperty(v,options.binding,{value,writable:true,configurable:true});
      Object.defineProperty(v,'_updateViewportFromProperty',{value:update,writable:true,configurable:true});
      const original=Plotly.relayout;let calls=0;
      Plotly.relayout=function(el,...args){if(el===v.container)calls++;return original.call(this,el,...args);};
      try{
        if(attempted)await attempted.call(v);const inert=calls===0;
        transactionInit.model.data.disposed=true;transactionInit.model.data.disposed=false;
        await v._plot_promise;const accepted=v._updateViewportFromProperty;
        transactionInit.model.data.disposed=true;
        const retryRestored=v._updateViewportFromProperty===originalUpdate,before=calls;
        await accepted.call(v);const successorInert=calls===before;
        transactionInit.model.data.disposed=false;await v._plot_promise;transactionInit.after_layout();
        return {exact,restored,missing,inert,retryRestored,successorInert,ready:v._alg_graphs_dispose_viewport?.ready===true&&v._alg_graphs_dispose_viewport.submit===v._alg_graphs_submit_relayout};
      }finally{Plotly.relayout=original;}
    }""",dict(dimension=dimension,binding=binding,timing=timing))
    assert result==dict(exact=True,restored=True,missing=True,inert=True,retryRestored=True,successorInert=True,ready=True)
    page.get_by_role('button',name='Refresh viewport graph',exact=True).click()
    page.wait_for_function("()=>transactionViews.every(v=>{const size=v.container.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').marker.size;return typeof size==='number'?size===29:Array.from(size).every(n=>n===29);})")
    page.get_by_role('button',name='Close viewport graph',exact=True).click();expect(page.locator('[data-viewport-state]')).to_have_text('closed')
    expect(plot(page)).to_have_count(0);page.get_by_label('Independent viewport caller',exact=True).fill('caller after viewport acquisition recovery')


@pytest.mark.parametrize('dimension',[2,3])
def test_viewport_installation_keeps_setup_and_rollback_errors_for_retry(page,viewer_url,dimension):
    """R107: exact setup/rollback failures and incomplete ownership survive until a later explicit retry."""
    page.goto(viewer_url+f'?ownership_probe=r92&dimension={dimension}');plot(page).first.wait_for()
    page.evaluate('()=>{window.rollbackViews=('+_RENDERER_VIEWS+')();window.rollbackTarget=rollbackViews[0];window.rollbackInit=Array.from(rollbackTarget.parent._child_views.values()).find(v=>v.model.data?.target===rollbackTarget.model);}')
    page.wait_for_function('()=>rollbackViews.length===2&&rollbackViews.every(v=>v._plotInitialized&&!v._reacting&&v._alg_graphs_dispose_viewport)')
    result=page.evaluate("""async()=>{const v=rollbackTarget;v._alg_graphs_dispose();v._alg_graphs_dispose_viewport();
      const originalUpdate=v._updateViewportFromProperty,originalRemove=v.remove,setup=Error('expected viewport setup failure'),rollback=Error('expected viewport rollback failure');
      let forwarded=0;v._alg_graphs_submit_relayout=()=>{forwarded++;};
      let update=originalUpdate,remove=originalRemove,setupArmed=true,rollbackArmed=true,exact=false;
      Object.defineProperty(v,'_updateViewportFromProperty',{configurable:true,get:()=>update,set:next=>{if(next===originalUpdate&&rollbackArmed){rollbackArmed=false;throw rollback;}update=next;}});
      Object.defineProperty(v,'remove',{configurable:true,get:()=>remove,set:next=>{if(setupArmed){setupArmed=false;throw setup;}remove=next;}});
      try{rollbackInit.model.data.relayout_request={sequence:901,payload:{}};}catch(e){exact=e.errors?.[0]===setup&&e.errors?.[1]===rollback;if(!exact)throw e;}
      const pending=v._alg_graphs_dispose_viewport;rollbackInit.model.data.relayout_request={sequence:902,payload:{}};
      const blocked=v._alg_graphs_dispose_viewport===pending;
      Object.defineProperty(v,'_updateViewportFromProperty',{value:update,writable:true,configurable:true});
      Object.defineProperty(v,'remove',{value:remove,writable:true,configurable:true});
      pending();pending();const restored=v._updateViewportFromProperty===originalUpdate;
      rollbackInit.model.data.relayout_request={sequence:903,payload:{}};await v._plot_promise;rollbackInit.after_layout();
      return {exact,blocked,restored,forwarded,successor:v._alg_graphs_dispose_viewport!==pending&&v._alg_graphs_dispose_viewport.ready===true};
    }""")
    assert result==dict(exact=True,blocked=True,restored=True,forwarded=0,successor=True)
    page.get_by_role('button',name='Refresh viewport graph',exact=True).click()
    page.get_by_role('button',name='Close viewport graph',exact=True).click();expect(page.locator('[data-viewport-state]')).to_have_text('closed')
    expect(plot(page)).to_have_count(0);page.get_by_label('Independent viewport caller',exact=True).fill('caller after rollback retry')


@pytest.mark.parametrize('replacement',[False,True])
def test_viewport_intent_newer_request_supersedes_native_trailing_callback(page,viewer_url,replacement):
    """R108: an actual older native timer cannot overwrite a completed newer request across shared roots."""
    page.goto(viewer_url+'?ownership_probe=r92&dimension=2');plot(page).first.wait_for()
    page.evaluate('()=>{window.intentViews=('+_RENDERER_VIEWS+')();window.intentTarget=intentViews[0];window.intentInit=Array.from(intentTarget.parent._child_views.values()).find(v=>v.model.data?.target===intentTarget.model);}')
    page.wait_for_function('()=>intentViews.length===2&&intentViews.every(v=>v._plotInitialized&&!v._reacting&&!v._plot_scheduled&&v._alg_graphs_dispose_viewport)')
    result=page.evaluate("""async replacement=>{const v=intentTarget;v.model.viewport_update_throttle=10000;v.model.viewport_update_policy='throttle';
      await Plotly.relayout(v.container,{'xaxis.range':[1,3]});await Promise.all(intentViews.map(v=>v._plot_promise));
      const set=window.setTimeout,clear=window.clearTimeout;let timer,cancelled=false;
      window.setTimeout=function(fn,delay,...args){const id=set(fn,delay,...args);if(delay>=9000&&delay<=10000)timer={id,fn,args};return id;};
      window.clearTimeout=function(id){if(timer?.id===id)cancelled=true;return clear(id);};
      try{await Plotly.relayout(v.container,{'xaxis.range':[7,9]});if(!timer)throw Error('Native trailing timer missing');
        if(replacement){v._alg_graphs_dispose();v._alg_graphs_dispose_viewport();intentInit.model.data.disposed=true;intentInit.model.data.disposed=false;intentInit.after_layout();}
        v.model.viewport={'xaxis.range':[11,13]};await Promise.all(intentViews.map(v=>v._plot_promise));
        clear(timer.id);if(!cancelled)timer.fn(...timer.args);await Promise.all(intentViews.map(v=>v._plot_promise));
        return {model:v.model.viewport['xaxis.range'],displays:intentViews.map(v=>v.container._fullLayout.xaxis.range),setting:!!v._settingViewport};
      }finally{window.setTimeout=set;window.clearTimeout=clear;if(timer)clear(timer.id);}
    }""",replacement)
    assert result==dict(model=[11,13],displays=[[11,13],[11,13]],setting=False)
    page.get_by_role('button',name='Refresh viewport graph',exact=True).click()
    page.get_by_role('button',name='Close viewport graph',exact=True).click();expect(page.locator('[data-viewport-state]')).to_have_text('closed')
    page.get_by_label('Independent viewport caller',exact=True).fill('caller after superseded native timer')


@pytest.mark.parametrize('policy',['continuous','mouseup','throttle'])
@pytest.mark.parametrize('replacement',[False,True])
def test_viewport_intent_native_observation_survives_owned_completion(page,viewer_url,policy,replacement):
    """R108: newer native input is retained during older owned completion and reconciled on both roots."""
    page.goto(viewer_url+'?ownership_probe=r92&dimension=2');plot(page).first.wait_for()
    page.evaluate('()=>{window.intentViews=('+_RENDERER_VIEWS+')();window.intentTarget=intentViews[0];window.intentInit=Array.from(intentTarget.parent._child_views.values()).find(v=>v.model.data?.target===intentTarget.model);}')
    page.wait_for_function('()=>intentViews.length===2&&intentViews.every(v=>v._plotInitialized&&!v._reacting&&!v._plot_scheduled&&v._alg_graphs_dispose_viewport)')
    page.evaluate("""policy=>{intentTarget.model.viewport_update_policy=policy;window.intentRelayout=Plotly.relayout;let held=false;
      Plotly.relayout=function(el,payload,...args){const result=intentRelayout.call(this,el,payload,...args);
        if(el===intentTarget.container&&payload._update_from_property&&!held){held=true;return Promise.resolve(result).then(()=>new Promise(resolve=>window.releaseIntent=resolve));}return result;};
      intentTarget.model.viewport={'xaxis.range':[1,3]};window.firstIntent=intentTarget._plot_promise;
    }""",policy)
    page.wait_for_function('()=>typeof releaseIntent==="function"')
    try:
        result=page.evaluate("""async replacement=>{const v=intentTarget;
          if(replacement){v._alg_graphs_dispose();v._alg_graphs_dispose_viewport();intentInit.model.data.disposed=true;intentInit.model.data.disposed=false;intentInit.after_layout();}
          await Plotly.relayout(v.container,{'xaxis.range':[7,9]});releaseIntent();await firstIntent;
          await Promise.all(intentViews.map(v=>v._plot_promise));
          return {model:v.model.viewport['xaxis.range'],displays:intentViews.map(v=>v.container._fullLayout.xaxis.range),setting:!!v._settingViewport};
        }""",replacement)
        assert result==dict(model=[7,9],displays=[[7,9],[7,9]],setting=False)
    finally:page.evaluate('()=>{Plotly.relayout=intentRelayout;releaseIntent();}')
    page.get_by_role('button',name='Refresh viewport graph',exact=True).click()
    page.get_by_role('button',name='Close viewport graph',exact=True).click();expect(page.locator('[data-viewport-state]')).to_have_text('closed')
    page.get_by_label('Independent viewport caller',exact=True).fill('caller after native intent during owned work')


@pytest.mark.parametrize('policy',['continuous','mouseup','throttle'])
def test_viewport_intent_input_during_native_render_supersedes_waiting_request(page,viewer_url,policy):
    """R108: real input during React is distinct from its completion snapshot and wins over an earlier waiting request."""
    page.goto(viewer_url+'?ownership_probe=r92&dimension=2');plot(page).first.wait_for()
    page.evaluate('()=>{window.intentViews=('+_RENDERER_VIEWS+')();window.intentTarget=intentViews[0];}')
    page.wait_for_function('()=>intentViews.length===2&&intentViews.every(v=>v._plotInitialized&&!v._reacting&&!v._plot_scheduled)')
    page.evaluate("""policy=>{intentTarget.model.viewport_update_policy=policy;window.intentReact=Plotly.react;let held=false;
      Plotly.react=function(el,...args){const result=intentReact.call(this,el,...args);if(el===intentTarget.container&&!held){held=true;return Promise.resolve(result).then(()=>new Promise(resolve=>window.releaseIntentRender=resolve));}return result;};
    }""",policy)
    try:
        page.get_by_role('button',name='Refresh viewport graph',exact=True).click();page.wait_for_function('()=>typeof releaseIntentRender==="function"')
        result=page.evaluate("""async()=>{intentTarget.model.viewport={'xaxis.range':[1,3]};
          await Plotly.relayout(intentTarget.container,{'xaxis.range':[7,9]});releaseIntentRender();
          await Promise.all(intentViews.map(v=>v._plot_promise));await Promise.all(intentViews.map(v=>v._plot_promise));
          return {model:intentTarget.model.viewport['xaxis.range'],displays:intentViews.map(v=>v.container._fullLayout.xaxis.range)};
        }""")
        assert result==dict(model=[7,9],displays=[[7,9],[7,9]])
    finally:page.evaluate('()=>{Plotly.react=intentReact;if(window.releaseIntentRender)releaseIntentRender();}')
    page.get_by_role('button',name='Close viewport graph',exact=True).click();expect(page.locator('[data-viewport-state]')).to_have_text('closed')
    page.get_by_label('Independent viewport caller',exact=True).fill('caller after native input during render')


@pytest.mark.parametrize('policy',['continuous','mouseup','throttle'])
@pytest.mark.parametrize('timing',['before','after'])
def test_publisher_configuration_failure_preserves_native_publication(page,viewer_url,policy,timing):
    """R109: active before/after-effect binding faults preserve the previous usable publisher."""
    page.goto(viewer_url+'?ownership_probe=r92&dimension=2');plot(page).first.wait_for()
    page.evaluate('()=>{window.configViews=('+_RENDERER_VIEWS+')();window.configTarget=configViews[0];}')
    page.wait_for_function('()=>configViews.length===2&&configViews.every(v=>v._plotInitialized&&!v._reacting&&!v._plot_scheduled)')
    result=page.evaluate("""async options=>{const v=configTarget,helper=v._alg_graphs_native_lifecycle,guard=v.plot;
      v.model.viewport_update_policy=options.policy;v.model.viewport_update_throttle=1;
      await Plotly.relayout(v.container,{'xaxis.range':[1,3]});await Promise.all(configViews.map(v=>v._plot_promise));
      const old=v._setViewport,error=Error('expected publisher assignment');let value=old,armed=true,exact=false;
      Object.defineProperty(v,'_setViewport',{configurable:true,get:()=>value,set:next=>{
        if(armed){armed=false;if(options.timing==='after')value=next;throw error;}value=next;
      }});
      try{v._updateSetViewportFunction();}catch(e){if(e!==error)throw e;exact=true;}
      const preserved=value===old&&helper.publisherReady&&v.plot===guard;
      Object.defineProperty(v,'_setViewport',{value,writable:true,configurable:true});
      await Plotly.relayout(v.container,{'xaxis.range':[7,9]});await Promise.all(configViews.map(v=>v._plot_promise));
      helper.retryPublisherConfiguration();helper.retryPublisherConfiguration();
      return {exact,preserved,ready:helper.publisherReady,model:v.model.viewport['xaxis.range'],displays:configViews.map(v=>v.container._fullLayout.xaxis.range)};
    }""",dict(policy=policy,timing=timing))
    assert result==dict(exact=True,preserved=True,ready=True,model=[7,9],displays=[[7,9],[7,9]])
    page.get_by_role('button',name='Refresh viewport graph',exact=True).click()
    page.get_by_role('button',name='Close viewport graph',exact=True).click();expect(page.locator('[data-viewport-state]')).to_have_text('closed')
    page.get_by_label('Independent viewport caller',exact=True).fill('caller after publisher recovery')


@pytest.mark.parametrize('entry',['policy','render'])
def test_publisher_configuration_failed_rollback_has_explicit_retry(page,viewer_url,entry):
    """R109: actual policy and render callers retain incomplete child ownership without unwinding guards."""
    page.goto(viewer_url+'?ownership_probe=r92&dimension=2');plot(page).first.wait_for()
    page.evaluate('()=>{window.configViews=('+_RENDERER_VIEWS+')();window.configTarget=configViews[0];}')
    page.wait_for_function('()=>configViews.length===2&&configViews.every(v=>v._plotInitialized&&!v._reacting&&!v._plot_scheduled)')
    result=page.evaluate("""async entry=>{const v=configTarget,helper=v._alg_graphs_native_lifecycle,old=v._setViewport;
      const setup=Error('expected publisher setup'),rollback=Error('expected publisher rollback');let value=old,phase=0,exact=false;
      Object.defineProperty(v,'_setViewport',{configurable:true,get:()=>value,set:next=>{
        if(phase++===0){value=next;throw setup;}if(next===old&&phase===2)throw rollback;value=next;
      }});
      try{if(entry==='policy')v.model.viewport_update_policy='continuous';else await v.plot();}
      catch(e){exact=e.errors?.[0]===setup&&e.errors?.[1]===rollback;if(!exact)throw e;}
      const incomplete=helper.ready&&!helper.publisherReady;
      helper.retryPublisherConfiguration();helper.retryPublisherConfiguration();const restored=v._setViewport===old;
      Object.defineProperty(v,'_setViewport',{value:v._setViewport,writable:true,configurable:true});
      v._updateSetViewportFunction();await Plotly.relayout(v.container,{'xaxis.range':[11,13]});await Promise.all(configViews.map(v=>v._plot_promise));
      return {exact,incomplete,restored,ready:helper.publisherReady,model:v.model.viewport['xaxis.range'],display:v.container._fullLayout.xaxis.range};
    }""",entry)
    assert result==dict(exact=True,incomplete=True,restored=True,ready=True,model=[11,13],display=[11,13])
    page.get_by_role('button',name='Refresh viewport graph',exact=True).click()
    page.get_by_role('button',name='Close viewport graph',exact=True).click();expect(page.locator('[data-viewport-state]')).to_have_text('closed')
    page.get_by_label('Independent viewport caller',exact=True).fill('caller after publisher rollback retry')


_NATIVE_CANCELLATION_START = """async options=>{
  const v=cancelTarget;v.model.viewport_update_throttle=10000;v.model.viewport_update_policy='throttle';
  if(options.dimension===2){await Plotly.relayout(v.container,{'xaxis.range':[1,3]});await Promise.all(cancelViews.map(v=>v._plot_promise));}
  else v._setViewport({'xaxis.range':[1,3]});
  window.cancelCalls=[];window.cancelAfterPurge=0;window.cancelPurged=false;
  window.cancelRelayout=Plotly.relayout;window.cancelRestyle=Plotly.restyle;window.cancelPurge=Plotly.purge;let held=false;
  for(const name of ['relayout','restyle']){const original=Plotly[name];Plotly[name]=function(el,...args){
    if(el!==v.container)return original.call(this,el,...args);cancelCalls.push(name);if(cancelPurged)cancelAfterPurge++;
    const result=original.call(this,el,...args);if(!held){held=true;return Promise.resolve(result).then(()=>new Promise(resolve=>window.releaseCancelDrain=resolve));}return result;
  };}
  Plotly.purge=function(el,...args){if(el===v.container)cancelPurged=true;return cancelPurge.call(this,el,...args);};
  const insertion=text=>({kind:'relayout',data:{'annotations[0]':{text,x:0,y:0,xref:'paper',yref:'paper',showarrow:false}}});
  const style={kind:'restyle',trace:0,data:{'marker.opacity':0.7}};
  window.cancelBatch=options.kind==='relayout'?[insertion('first'),insertion('second')]:options.kind==='restyle'?[style,{kind:'restyle',trace:0,data:{'marker.size':19}}]:[insertion('first'),style];
  v._pending_updates=cancelBatch;window.cancelDrain=v._apply_pending_updates();
  window.cancelQueue=[insertion('queued')];v._pending_updates=cancelQueue;
}"""


def _start_native_cancellation(page,viewer_url,dimension,kind):
    page.goto(viewer_url+f'?ownership_probe=r92&dimension={dimension}');plot(page).first.wait_for()
    page.evaluate('()=>{window.cancelViews=('+_RENDERER_VIEWS+')();window.cancelTarget=cancelViews[0];}')
    page.wait_for_function('()=>cancelViews.length===2&&cancelViews.every(v=>v._plotInitialized&&!v._reacting&&!v._plot_scheduled)')
    page.evaluate(_NATIVE_CANCELLATION_START,dict(dimension=dimension,kind=kind))
    page.wait_for_function('()=>typeof releaseCancelDrain==="function"')
    page.evaluate("""dimension=>{const v=cancelTarget;v._updateSetViewportFunction();
      const viewport=dimension===3?{'xaxis.range':[1,3]}:Object.fromEntries(Object.entries(v.container._fullLayout).filter(([key])=>/^[xy]axis[0-9]*$/.test(key)).map(([key,axis])=>[key+'.range',structuredClone(axis.range)]));
      v._setViewport(viewport);
      window.cancelSet=setTimeout;window.cancelClear=clearTimeout;window.cancelTimer=null;window.cancelFault=true;
      window.cancelError=Error('expected native cancellation timer failure');
      window.setTimeout=function(fn,delay,...args){const id=cancelSet(fn,delay,...args);if(delay>=9000&&delay<=10000)cancelTimer={id,fn,args};return id;};
      try{v._setViewport(structuredClone(viewport));}finally{window.setTimeout=cancelSet;}
      if(!cancelTimer)throw Error('Expected native timer was not acquired');
      window.clearTimeout=function(id){if(cancelFault&&id===cancelTimer.id)throw cancelError;return cancelClear(id);};
    }""",dimension)



def _restore_native_cancellation(page):
    page.evaluate('()=>{window.clearTimeout=cancelClear;window.setTimeout=cancelSet;Plotly.relayout=cancelRelayout;Plotly.restyle=cancelRestyle;Plotly.purge=cancelPurge;cancelClear(cancelTimer.id);if(window.releaseCancelDrain)releaseCancelDrain();}')


@pytest.mark.parametrize('dimension',[2,3])
@pytest.mark.parametrize('kind',['relayout','restyle','mixed'])
def test_native_cancellation_timer_failure_still_cancels_all_queues(page,viewer_url,dimension,kind):
    """R110: physical timer failure must not let Panel dispatch a second active or queued operation."""
    _start_native_cancellation(page,viewer_url,dimension,kind)
    try:
        result=page.evaluate("""async()=>{const helper=cancelTarget._alg_graphs_native_lifecycle;let exact=false;
          try{helper.terminate();}catch(e){if(e!==cancelError)throw e;exact=true;}
          const empty=cancelBatch.length===0&&cancelQueue.length===0;
          cancelFault=false;helper.terminate();helper.terminate();const before=JSON.stringify(cancelTarget.model.viewport);
          cancelTimer.fn(...cancelTimer.args);const inert=before===JSON.stringify(cancelTarget.model.viewport);
          releaseCancelDrain();await cancelDrain;return {exact,empty,inert,calls:cancelCalls,after:cancelAfterPurge,ready:helper.ready};
        }""")
        assert result==dict(exact=True,empty=True,inert=True,calls=['restyle' if kind=='restyle' else 'relayout'],after=0,ready=False)
    finally:_restore_native_cancellation(page)
    page.get_by_role('button',name='Close viewport graph',exact=True).click();expect(page.locator('[data-viewport-state]')).to_have_text('closed')
    page.get_by_label('Independent viewport caller',exact=True).fill('caller after native timer failure')


@pytest.mark.parametrize('dimension',[2,3])
@pytest.mark.parametrize('ending',['native','public'])
def test_native_cancellation_removal_reports_fault_and_stops_dispatch(browser,viewer_url,frontend_error_recorder,tmp_path,dimension,ending):
    """R110: persistent timer fault remains observable through real abort/removal; no work runs after purge."""
    from contextlib import closing
    with closing(browser.new_context(viewport=dict(width=2200,height=1200))) as context:
        recorder=frontend_error_recorder(context,'native-cancellation-negative');page=context.new_page()
        _start_native_cancellation(page,viewer_url,dimension,'mixed')
        page.evaluate('()=>{window.cancelObserved=[];addEventListener("error",event=>cancelObserved.push(event.error===cancelError));}')
        try:
            if ending=='native':page.evaluate('()=>{const v=cancelTarget;v.parent.model.children=v.parent.model.children.filter(m=>m!==v.model);}')
            else:
                page.get_by_role('button',name='Close viewport graph',exact=True).click();expect(page.locator('[data-viewport-state]')).to_have_text('closed')
            page.wait_for_function('()=>cancelTarget.is_destroyed&&cancelTarget.abort_signal.aborted&&cancelObserved.length>=1')
            result=page.evaluate('async()=>{cancelFault=false;cancelTarget._alg_graphs_native_lifecycle.terminate();releaseCancelDrain();await cancelDrain;return {empty:cancelBatch.length===0&&cancelQueue.length===0,calls:cancelCalls,after:cancelAfterPurge,exact:cancelObserved.every(Boolean),errors:cancelObserved.length};}')
            assert result==dict(empty=True,calls=['relayout'],after=0,exact=True,errors=2)
        finally:_restore_native_cancellation(page)
        if ending=='native':
            page.get_by_role('button',name='Close viewport graph',exact=True).click();expect(page.locator('[data-viewport-state]')).to_have_text('closed')
        page.get_by_label('Independent viewport caller',exact=True).fill('caller after removal cancellation fault')
    report=tmp_path/'native-cancellation-negative.json'
    with pytest.raises(AssertionError,match='expected native cancellation timer failure'):recorder.finish(report)
    packet=json.loads(report.read_text(encoding='utf-8'));assert packet['closed'] and len(packet['errors'])==2


@pytest.mark.parametrize('projection',['resize','render'])
def test_viewport_intent_other_root_projection_preserves_unpublished_input(page,viewer_url,projection):
    """R108 final audit: another idle root must not turn an old display snapshot into newer intent."""
    page.goto(viewer_url+'?ownership_probe=r92&dimension=2');plot(page).first.wait_for()
    page.evaluate('()=>{window.projectionViews=('+_RENDERER_VIEWS+')();}')
    page.wait_for_function('()=>projectionViews.length===2&&projectionViews.every(v=>v._plotInitialized&&!v._reacting&&!v._plot_scheduled)')
    result=page.evaluate("""async projection=>{const [a,b]=projectionViews;
      a.model.viewport_update_throttle=10000;a.model.viewport_update_policy='throttle';
      await Plotly.relayout(a.container,{'xaxis.range':[1,3]});await Promise.all(projectionViews.map(v=>v._plot_promise));
      const set=window.setTimeout,clear=window.clearTimeout;let timer;
      window.setTimeout=function(fn,delay,...args){const id=set(fn,delay,...args);if(delay>=9000&&delay<=10000)timer={id,fn,args};return id;};
      try{await Plotly.relayout(a.container,{'xaxis.range':[7,9]});}finally{window.setTimeout=set;}
      if(!timer)throw Error('Expected native trailing input');
      try{if(projection==='resize')await Plotly.relayout(b.container,{width:b.container._fullLayout.width+1});else await b.plot();
        clear(timer.id);timer.fn(...timer.args);await Promise.all(projectionViews.map(v=>v._plot_promise));
        return {model:a.model.viewport['xaxis.range'],displays:projectionViews.map(v=>v.container._fullLayout.xaxis.range)};
      }finally{clear(timer.id);}
    }""",projection)
    assert result==dict(model=[7,9],displays=[[7,9],[7,9]])
    page.get_by_role('button',name='Close viewport graph',exact=True).click();expect(page.locator('[data-viewport-state]')).to_have_text('closed')
    page.get_by_label('Independent viewport caller',exact=True).fill('caller after other-root projection')


@pytest.mark.parametrize('owner',[False,True])
@pytest.mark.parametrize('published',[False,True])
def test_intent_retirement_preserves_surviving_shared_roots(page,viewer_url,owner,published):
    """R111: only the removed publisher's current unpublished input is cancelled; all survivors converge."""
    page.goto(viewer_url+'?ownership_probe=r111&dimension=2');plot(page).first.wait_for()
    page.evaluate('()=>{window.retireViews=('+_RENDERER_VIEWS+')();window.retireA=retireViews[1];}')
    page.wait_for_function('()=>retireViews.length===3&&retireViews.every(v=>v._plotInitialized&&!v._reacting&&!v._plot_scheduled)')
    page.evaluate("""async published=>{const a=retireA;a.model.viewport_update_policy='throttle';a.model.viewport_update_throttle=10000;
      await Plotly.relayout(a.container,{'xaxis.range':[1,3]});for(let i=0;i<4;i++)await Promise.all(retireViews.map(v=>v._plot_promise));
      window.retireSet=setTimeout;window.retireClear=clearTimeout;window.retireTimer=null;window.retireCancelled=false;
      window.setTimeout=function(fn,delay,...args){const id=retireSet(fn,delay,...args);if(delay>=9000&&delay<=10000)retireTimer={id,fn,args};return id;};
      try{await Plotly.relayout(a.container,{'xaxis.range':[7,9]});}finally{window.setTimeout=retireSet;}
      if(!retireTimer)throw Error('Missing pending input');
      if(published){retireClear(retireTimer.id);retireTimer.fn(...retireTimer.args);for(let i=0;i<4;i++)await Promise.all(retireViews.map(v=>v._plot_promise));}
      window.clearTimeout=function(id){if(id===retireTimer.id)retireCancelled=true;return retireClear(id);};
    }""",published)
    try:
        page.evaluate("""owner=>{window.removedIntentView=owner?retireA:retireViews[2];window.retirementSequence=retireA.model._alg_graphs_viewport_state.sequence;
          const host=removedIntentView.parent.parent;host.model.children=host.model.children.filter(m=>m!==removedIntentView.parent.model);
        }""",owner)
        page.wait_for_function('()=>removedIntentView.is_destroyed&&removedIntentView.abort_signal.aborted')
        result=page.evaluate("""async options=>{const state=retireA.model._alg_graphs_viewport_state,live=retireViews.filter(v=>v!==removedIntentView);
          const retained=structuredClone(retireA.model.viewport['xaxis.range']);
          const cancelled=options.owner&&!options.published;
          const retired=cancelled?state.published&&state.origin==='retained'&&state.sequence>retirementSequence:state.sequence===retirementSequence;
          await live.find(v=>v!==retireA).plot();
          if(!options.owner&&!options.published){retireClear(retireTimer.id);retireTimer.fn(...retireTimer.args);}
          for(let i=0;i<4;i++)await Promise.all(live.map(v=>v._plot_promise));
          const before=JSON.stringify(retireA.model.viewport);if(cancelled)retireTimer.fn(...retireTimer.args);
          return {retained,retired,published:state.published,inert:before===JSON.stringify(retireA.model.viewport),cancelled:retireCancelled,model:retireA.model.viewport['xaxis.range'],displays:live.map(v=>v.container._fullLayout.xaxis.range),dead:live.map(v=>v.is_destroyed)};
        }""",dict(owner=owner,published=published))
        assert result['retained']==([7,9] if published else [1,3])
        assert result['retired'] and result['published'] and result['inert']
        if owner and not published:assert result['cancelled']
        assert result['dead']==[False,False] and all(r==result['model'] for r in result['displays'])
    finally:page.evaluate('()=>{window.setTimeout=retireSet;window.clearTimeout=retireClear;retireClear(retireTimer.id);}')
    page.get_by_role('button',name='Refresh viewport graph',exact=True).click()
    page.get_by_role('button',name='Close viewport graph',exact=True).click();expect(page.locator('[data-viewport-state]')).to_have_text('closed')
    page.get_by_label('Independent viewport caller',exact=True).fill('caller after owner retirement')


@pytest.mark.parametrize('policy',['continuous','mouseup','throttle'])
@pytest.mark.parametrize('late_effect',[False,True])
def test_native_render_intent_preserves_published_input_on_refresh(page,viewer_url,policy,late_effect):
    """R112: real single-view Refresh keeps later published input while committing the requested node style."""
    page.goto(viewer_url+'?ownership_probe=r111&dimension=2&single=1');plot(page).first.wait_for()
    page.evaluate('()=>{window.renderViews=('+_RENDERER_VIEWS+')();window.renderA=renderViews[0];}')
    page.wait_for_function('()=>renderViews.length===1&&renderA._plotInitialized&&!renderA._reacting&&!renderA._plot_scheduled')
    page.evaluate("""async options=>{const v=renderA;v.model.viewport_update_policy=options.policy;v.model.viewport_update_throttle=10000;
      await Plotly.relayout(v.container,{'xaxis.range':[1,3]});for(let i=0;i<4;i++)await v._plot_promise;
      window.renderReact=Plotly.react;let held=false;
      Plotly.react=function(el,...args){if(el!==v.container||held)return renderReact.call(this,el,...args);held=true;
        let done=false;if(options.late)return new Promise(resolve=>window.releaseNativeRender=()=>{if(done)return;done=true;resolve(renderReact.call(this,el,...args));});
        return Promise.resolve(renderReact.call(this,el,...args)).then(result=>new Promise(resolve=>window.releaseNativeRender=()=>{if(done)return;done=true;resolve(result);}));
      };
    }""",dict(policy=policy,late=late_effect))
    try:
        page.get_by_role('button',name='Refresh viewport graph',exact=True).click();page.wait_for_function('()=>typeof releaseNativeRender==="function"')
        result=page.evaluate("""async policy=>{const v=renderA,set=window.setTimeout,clear=window.clearTimeout;let timer;
          window.setTimeout=function(fn,delay,...args){const id=set(fn,delay,...args);if(delay>=9000&&delay<=10000)timer={id,fn,args};return id;};
          try{await Plotly.relayout(v.container,{'xaxis.range':[7,9]});}finally{window.setTimeout=set;}
          if(policy==='throttle'){if(!timer)throw Error('Missing native timer');clear(timer.id);timer.fn(...timer.args);}
          const before={model:structuredClone(v.model.viewport['xaxis.range']),display:structuredClone(v.container._fullLayout.xaxis.range),pending:v.model._alg_graphs_viewport_state.pendingAxes};
          releaseNativeRender();for(let i=0;i<4;i++)await v._plot_promise;
          const size=v.container.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').marker.size;
          return {before,model:v.model.viewport['xaxis.range'],display:v.container._fullLayout.xaxis.range,styled:typeof size==='number'?size===29:Array.from(size).every(n=>n===29),renders:v._alg_graphs_native_lifecycle.rendersPending};
        }""",policy)
        assert result==dict(before=dict(model=[7,9],display=[7,9],pending=0),model=[7,9],display=[7,9],styled=True,renders=0)
    finally:page.evaluate('()=>{Plotly.react=renderReact;releaseNativeRender();}')
    page.get_by_role('button',name='Close viewport graph',exact=True).click();expect(page.locator('[data-viewport-state]')).to_have_text('closed')
    page.get_by_label('Independent viewport caller',exact=True).fill('caller after native render reconciliation')


def test_native_render_intent_rejection_is_exact_and_recovers(page,viewer_url):
    """R112: handled native plot rejection is not swallowed or duplicated by reconciliation cleanup."""
    page.goto(viewer_url+'?ownership_probe=r111&dimension=2&single=1');plot(page).first.wait_for()
    page.evaluate('()=>{window.renderA=('+_RENDERER_VIEWS+')()[0];}')
    page.wait_for_function('()=>renderA._plotInitialized&&!renderA._reacting&&!renderA._plot_scheduled')
    result=page.evaluate("""async()=>{const v=renderA,react=Plotly.react,error=Error('expected native render rejection');let armed=true,exact=false;
      Plotly.react=function(el,...args){if(el===v.container&&armed){armed=false;return Promise.reject(error);}return react.call(this,el,...args);};
      try{try{await v.plot();}catch(e){if(e!==error)throw e;exact=true;}}finally{Plotly.react=react;}
      await v.plot();await Plotly.relayout(v.container,{'xaxis.range':[17,19]});for(let i=0;i<4;i++)await v._plot_promise;
      return {exact,renders:v._alg_graphs_native_lifecycle.rendersPending,reacting:v._reacting,model:v.model.viewport['xaxis.range'],display:v.container._fullLayout.xaxis.range};
    }""")
    assert result==dict(exact=True,renders=0,reacting=False,model=[17,19],display=[17,19])
    page.get_by_role('button',name='Close viewport graph',exact=True).click();expect(page.locator('[data-viewport-state]')).to_have_text('closed')
    page.get_by_label('Independent viewport caller',exact=True).fill('caller after native render failure recovery')


@pytest.mark.parametrize('policy',['continuous','throttle'])
@pytest.mark.parametrize('phase',['owned','native_render'])
@pytest.mark.parametrize('form',['flat','indexed','nested','flat-auto','nested-auto','null-axis','empty-axis','flat-reset'])
def test_axis_input_provenance_equivalent_updates_survive_overlap(page,viewer_url,policy,phase,form):
    """R113: actual equivalent axis patches supersede old owned/render work and retain effective Plotly ranges."""
    page.goto(viewer_url+'?ownership_probe=r111&dimension=2'+('&single=1' if phase=='native_render' else ''));plot(page).first.wait_for()
    page.evaluate('()=>{window.axisViews=('+_RENDERER_VIEWS+')();window.axisA=axisViews[0];}')
    page.wait_for_function('()=>axisViews.every(v=>v._plotInitialized&&!v._reacting&&!v._plot_scheduled)')
    page.evaluate("""async options=>{const v=axisA;v.model.viewport_update_policy=options.policy;v.model.viewport_update_throttle=10000;
      await Plotly.relayout(v.container,{'xaxis.range':[1,3]});for(let i=0;i<4;i++)await Promise.all(axisViews.map(v=>v._plot_promise));
      window.axisRelayout=Plotly.relayout;window.axisReact=Plotly.react;let held=false;
      if(options.phase==='owned'){
        Plotly.relayout=function(el,payload,...args){const result=axisRelayout.call(this,el,payload,...args);if(el===v.container&&payload._update_from_property&&!held){held=true;return Promise.resolve(result).then(()=>new Promise(resolve=>window.releaseAxisInput=resolve));}return result;};
        v.model.viewport={'xaxis.range':[3,5]};
      }else Plotly.react=function(el,...args){if(el!==v.container||held)return axisReact.call(this,el,...args);held=true;let done=false;return new Promise(resolve=>window.releaseAxisInput=()=>{if(done)return;done=true;resolve(axisReact.call(this,el,...args));});};
      window.publishAxisInput=async payload=>{const set=setTimeout,clear=clearTimeout;let timer;
        window.setTimeout=function(fn,delay,...args){const id=set(fn,delay,...args);if(delay>=9000&&delay<=10000)timer={id,fn,args};return id;};
        try{await Plotly.relayout(v.container,payload);}finally{window.setTimeout=set;}
        if(timer){clear(timer.id);timer.fn(...timer.args);}
      };
    }""",dict(policy=policy,phase=phase))
    try:
        if phase=='native_render':page.get_by_role('button',name='Refresh viewport graph',exact=True).click()
        page.wait_for_function('()=>typeof releaseAxisInput==="function"')
        result=page.evaluate("""async options=>{const v=axisA;
          if(options.phase==='native_render')await publishAxisInput({'xaxis.range':[3,5]});
          const patches={flat:{'xaxis.range':[7,9]},indexed:{'xaxis.range[0]':7,'xaxis.range[1]':9},nested:{xaxis:{range:[7,9]}},'flat-auto':{'xaxis.autorange':true},'nested-auto':{xaxis:{autorange:true}},'null-axis':{xaxis:null},'empty-axis':{xaxis:{}},'flat-reset':{'xaxis.range':null}};
          await publishAxisInput(patches[options.form]);const expected=structuredClone(v.container._fullLayout.xaxis.range),accepted=structuredClone(v.model._alg_graphs_viewport_state.viewport['xaxis.range']);
          releaseAxisInput();for(let i=0;i<4;i++)await Promise.all(axisViews.map(v=>v._plot_promise));
          return {expected,accepted,model:v.model.viewport['xaxis.range'],displays:axisViews.map(v=>v.container._fullLayout.xaxis.range)};
        }""",dict(phase=phase,form=form))
        if form in ('flat','indexed','nested'):assert result['expected']==[7,9]
        assert result['accepted']==result['expected']==result['model']
        assert all(r==result['expected'] for r in result['displays'])
    finally:page.evaluate('()=>{Plotly.relayout=axisRelayout;Plotly.react=axisReact;releaseAxisInput();}')
    page.get_by_role('button',name='Close viewport graph',exact=True).click();expect(page.locator('[data-viewport-state]')).to_have_text('closed')
    page.get_by_label('Independent viewport caller',exact=True).fill('caller after canonical axis input')


@pytest.mark.parametrize('dimension',[2,3])
@pytest.mark.parametrize('ledger',['gui','slider','dependency'])
@pytest.mark.parametrize('timing',['before','after'])
def test_subscription_cleanup_retry_preserves_caller(page,viewer_url,dimension,ledger,timing):
    page.goto(viewer_url+f'?ownership_probe=r111&single=1&dimension={dimension}&close_fault={ledger}&close_timing={timing}')
    plot(page).first.wait_for()
    page.evaluate('()=>{window.retryViews=('+_RENDERER_VIEWS+')();}')
    page.wait_for_function('()=>retryViews.length===1&&retryViews[0]._plotInitialized&&!retryViews[0]._reacting&&!retryViews[0]._plot_scheduled')
    page.get_by_role('button',name='Refresh viewport graph',exact=True).click()
    expect(page.locator('[data-viewport-state]')).to_have_text('refreshed')
    caller=page.get_by_label('Independent viewport caller',exact=True)
    caller.fill('before release');caller.press('Tab')
    expect(page.locator('[data-caller-changes]')).to_have_text('before release')
    page.get_by_role('button',name='Close viewport graph',exact=True).click()
    expect(page.locator('[data-viewport-state]')).to_have_text('closed')
    packet=json.loads(page.locator('[data-close-fault]').inner_text())
    assert packet==dict(error='expected exact release failure',first_pending=1,retries=1 if timing=='before' else 0,pending=0)
    caller.fill('after retry');caller.press('Tab')
    expect(page.locator('[data-caller-changes]')).to_have_text('after retry')
    expect(page.get_by_role('button',name='Refresh viewport graph',exact=True)).to_be_disabled()


@pytest.mark.parametrize('after,newer,projection',[(after,newer,False) for after in [False,True] for newer in [False,True]]+[(False,newer,True) for newer in [False,True]])
def test_retained_viewport_restoration_retries_without_overwriting_successor(page,viewer_url,after,newer,projection):
    """R116: native setter failures retain exact restoration ownership until repair or newer intent."""
    page.goto(viewer_url+'?ownership_probe=r111&dimension=2');plot(page).first.wait_for()
    page.evaluate('()=>{window.restoreViews=('+_RENDERER_VIEWS+')();}')
    page.wait_for_function('()=>restoreViews.length===3&&restoreViews.every(v=>v._plotInitialized&&!v._reacting&&!v._plot_scheduled)')
    result=page.evaluate("""async options=>{
      const [b,a,c]=restoreViews,model=a.model;
      model.viewport_update_policy='throttle';model.viewport_update_throttle=10000;
      await Plotly.relayout(a.container,{'xaxis.range':[1,3]});
      for(let i=0;i<4;i++)await Promise.all(restoreViews.map(v=>v._plot_promise));
      await Plotly.relayout(a.container,{'xaxis.range':[7,9]});
      if(model._alg_graphs_viewport_state.published)throw Error('Missing throttled input');
      const projection={...structuredClone(model.viewport),'xaxis.range':[-5,-3]};
      model._alg_graphs_viewport_projection={viewport:projection};model.viewport=projection;delete model._alg_graphs_viewport_projection;
      const own=Object.getOwnPropertyDescriptor(model,'viewport');let proto=model,descriptor;
      while(proto&&!descriptor){descriptor=Object.getOwnPropertyDescriptor(proto,'viewport');proto=Object.getPrototypeOf(proto);}
      const expected=Error('expected exact retained restoration');let armed=true,caught=false,writes=0;
      Object.defineProperty(model,'viewport',{configurable:true,get(){return descriptor.get.call(this);},set(next){
        if(armed&&JSON.stringify(next['xaxis.range'])==='[1,3]'){
          writes++;if(options.after)descriptor.set.call(this,next);throw expected;
        }return descriptor.set.call(this,next);
      }});
      try{
        try{a._alg_graphs_native_lifecycle.terminate();}catch(error){if(error!==expected)throw error;caught=true;}
        const retiredSequence=model._alg_graphs_viewport_state.sequence;
        if(options.projection){
          await Plotly.relayout(b.container,{'xaxis.range':[-9,-7],_update_from_property:true});
          await Plotly.relayout(b.container,{xaxis:{tickfont:{size:19}}});
        }
        const projection_preserved=model._alg_graphs_viewport_state.sequence===retiredSequence;
        if(options.newer)model.viewport={'xaxis.range':[11,13]};
        armed=false;a._alg_graphs_native_lifecycle.terminate();a._alg_graphs_native_lifecycle.terminate();
        for(let i=0;i<4;i++)await Promise.all([b,c].map(v=>v._plot_promise));
        return {caught,writes,projection_preserved,model:model.viewport['xaxis.range'],accepted:model._alg_graphs_viewport_state.viewport['xaxis.range'],
          published:model._alg_graphs_viewport_state.published,pending:a._alg_graphs_native_lifecycle.restorationPending,
          displays:[b,c].map(v=>v.container._fullLayout.xaxis.range)};
      }finally{if(own)Object.defineProperty(model,'viewport',own);else delete model.viewport;}
    }""",dict(after=after,newer=newer,projection=projection))
    expected=[11,13] if newer else [1,3]
    assert result==dict(caught=True,writes=1,projection_preserved=True,model=expected,accepted=expected,published=True,pending=False,displays=[expected,expected])
    page.get_by_role('button',name='Close viewport graph',exact=True).click()
    expect(plot(page)).to_have_count(0)
    page.get_by_label('Independent viewport caller',exact=True).fill('caller after restoration retry')


@pytest.mark.parametrize('dimension',[2,3])
@pytest.mark.parametrize('after',[False,True])
@pytest.mark.parametrize('cancel',[False,True])
def test_staged_slider_failure_recovers_native_controls_and_close(page,viewer_url,dimension,after,cancel):
    """R117: failed public mount drains staged models and commit handles before a real interactive remount."""
    page.goto(viewer_url+f'?recovery_step=r117&dimension={dimension}&after={int(after)}&cancel={int(cancel)}')
    page.get_by_role('button',name='Run recovery case',exact=True).click()
    state=page.locator('[data-recovery-state]');expect(state).to_contain_text('recovered')
    packet=json.loads(state.text_content())
    assert packet==dict(phase='recovered',drained=True,models=1,error='KeyboardInterrupt' if cancel else 'ValueError')
    _exercise_recovered_controls(page,dimension)


def _exercise_recovered_controls(page,dimension):
    state=page.locator('[data-recovery-state]')
    plot(page).wait_for()
    if dimension==3:
        tab(page,'Camera');radius=page.get_by_label('Camera r',exact=True)
        before=float(radius.get_attribute('aria-valuenow'));radius.press('ArrowRight')
        wait_plot(page,"(p,r)=>p._fullLayout?.scene?._scene&&Math.hypot(...Object.values(p._fullLayout.scene._scene.getCamera().eye))>r",before)
    tab(page,'Nodes');number(page,'Node size',33)
    wait_plot(page,"p=>{const s=p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').marker.size;return typeof s==='number'?s===33:Array.from(s).every(x=>x===33);}")
    page.get_by_role('button',name='Close recovered viewer',exact=True).click()
    expect(state).to_contain_text('closed');expect(plot(page)).to_have_count(0)
    caller=page.get_by_label('Independent recovery caller',exact=True);caller.fill('caller after remount');caller.press('Tab')
    expect(page.locator('[data-recovery-caller]')).to_have_text('caller after remount')


@pytest.mark.parametrize('dimension',[2,3])
@pytest.mark.parametrize('nested_failure',[False,True])
def test_recursive_cleanup_retry_keeps_native_controls_live(page,viewer_url,dimension,nested_failure):
    """R118: nested retries complete each successful stage once and retain failed siblings until repair."""
    page.goto(viewer_url+f'?recovery_step=r118&dimension={dimension}&after={int(nested_failure)}')
    page.get_by_role('button',name='Run recovery case',exact=True).click()
    state=page.locator('[data-recovery-state]');expect(state).to_contain_text('recovered')
    events=['second failed','first','second'] if nested_failure else ['second','first']
    assert json.loads(state.text_content())==dict(phase='recovered',events=events,pending=0)
    _exercise_recovered_controls(page,dimension)


@pytest.mark.parametrize('dimension',[2,3])
@pytest.mark.parametrize('phase,after',[(phase,after) for phase in ['release-gui','release-pane','watch','click','change','commit'] for after in [False,True]]+[('retry',True)])
def test_terminal_reconnect_stops_and_preserves_native_caller(page,viewer_url,dimension,phase,after):
    """R119: mounted native controls retire cleanly when any installation boundary closes the owner."""
    page.goto(viewer_url+f'?recovery_step=r119&dimension={dimension}&phase={phase}&after={int(after)}')
    plot(page).wait_for()
    tab(page,'Nodes');number(page,'Node size',31)
    wait_plot(page,"p=>{const s=p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').marker.size;return typeof s==='number'?s===31:Array.from(s).every(x=>x===31);}")
    page.get_by_role('button',name='Run recovery case',exact=True).click()
    state=page.locator('[data-recovery-state]');expect(state).to_contain_text('closed')
    assert json.loads(state.text_content())==dict(phase='closed',installed=False,pending=0,native_drained=True)
    expect(plot(page)).to_have_count(0)
    caller=page.get_by_label('Independent recovery caller',exact=True);caller.fill('caller after terminal install');caller.press('Tab')
    expect(page.locator('[data-recovery-caller]')).to_have_text('caller after terminal install')


@pytest.mark.parametrize('dimension',[2,3])
@pytest.mark.parametrize('phase',['watch','click','change'])
@pytest.mark.parametrize('after',[False,True])
@pytest.mark.parametrize('cancel',[False,True])
def test_native_registration_failure_recovers_controls(page,viewer_url,dimension,phase,after,cancel):
    """R120: a native provider never returns its handle; failed routes are inert before remount."""
    page.goto(viewer_url+f'?recovery_step=r120&dimension={dimension}&phase={phase}&after={int(after)}&cancel={int(cancel)}')
    page.get_by_role('button',name='Run recovery case',exact=True).click()
    state=page.locator('[data-recovery-state]');expect(state).to_contain_text('recovered')
    assert json.loads(state.text_content())==dict(phase='recovered',drained=True,error='KeyboardInterrupt' if cancel else 'ValueError')
    _exercise_recovered_controls(page,dimension)


@pytest.mark.parametrize('dimension',[2,3])
@pytest.mark.parametrize('phase',['mount','close'])
@pytest.mark.parametrize('after',[False,True])
@pytest.mark.parametrize('cancel',[False,True])
def test_complete_cleanup_inventory_recovers_or_retires_controls(page,viewer_url,dimension,phase,after,cancel):
    """R121: cancellation cannot prevent independent physical disposal or a repaired remount."""
    page.goto(viewer_url+f'?recovery_step=r121&dimension={dimension}&phase={phase}&after={int(after)}&cancel={int(cancel)}')
    if phase=='close':
        plot(page).wait_for();tab(page,'Nodes');number(page,'Node size',31)
        wait_plot(page,"p=>{const s=p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').marker.size;return typeof s==='number'?s===31:Array.from(s).every(x=>x===31);}")
    page.get_by_role('button',name='Run recovery case',exact=True).click()
    state=page.locator('[data-recovery-state]');expect(state).to_contain_text('recovered' if phase=='mount' else 'closed')
    packet=dict(phase='recovered',drained=True,error='KeyboardInterrupt' if cancel else 'RuntimeError')
    if phase=='mount':
        assert json.loads(state.text_content())==packet
        _exercise_recovered_controls(page,dimension)
    else:
        packet.update(phase='closed',pending=0);assert json.loads(state.text_content())==packet
        expect(plot(page)).to_have_count(0)
        caller=page.get_by_label('Independent recovery caller',exact=True);caller.fill('caller after cancelled close');caller.press('Tab')
        expect(page.locator('[data-recovery-caller]')).to_have_text('caller after cancelled close')


_PUBLICATION_PROBE = """async options=>{
 const roots=publicationViews,a=roots[options.shared?1:0],model=a.model;
 model.viewport_update_policy='continuous';await Plotly.relayout(a.container,{'xaxis.range':[1,3]});
 for(let i=0;i<4;i++)await Promise.all(roots.map(v=>v._plot_promise));
 if(options.policy==='throttle'){
  model.viewport_update_throttle=10000;model.viewport_update_policy='throttle';
  await Plotly.relayout(a.container,{'xaxis.range':[2,4]});
  for(let i=0;i<4;i++)await Promise.all(roots.map(v=>v._plot_promise));
 }
 const before=structuredClone(model.viewport['xaxis.range']),own=Object.getOwnPropertyDescriptor(model,'viewport');let proto=model,descriptor;
 while(proto&&!descriptor){descriptor=Object.getOwnPropertyDescriptor(proto,'viewport');proto=Object.getPrototypeOf(proto);}
 const expected=Error('expected exact native publication');let armed=true,caught=false;
 Object.defineProperty(model,'viewport',{configurable:true,get(){return descriptor.get.call(this);},set(next){
  if(armed&&JSON.stringify(next['xaxis.range'])==='[7,9]'){
   armed=false;if(options.effect!=='before')descriptor.set.call(this,next);
   if(options.newer)this.viewport={'xaxis.range':[11,13]};
   if(options.terminal){a._alg_graphs_native_lifecycle.terminate();if(options.effect==='before')descriptor.set.call(this,next);}
   if(options.fail)throw expected;
   return;
  }return descriptor.set.call(this,next);
 }});
 const set=window.setTimeout,clear=window.clearTimeout;let timer;
 if(options.policy==='throttle')window.setTimeout=function(fn,delay,...args){const id=set(fn,delay,...args);if(delay>=9000&&delay<=10000)timer={id,fn,args};return id;};
 try{
  try{
   await Plotly.relayout(a.container,{'xaxis.range':[7,9]});
   if(options.policy==='throttle'){if(!timer)throw Error('Missing deferred native publication');clear(timer.id);timer.fn(...timer.args);}
  }catch(error){if(error!==expected)throw error;caught=true;}
  const state=model._alg_graphs_viewport_state;
  const intermediate={committed:structuredClone(state.committed['xaxis.range']),published:state.published};
  window.setTimeout=set;armed=false;a._alg_graphs_native_lifecycle.terminate();a._alg_graphs_native_lifecycle.terminate();
  const survivors=roots.filter(v=>v!==a);
  for(let i=0;i<4;i++)await Promise.all(survivors.map(v=>v._plot_promise));
  return {before,caught,intermediate,model:structuredClone(model.viewport['xaxis.range']),accepted:structuredClone(state.viewport['xaxis.range']),
   committed:structuredClone(state.committed['xaxis.range']),published:state.published,restoration:a._alg_graphs_native_lifecycle.restorationPending,
   frameReleased:model._alg_graphs_native_publication===undefined,setting:!!a._settingViewport,
   displays:survivors.map(v=>structuredClone(v.container._fullLayout.xaxis.range))};
 }finally{window.setTimeout=set;if(timer)clear(timer.id);if(own)Object.defineProperty(model,'viewport',own);else delete model.viewport;}
}"""


def _native_publication_case(page,viewer_url,options):
    page.goto(viewer_url+'?ownership_probe=r111&dimension=2'+('' if options['shared'] else '&single=1'));plot(page).first.wait_for()
    page.evaluate('()=>{window.publicationViews=('+_RENDERER_VIEWS+')();}')
    page.wait_for_function('n=>publicationViews.length===n&&publicationViews.every(v=>v._plotInitialized&&!v._reacting&&!v._plot_scheduled)',arg=3 if options['shared'] else 1)
    result=page.evaluate(_PUBLICATION_PROBE,options)
    before=[2,4] if options['policy']=='throttle' else [1,3]
    effective=[11,13] if options['newer'] else before if options['effect']=='before' else [7,9]
    published=options['terminal'] or options['newer'] or options['effect']!='before'
    assert result==dict(before=before,caught=options['fail'],intermediate=dict(committed=effective,published=published),model=effective,accepted=effective,
                        committed=effective,published=True,restoration=False,frameReleased=True,setting=False,displays=[effective,effective] if options['shared'] else [])
    page.get_by_role('button',name='Close viewport graph',exact=True).click()
    expect(page.locator('[data-viewport-state]')).to_have_text('closed');expect(plot(page)).to_have_count(0)
    caller=page.get_by_label('Independent viewport caller',exact=True);caller.fill('caller after native publication');caller.press('Tab')
    expect(page.locator('[data-caller-changes]')).to_have_text('caller after native publication')


@pytest.mark.parametrize('policy',['continuous','throttle'])
@pytest.mark.parametrize('effect',['none','before','after'])
@pytest.mark.parametrize('shared',[False,True])
@pytest.mark.parametrize('newer',[False,True])
def test_native_publication_commits_only_effective_current_write(page,viewer_url,policy,effect,shared,newer):
    """R122: actual Plotly publication distinguishes failed writes from effective writes and newer input."""
    _native_publication_case(page,viewer_url,dict(policy=policy,effect=effect,shared=shared,newer=newer,terminal=False,fail=effect!='none'))


@pytest.mark.parametrize('policy',['continuous','throttle'])
@pytest.mark.parametrize('after',[False,True])
@pytest.mark.parametrize('fail',[False,True])
def test_native_publication_reentrant_retirement_reconciles_late_effect(page,viewer_url,policy,after,fail):
    """R122: native shared-root late writes after close cannot masquerade as successor intent."""
    _native_publication_case(page,viewer_url,dict(policy=policy,effect='after' if after else 'before',shared=True,newer=False,terminal=True,fail=fail))


@pytest.mark.parametrize('dimension',[2,3])
@pytest.mark.parametrize('ledger,phase,after,cancel',[(ledger,phase,after,False) for ledger in ['gui','pane'] for phase in ['watch','click','change'] for after in [False,True]]+[(ledger,'watch',after,True) for ledger in ['gui','pane'] for after in [False,True]])
def test_release_rejects_late_registration_and_preserves_native_caller(page,viewer_url,dimension,ledger,phase,after,cancel):
    """R123: release cannot create a route behind its snapshot; throwing outer release remains retryable."""
    page.goto(viewer_url+f'?recovery_step=r123&dimension={dimension}&ledger={ledger}&phase={phase}&after={int(after)}&cancel={int(cancel)}')
    plot(page).wait_for();tab(page,'Nodes');number(page,'Node size',31)
    wait_plot(page,"p=>{const s=p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').marker.size;return typeof s==='number'?s===31:Array.from(s).every(x=>x===31);}")
    page.get_by_role('button',name='Run recovery case',exact=True).click()
    state=page.locator('[data-recovery-state]');expect(state).to_contain_text('closed')
    assert json.loads(state.text_content())==dict(phase='closed',pending=0,rejected=1,drained=True,error='KeyboardInterrupt' if cancel else 'RuntimeError')
    expect(plot(page)).to_have_count(0)
    caller=page.get_by_label('Independent recovery caller',exact=True);caller.fill('caller after bounded release');caller.press('Tab')
    expect(page.locator('[data-recovery-caller]')).to_have_text('caller after bounded release')


@pytest.mark.parametrize('dimension',[2,3])
@pytest.mark.parametrize('after',[False,True])
def test_inflight_registration_crossing_clear_recovers_native_controls(page,viewer_url,dimension,after):
    """R123: clear invalidates a provider still in flight even while the owner remains open."""
    page.goto(viewer_url+f'?recovery_step=r123&phase=inflight&dimension={dimension}&after={int(after)}')
    page.get_by_role('button',name='Run recovery case',exact=True).click()
    state=page.locator('[data-recovery-state]');expect(state).to_contain_text('recovered')
    assert json.loads(state.text_content())==dict(phase='recovered',drained=True)
    _exercise_recovered_controls(page,dimension)


@pytest.mark.parametrize('dimension',[2,3])
@pytest.mark.parametrize('cancel',[False,True])
def test_retired_failed_registration_cannot_edit_before_retry(page,viewer_url,dimension,cancel):
    """R124: pending physical rollback cannot deliver; repaired reinstall revives only new routes."""
    page.goto(viewer_url+f'?recovery_step=r124&dimension={dimension}&cancel={int(cancel)}');plot(page).wait_for()
    page.get_by_role('button',name='Run recovery case',exact=True).click()
    state=page.locator('[data-recovery-state]');expect(state).to_contain_text('recovered')
    assert json.loads(state.text_content())==dict(phase='recovered',retired=True,pending=0)
    wait_plot(page,"p=>p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').marker.color==='rgb(52,86,120)'")
    _exercise_recovered_controls(page,dimension)


@pytest.mark.parametrize('dimension',[2,3])
@pytest.mark.parametrize('phase,after,cancel',[('constant',False,False),('readonly',False,False)]+[('discovery',after,cancel) for after in [False,True] for cancel in [False,True]])
def test_complete_gui_close_resumes_after_discovery_or_locked_widget(page,viewer_url,dimension,phase,after,cancel):
    """R125: independent retirement completes before a repaired public close drains the remaining inventory."""
    page.goto(viewer_url+f'?recovery_step=r125&dimension={dimension}&phase={phase}&after={int(after)}&cancel={int(cancel)}')
    plot(page).wait_for();tab(page,'Nodes');number(page,'Node size',31)
    wait_plot(page,"p=>{const s=p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').marker.size;return typeof s==='number'?s===31:Array.from(s).every(x=>x===31);}")
    page.get_by_role('button',name='Run recovery case',exact=True).click()
    state=page.locator('[data-recovery-state]');expect(state).to_contain_text('closed')
    assert json.loads(state.text_content())==dict(phase='closed',pending=0,renderer_closed=True,models=0)
    expect(plot(page)).to_have_count(0)
    caller=page.get_by_label('Independent recovery caller',exact=True);caller.fill('caller after resumable close');caller.press('Tab')
    expect(page.locator('[data-recovery-caller]')).to_have_text('caller after resumable close')


@pytest.mark.parametrize('shared',[False,True])
@pytest.mark.parametrize('effect',['before','after','none'])
@pytest.mark.parametrize('during',[False,True])
def test_confirmed_write_history_survives_nested_native_failure(page,viewer_url,shared,effect,during):
    """R126: earlier effective writes remain confirmed beneath newer unpublished input and nested retirement."""
    page.goto(viewer_url+'?ownership_probe=r111&dimension=2'+('' if shared else '&single=1'));plot(page).first.wait_for()
    page.evaluate('()=>{window.historyViews=('+_RENDERER_VIEWS+')();}')
    page.wait_for_function('n=>historyViews.length===n&&historyViews.every(v=>v._plotInitialized&&!v._reacting&&!v._plot_scheduled)',arg=3 if shared else 1)
    result=page.evaluate("""async options=>{
      const roots=historyViews,a=roots[options.shared?1:0],model=a.model;
      model.viewport_update_policy='continuous';await Plotly.relayout(a.container,{'xaxis.range':[1,3]});
      for(let i=0;i<4;i++)await Promise.all(roots.map(v=>v._plot_promise));
      const own=Object.getOwnPropertyDescriptor(model,'viewport');let proto=model,descriptor;
      while(proto&&!descriptor){descriptor=Object.getOwnPropertyDescriptor(proto,'viewport');proto=Object.getPrototypeOf(proto);}
      const expected=Error('expected nested publication');let outer=true,nested=true,caught=false;
      Object.defineProperty(model,'viewport',{configurable:true,get(){return descriptor.get.call(this);},set(next){
        const range=JSON.stringify(next['xaxis.range']);
        if(outer&&range==='[7,9]'){outer=false;descriptor.set.call(this,next);a._setViewport({'xaxis.range':[11,13]});return;}
        if(nested&&range==='[11,13]'){
          nested=false;if(options.effect!=='before')descriptor.set.call(this,next);
          if(options.during)a._alg_graphs_native_lifecycle.terminate();
          if(options.effect!=='none')throw expected;
          return;
        }return descriptor.set.call(this,next);
      }});
      try{
        try{await Plotly.relayout(a.container,{'xaxis.range':[7,9]});}catch(error){if(error!==expected)throw error;caught=true;}
        const state=model._alg_graphs_viewport_state;
        const intermediate={accepted:structuredClone(state.viewport['xaxis.range']),committed:structuredClone(state.committed['xaxis.range']),published:state.published};
        a._alg_graphs_native_lifecycle.terminate();a._alg_graphs_native_lifecycle.terminate();
        for(let i=0;i<4;i++)await Promise.all(roots.filter(v=>v!==a).map(v=>v._plot_promise));
        return {caught,intermediate,model:model.viewport['xaxis.range'],accepted:state.viewport['xaxis.range'],committed:state.committed['xaxis.range'],published:state.published,
          frames:model._alg_graphs_native_publication===undefined,setting:!!a._settingViewport,displays:roots.filter(v=>v!==a).map(v=>v.container._fullLayout.xaxis.range)};
      }finally{if(own)Object.defineProperty(model,'viewport',own);else delete model.viewport;}
    }""",dict(shared=shared,effect=effect,during=during))
    confirmed=[7,9] if effect=='before' else [11,13]
    accepted=confirmed if during else [11,13]
    assert result==dict(caught=effect!='none',intermediate=dict(accepted=accepted,committed=confirmed,published=during or effect!='before'),model=confirmed,accepted=confirmed,
                        committed=confirmed,published=True,frames=True,setting=False,displays=[confirmed,confirmed] if shared else [])
    page.get_by_role('button',name='Close viewport graph',exact=True).click();expect(plot(page)).to_have_count(0)
    page.get_by_label('Independent viewport caller',exact=True).fill('caller after confirmed write history')


@pytest.mark.parametrize('kind,shared,setter_error,action',[(kind,shared,setter_error,action) for kind in ['confirm'] for shared in [False,True] for setter_error in [False,True] for action in ['repair','retire-unrepaired','repeat','supersede']]+[(kind,shared,False,'repair') for kind in ['accept-fail','accept-owned','accept-native'] for shared in [False,True]])
def test_unconfirmed_native_input_has_explicit_retirement_policy(page,viewer_url,kind,shared,setter_error,action):
    """R127: failed inspection is not confirmation, repeated restoration stays owned, and newer input wins."""
    page.goto(viewer_url+'?ownership_probe=r111&dimension=2'+('' if shared else '&single=1'));plot(page).first.wait_for()
    page.evaluate('()=>{window.policyViews=('+_RENDERER_VIEWS+')();}')
    page.wait_for_function('n=>policyViews.length===n&&policyViews.every(v=>v._plotInitialized&&!v._reacting&&!v._plot_scheduled)',arg=3 if shared else 1)
    result=page.evaluate("""async options=>{
      const roots=policyViews,a=roots[options.shared?1:0],model=a.model;
      model.viewport_update_policy='continuous';await Plotly.relayout(a.container,{'xaxis.range':[1,3]});
      for(let i=0;i<4;i++)await Promise.all(roots.map(v=>v._plot_promise));
      const own=Object.getOwnPropertyDescriptor(model,'viewport');let proto=model,descriptor;
      while(proto&&!descriptor){descriptor=Object.getOwnPropertyDescriptor(proto,'viewport');proto=Object.getPrototypeOf(proto);}
      const primary=Error('expected setter failure'),inspection=Error('expected inspection failure');let writing=true,remaining=0,accept=options.kind!=='confirm',caught=false,retireErrors=0;
      Object.defineProperty(model,'viewport',{configurable:true,get(){
        const value=descriptor.get.call(this);
        if(accept){accept=false;if(options.kind==='accept-fail')throw inspection;
          if(options.kind==='accept-owned')this.viewport={'xaxis.range':[11,13]};else a._setViewport({'xaxis.range':[11,13]});}
        if(remaining){remaining--;throw inspection;}return value;
      },set(next){
        descriptor.set.call(this,next);
        if(options.kind==='confirm'&&writing&&JSON.stringify(next['xaxis.range'])==='[7,9]'){
          writing=false;remaining=options.shared?1:options.action==='repeat'?3:options.action==='retire-unrepaired'?2:1;
          if(options.setter_error)throw primary;
        }
      }});
      try{
        try{if(options.kind==='confirm')await Plotly.relayout(a.container,{'xaxis.range':[7,9]});else a._setViewport({'xaxis.range':[7,9]});}
        catch(error){if(error!==inspection&&!(error.errors?.length===2&&error.errors[0]===primary&&error.errors[1]===inspection))throw error;caught=true;}
        const state=model._alg_graphs_viewport_state;
        const intermediate={accepted:structuredClone(state.viewport['xaxis.range']),committed:structuredClone(state.committed['xaxis.range']),published:state.published};
        if(options.action==='supersede'){remaining=0;model.viewport={'xaxis.range':[11,13]};}
        const attempts=options.action==='repeat'?2:options.action==='retire-unrepaired'?1:0;
        for(let i=0;i<attempts;i++){try{a._alg_graphs_native_lifecycle.terminate();}catch(error){if(error!==inspection)throw error;retireErrors++;}}
        remaining=0;a._alg_graphs_native_lifecycle.terminate();a._alg_graphs_native_lifecycle.terminate();
        for(let i=0;i<4;i++)await Promise.all(roots.filter(v=>v!==a).map(v=>v._plot_promise));
        return {caught,intermediate,retireErrors,model:model.viewport['xaxis.range'],accepted:state.viewport['xaxis.range'],committed:state.committed['xaxis.range'],published:state.published,
          restoration:a._alg_graphs_native_lifecycle.restorationPending,frames:model._alg_graphs_native_publication===undefined,setting:!!a._settingViewport,
          displays:roots.filter(v=>v!==a).map(v=>v.container._fullLayout.xaxis.range)};
      }finally{remaining=0;if(own)Object.defineProperty(model,'viewport',own);else delete model.viewport;}
    }""",dict(kind=kind,shared=shared,setter_error=setter_error,action=action))
    newer=kind in ('accept-owned','accept-native')
    intermediate=dict(accepted=[11,13] if newer else [7,9],committed=[11,13] if newer else [7,9] if kind=='confirm' and shared else [1,3],published=newer or kind=='confirm' and shared)
    expected=[11,13] if newer or action=='supersede' else [7,9] if kind=='confirm' and shared else [1,3]
    errors=(2 if action=='repeat' else 1 if action=='retire-unrepaired' else 0) if not shared else 0
    assert result==dict(caught=not newer,intermediate=intermediate,retireErrors=errors,model=expected,accepted=expected,committed=expected,published=True,
                        restoration=False,frames=True,setting=False,displays=[expected,expected] if shared else [])
    page.get_by_role('button',name='Close viewport graph',exact=True).click();expect(plot(page)).to_have_count(0)
    page.get_by_label('Independent viewport caller',exact=True).fill('caller after confirmation policy')


_VIEWPORT_LATE_REPAIR_PROBE = r"""async options => {
 const roots=publicationViews,[b,a,c]=roots,model=a.model;
 model.viewport_update_policy='continuous';
 await Plotly.relayout(b.container,{'xaxis.range':[11,13]});
 for(let i=0;i<4;i++)await Promise.all(roots.map(v=>v._plot_promise));
 c._alg_graphs_native_lifecycle.terminate();
 const own=Object.getOwnPropertyDescriptor(model,'viewport');let proto=model,descriptor;
 while(proto&&!descriptor){descriptor=Object.getOwnPropertyDescriptor(proto,'viewport');proto=Object.getPrototypeOf(proto);}
 const oldError=Error('expected old write'),repairError=Error('expected repair write');
 let armed=true,repairArmed=false,caught=[];
 const leaves=error=>error.errors?Array.from(error.errors).flatMap(leaves):[error];
 Object.defineProperty(model,'viewport',{configurable:true,get(){return descriptor.get.call(this);},set(next){
  if(armed&&next['xaxis.range'][0]===7){
   armed=false;
   const successor=()=>{if(options.kind==='native')b._setViewport({'xaxis.range':structuredClone(b.container._fullLayout.xaxis.range)});else this.viewport={'xaxis.range':[11,13]};};
   if(options.before)successor();
   a._alg_graphs_native_lifecycle.terminate();
   if(!options.before)successor();
   descriptor.set.call(this,next);repairArmed=true;if(options.fail)throw oldError;return;
  }
  if(repairArmed&&options.repair!=='none'&&next['xaxis.range'][0]===11){
   if(options.repair==='after')descriptor.set.call(this,next);throw repairError;
  }
  descriptor.set.call(this,next);
 }});
 try {
  // Call the real native publisher synchronously: repair the provider before
  // independent queued projections run, so their errors are not injected too.
  try{a._setViewport({'xaxis.range':[7,9]});}catch(error){caught=leaves(error);}
  const expected=[...(options.fail?[oldError]:[]),...(options.repair!=='none'?[repairError]:[])];
  if(caught.length!==expected.length||!expected.every(e=>caught.includes(e)))throw Error('Wrong publication/repair error identity');
  const pendingBefore=a._alg_graphs_native_lifecycle.restorationPending;
  repairArmed=false;a._alg_graphs_native_lifecycle.terminate();a._alg_graphs_native_lifecycle.terminate();
  for(let i=0;i<8;i++)await Promise.all(roots.map(v=>v._plot_promise));
  const s=model._alg_graphs_viewport_state;
  return {pendingBefore,model:model.viewport['xaxis.range'],accepted:s.viewport['xaxis.range'],committed:s.committed['xaxis.range'],
   published:s.published,display:b.container._fullLayout.xaxis.range,pending:a._alg_graphs_native_lifecycle.restorationPending,
   frameReleased:model._alg_graphs_native_publication===undefined,projectionReleased:model._alg_graphs_viewport_projection===undefined,setting:!!a._settingViewport};
 }finally{if(own)Object.defineProperty(model,'viewport',own);else delete model.viewport;}
}"""


@pytest.mark.parametrize('kind',['native','owned'])
@pytest.mark.parametrize('fail',[False,True])
@pytest.mark.parametrize('repair',['none','before','after'])
def test_retired_late_write_repairs_newer_confirmed_native_input(page,viewer_url,kind,fail,repair):
    """R128: retired setters retain exact repair through supersession and before/after-effect errors."""
    page.goto(viewer_url+'?ownership_probe=r111&dimension=2');plot(page).first.wait_for()
    page.evaluate('()=>{window.publicationViews=('+_RENDERER_VIEWS+')();}')
    page.wait_for_function('()=>publicationViews.length===3&&publicationViews.every(v=>v._plotInitialized&&!v._reacting&&!v._plot_scheduled)')
    result=page.evaluate(_VIEWPORT_LATE_REPAIR_PROBE,dict(kind=kind,fail=fail,repair=repair))
    assert result==dict(pendingBefore=repair!='none',model=[11,13],accepted=[11,13],committed=[11,13],published=True,
                        display=[11,13],pending=False,frameReleased=True,projectionReleased=True,setting=False)
    caller=page.get_by_label('Independent viewport caller',exact=True);caller.fill('late repair barrier');caller.press('Tab')
    expect(page.locator('[data-caller-changes]')).to_have_text('late repair barrier')
    assert page.evaluate('()=>publicationViews[0].model.viewport["xaxis.range"]')==[11,13]
    page.get_by_role('button',name='Close viewport graph',exact=True).click();expect(plot(page)).to_have_count(0)


@pytest.mark.parametrize('boundary',['model-read','snapshot-read'])
@pytest.mark.parametrize('kind',['owned','native'])
@pytest.mark.parametrize('shared',[False,True])
def test_owned_viewport_capture_keeps_successor_payload_and_token_together(page,viewer_url,boundary,kind,shared):
    """R129: reentry during model inspection or wire detachment cannot resume stale owned work."""
    page.goto(viewer_url+'?ownership_probe=r111&dimension=2'+('' if shared else '&single=1'));plot(page).first.wait_for()
    page.evaluate('()=>{window.publicationViews=('+_RENDERER_VIEWS+')();}')
    page.wait_for_function('n=>publicationViews.length===n&&publicationViews.every(v=>v._plotInitialized&&!v._reacting&&!v._plot_scheduled)',arg=3 if shared else 1)
    result=page.evaluate(r"""async options => {
      const roots=publicationViews,a=roots[0],model=a.model;model.viewport_update_policy='continuous';
      await Plotly.relayout(a.container,{'xaxis.range':[1,3]});for(let i=0;i<4;i++)await Promise.all(roots.map(v=>v._plot_promise));
      const own=Object.getOwnPropertyDescriptor(model,'viewport');let proto=model,descriptor;
      while(proto&&!descriptor){descriptor=Object.getOwnPropertyDescriptor(proto,'viewport');proto=Object.getPrototypeOf(proto);}
      let armed=true,active=0,triggered=false;
      const successor=()=>{armed=false;triggered=true;if(options.kind==='owned')model.viewport={'xaxis.range':[11,13]};else a._setViewport({'xaxis.range':[11,13]});};
      const updates=roots.map(v=>v._updateViewportFromProperty);
      roots.forEach((v,i)=>{v._updateViewportFromProperty=function(){active++;try{return updates[i].call(this);}finally{active--;}};});
      const input={};Object.defineProperty(input,'xaxis.range',{enumerable:true,get(){if(options.boundary==='snapshot-read'&&armed&&active)successor();return [7,9];}});
      Object.defineProperty(model,'viewport',{configurable:true,get(){const value=descriptor.get.call(this);if(options.boundary==='model-read'&&value===input&&armed&&active)successor();return value;},set(next){return descriptor.set.call(this,next);}});
      try {
        model.viewport=input;for(let i=0;i<8;i++)await Promise.all(roots.map(v=>v._plot_promise));
        const s=model._alg_graphs_viewport_state;
        return {triggered,model:model.viewport['xaxis.range'],accepted:s.viewport['xaxis.range'],committed:s.committed['xaxis.range'],published:s.published,
          displays:roots.map(v=>v.container._fullLayout.xaxis.range),pending:s.pendingAxes,setting:!!a._settingViewport};
      }finally{roots.forEach((v,i)=>{v._updateViewportFromProperty=updates[i];});if(own)Object.defineProperty(model,'viewport',own);else delete model.viewport;}
    }""",dict(boundary=boundary,kind=kind))
    assert result==dict(triggered=True,model=[11,13],accepted=[11,13],committed=[11,13],published=True,displays=[[11,13]]*(3 if shared else 1),pending=0,setting=False)
    caller=page.get_by_label('Independent viewport caller',exact=True);caller.fill('owned capture barrier');caller.press('Tab')
    expect(page.locator('[data-caller-changes]')).to_have_text('owned capture barrier')
    assert page.evaluate('()=>publicationViews[0].model.viewport["xaxis.range"]')==[11,13]
    page.get_by_role('button',name='Close viewport graph',exact=True).click();expect(plot(page)).to_have_count(0)


@pytest.mark.parametrize('dimension',[2,3])
@pytest.mark.parametrize('boundary',['native-hook','source'])
@pytest.mark.parametrize('after',[False,True])
@pytest.mark.parametrize('cancel',[False,True])
def test_nested_public_close_resumes_hooks_and_native_buffers(page,viewer_url,dimension,boundary,after,cancel):
    """R130: GUI retry must resume a failed linked renderer pane without direct child cleanup assistance."""
    page.goto(viewer_url+f'?recovery_step=r130&dimension={dimension}&boundary={boundary}&after={int(after)}&cancel={int(cancel)}')
    expect(plot(page)).to_have_count(2)
    tab(page,'Nodes');number(page,'Node size',31)
    wait_plot(page,"p=>{const size=p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').marker.size;return typeof size==='number'?size===31:Array.from(size).every(x=>x===31);}")
    page.get_by_role('button',name='Run recovery case',exact=True).click()
    state=page.locator('[data-recovery-state]');expect(state).to_contain_text('closed')
    assert json.loads(state.text_content())==dict(phase='closed',pending=0,first_pending=1,hooks=0,models=0,renderer_closed=True,disposed=True,visible=False)
    expect(plot(page)).to_have_count(0)
    caller=page.get_by_label('Independent recovery caller',exact=True);caller.fill('caller after nested cleanup');caller.press('Tab')
    expect(page.locator('[data-recovery-caller]')).to_have_text('caller after nested cleanup')


@pytest.mark.parametrize('fail,repair',[(False,'none'),(True,'none'),(False,'before'),(True,'after')])
def test_bounded_protocol_successor_before_retirement_repairs_late_effect(page,viewer_url,fail,repair):
    """R131: the generated earlier-successor order must retain the retiring owner's physical repair."""
    page.goto(viewer_url+'?ownership_probe=r111&dimension=2');plot(page).first.wait_for()
    page.evaluate('()=>{window.publicationViews=('+_RENDERER_VIEWS+')();}')
    page.wait_for_function('()=>publicationViews.length===3&&publicationViews.every(v=>v._plotInitialized&&!v._reacting&&!v._plot_scheduled)')
    result=page.evaluate(_VIEWPORT_LATE_REPAIR_PROBE,dict(kind='native',fail=fail,repair=repair,before=True))
    assert result==dict(pendingBefore=repair!='none',model=[11,13],accepted=[11,13],committed=[11,13],published=True,
                        display=[11,13],pending=False,frameReleased=True,projectionReleased=True,setting=False)
    page.get_by_role('button',name='Close viewport graph',exact=True).click();expect(plot(page)).to_have_count(0)


@pytest.mark.parametrize('before',[False,True])
@pytest.mark.parametrize('fail',[False,True])
def test_bounded_protocol_repair_preserves_unpublished_successor(page,viewer_url,before,fail):
    """R131: physical model repair cannot confirm or discard a successor waiting in the real native throttle timer."""
    page.goto(viewer_url+'?ownership_probe=r111&dimension=2');plot(page).first.wait_for()
    page.evaluate('()=>{window.publicationViews=('+_RENDERER_VIEWS+')();}')
    page.wait_for_function('()=>publicationViews.length===3&&publicationViews.every(v=>v._plotInitialized&&!v._reacting&&!v._plot_scheduled)')
    result=page.evaluate(r"""async options => {
      const roots=publicationViews,[b,a,c]=roots,model=a.model;model.viewport_update_policy='continuous';
      await Plotly.relayout(b.container,{'xaxis.range':[1,3]});for(let i=0;i<4;i++)await Promise.all(roots.map(v=>v._plot_promise));
      c._alg_graphs_native_lifecycle.terminate();
      const own=Object.getOwnPropertyDescriptor(model,'viewport');let proto=model,descriptor;
      while(proto&&!descriptor){descriptor=Object.getOwnPropertyDescriptor(proto,'viewport');proto=Object.getPrototypeOf(proto);}
      const set=window.setTimeout,clear=window.clearTimeout,error=Error('expected old effect');let timer,armed=true,caught=false;
      window.setTimeout=function(fn,delay,...args){const id=set(fn,delay,...args);if(delay>=9000&&delay<=10000)timer={id,fn,args};return id;};
      Object.defineProperty(model,'viewport',{configurable:true,get(){return descriptor.get.call(this);},set(next){
        if(armed&&next['xaxis.range'][0]===7){
          armed=false;
          const successor=()=>{model.viewport_update_throttle=10000;model.viewport_update_policy='throttle';b._updateSetViewportFunction();b._setViewport({'xaxis.range':[2,4]});b._setViewport({'xaxis.range':[11,13]});};
          if(options.before)successor();a._alg_graphs_native_lifecycle.terminate();if(!options.before)successor();
          descriptor.set.call(this,next);if(options.fail)throw error;return;
        }return descriptor.set.call(this,next);
      }});
      try{
        try{a._setViewport({'xaxis.range':[7,9]});}catch(e){if(e!==error)throw e;caught=true;}
        if(!timer)throw Error('Missing real pending native timer');
        const s=model._alg_graphs_viewport_state;
        const intermediate={model:model.viewport['xaxis.range'],accepted:s.viewport['xaxis.range'],committed:s.committed['xaxis.range'],published:s.published,display:b.container._fullLayout.xaxis.range};
        window.setTimeout=set;clear(timer.id);timer.fn(...timer.args);timer=null;
        for(let i=0;i<8;i++)await Promise.all(roots.map(v=>v._plot_promise));
        return {caught,intermediate,model:model.viewport['xaxis.range'],accepted:s.viewport['xaxis.range'],committed:s.committed['xaxis.range'],published:s.published,display:b.container._fullLayout.xaxis.range,pending:s.pendingAxes,repair:a._alg_graphs_native_lifecycle.restorationPending};
      }finally{window.setTimeout=set;if(timer)clear(timer.id);if(own)Object.defineProperty(model,'viewport',own);else delete model.viewport;}
    }""",dict(before=before,fail=fail))
    assert result==dict(caught=fail,intermediate=dict(model=[2,4],accepted=[11,13],committed=[2,4],published=False,display=[1,3]),
                        model=[11,13],accepted=[11,13],committed=[11,13],published=True,display=[11,13],pending=0,repair=False)
    caller=page.get_by_label('Independent viewport caller',exact=True);caller.fill('bounded protocol caller');caller.press('Tab')
    expect(page.locator('[data-caller-changes]')).to_have_text('bounded protocol caller')
    page.get_by_role('button',name='Close viewport graph',exact=True).click();expect(plot(page)).to_have_count(0)


@pytest.mark.parametrize('dimension',[2,3])
@pytest.mark.parametrize('cancel',[False,True])
def test_bounded_protocol_complete_child_observer_is_not_replayed(page,viewer_url,dimension,cancel):
    """R131: a native child acknowledges full physical release before its observer raises; parent retry must preserve idempotence."""
    page.goto(viewer_url+f'?recovery_step=r130&dimension={dimension}&boundary=completed-observer&cancel={int(cancel)}')
    expect(plot(page)).to_have_count(2)
    page.get_by_role('button',name='Run recovery case',exact=True).click()
    state=page.locator('[data-recovery-state]');expect(state).to_contain_text('closed')
    assert json.loads(state.text_content())==dict(phase='closed',pending=0,first_pending=1,hooks=0,models=0,renderer_closed=True,disposed=True,visible=False)
    expect(plot(page)).to_have_count(0)
    caller=page.get_by_label('Independent recovery caller',exact=True);caller.fill('caller after acknowledged cleanup');caller.press('Tab')
    expect(page.locator('[data-recovery-caller]')).to_have_text('caller after acknowledged cleanup')


@pytest.mark.parametrize('dimension',[2,3])
@pytest.mark.parametrize('cancel',[False,True])
@pytest.mark.parametrize('boundary',['reentrant-native','reentrant-owned'])
def test_bounded_protocol_reentrant_parent_retains_unfinished_child(page,viewer_url,dimension,cancel,boundary):
    """R131: reentry through either renderer or GUI inventory preserves a child still releasing native resources."""
    page.goto(viewer_url+f'?recovery_step=r130&dimension={dimension}&boundary={boundary}&cancel={int(cancel)}')
    expect(plot(page)).to_have_count(2)
    page.get_by_role('button',name='Run recovery case',exact=True).click()
    state=page.locator('[data-recovery-state]');expect(state).to_contain_text('closed')
    assert json.loads(state.text_content())==dict(phase='closed',pending=0,first_pending=1,hooks=0,models=0,renderer_closed=True,disposed=True,visible=False)
    expect(plot(page)).to_have_count(0)
    caller=page.get_by_label('Independent recovery caller',exact=True);caller.fill('caller after reentrant cleanup');caller.press('Tab')
    expect(page.locator('[data-recovery-caller]')).to_have_text('caller after reentrant cleanup')


@pytest.mark.parametrize('dimension',[2,3])
@pytest.mark.parametrize('after',[False,True])
@pytest.mark.parametrize('cancel',[False,True])
def test_r132_public_close_releases_exact_document_callback(page,viewer_url,dimension,after,cancel):
    """Native mounted cleanup retires callbacks after provider repair without disturbing caller controls."""
    page.goto(viewer_url+f'?retirement_probe=1&probe=callback&dimension={dimension}&after={int(after)}&cancel={int(cancel)}')
    expect(plot(page)).to_have_count(2)
    page.get_by_role('button',name='Run review case',exact=True).click()
    state=page.locator('[data-review-state]')
    packet=_review_result_packet(state,'callback')
    assert not packet['owned'] and packet['foreign'] and packet['complete'] and packet['pending']==0 and packet['models']==0
    expect(plot(page)).to_have_count(0)
    caller=page.get_by_label('Independent review caller',exact=True)
    caller.fill('caller after repaired callback');caller.press('Tab')
    expect(page.locator('[data-review-caller]')).to_have_text('caller after repaired callback')


_QUEUE_COMMIT_PROBE = r"""async options=>{
     const roots=queueViews,a=roots[0],model=a.model;model.viewport_update_policy='continuous';
     await Plotly.relayout(a.container,{'xaxis.range':[1,3]});for(let i=0;i<4;i++)await Promise.all(roots.map(v=>v._plot_promise));
     let release;const gate=new Promise(resolve=>{release=resolve;});a._plot_promise=gate;
     if(options.queued)model.viewport={'xaxis.range':[5,6]};
     const descriptor=Object.getOwnPropertyDescriptor(a,options.field);let pointer=a[options.field],armed=true,triggered=false;
     Object.defineProperty(a,options.field,{configurable:true,get(){const snapshot=pointer;if(armed){armed=false;if(options.reenter){triggered=true;model.viewport={'xaxis.range':[11,13]};}}return snapshot;},set(next){pointer=next;}});
     try{model.viewport={'xaxis.range':[7,9]};}
     finally{if(descriptor)Object.defineProperty(a,options.field,{...descriptor,value:pointer});else delete a[options.field];release();}
     for(let i=0;i<8;i++)await Promise.all(roots.map(v=>v._plot_promise));
     const s=model._alg_graphs_viewport_state;
     return {triggered,model:model.viewport['xaxis.range'],accepted:s.viewport['xaxis.range'],committed:s.committed['xaxis.range'],published:s.published,displays:roots.map(v=>v.container._fullLayout.xaxis.range),axes:s.pendingAxes};
    }"""


@pytest.mark.parametrize('queued',[False,True])
@pytest.mark.parametrize('field',['_plot_promise','_plot_scheduled'])
@pytest.mark.parametrize('shared',[False,True])
@pytest.mark.parametrize('reenter',[False,True])
def test_r133_queue_commit_preserves_newest_owned_input(page,viewer_url,queued,field,shared,reenter):
    """Scheduler getters cannot replace newer owned input with a stale coalesced segment."""
    page.goto(viewer_url+'?ownership_probe=r111&dimension=2'+('' if shared else '&single=1'))
    plot(page).first.wait_for()
    page.evaluate('()=>{window.queueViews=('+_RENDERER_VIEWS+')();}')
    page.wait_for_function('n=>queueViews.length===n&&queueViews.every(v=>v._plotInitialized&&!v._reacting&&!v._plot_scheduled)',arg=3 if shared else 1)
    packet=page.evaluate(_QUEUE_COMMIT_PROBE,dict(field=field,reenter=reenter,queued=queued))
    expected=[11,13] if reenter else [7,9]
    assert packet['triggered']==reenter and packet['model']==packet['accepted']==packet['committed']==expected
    assert packet['published'] and packet['axes']==0 and all(value==expected for value in packet['displays'])
    caller=page.get_by_label('Independent viewport caller',exact=True)
    caller.fill('queue commit barrier');caller.press('Tab')
    expect(page.locator('[data-caller-changes]')).to_have_text('queue commit barrier')
    stable=page.evaluate('async()=>{for(let i=0;i<8;i++)await Promise.all(queueViews.map(v=>v._plot_promise));return queueViews.map(v=>v.container._fullLayout.xaxis.range);}')
    assert all(value==expected for value in stable)
    page.get_by_role('button',name='Close viewport graph',exact=True).click()
    expect(plot(page)).to_have_count(0)


@pytest.mark.parametrize('dimension',[2,3])
@pytest.mark.parametrize('after',[False,True])
@pytest.mark.parametrize('cancel',[False,True])
@pytest.mark.parametrize('boundary',['layout-mount','accessibility'])
def test_r134_gui_close_uses_repaired_layout_provider(page,viewer_url,dimension,after,cancel,boundary):
    """Native public close drains layout cleanup after replacing a failed provider, with surviving caller UI."""
    page.goto(viewer_url+f'?retirement_probe=1&probe=provider&dimension={dimension}&after={int(after)}&cancel={int(cancel)}&boundary={boundary}')
    expect(plot(page)).to_have_count(2)
    page.get_by_role('button',name='Run review case',exact=True).click()
    state=page.locator('[data-review-state]')
    packet=_review_result_packet(state,'provider')
    assert packet['first'] and all(packet[name]==0 for name in ['pending','models','mounts','accessibility','watchers'])
    expect(plot(page)).to_have_count(0)
    caller=page.get_by_label('Independent review caller',exact=True)
    caller.fill('caller after provider repair');caller.press('Tab')
    expect(page.locator('[data-review-caller]')).to_have_text('caller after provider repair')


_CAMERA_RECEIPT_PROBE = r"""async options=>{
     const a=cameraViews[0];let release;const gate=new Promise(resolve=>{release=resolve;});a._plot_promise=gate;
     const work=[],submit=(payload,sequence)=>a._alg_graphs_submit_relayout(payload,{source:'review-camera',sequence,coalesce_camera:true});
     if(options.queued)work.push(submit({'scene.camera.eye.x':5},1));
     const descriptor=Object.getOwnPropertyDescriptor(a,options.field);let pointer=a[options.field],armed=true;
     if(options.field!=='payload')Object.defineProperty(a,options.field,{configurable:true,get(){const snapshot=pointer;if(armed){armed=false;if(options.reenter)work.push(submit(options.overlap?{'scene.camera.eye.x':11}:{'scene.camera.center.z':11},3));}return snapshot;},set(value){pointer=value;}});
     const payload={};Object.defineProperty(payload,'scene.camera.eye.x',{enumerable:true,get(){if(options.field==='payload'&&armed){armed=false;if(options.reenter)work.push(submit(options.overlap?{'scene.camera.eye.x':11}:{'scene.camera.center.z':11},3));}return 7;}});
     try{work.push(submit(payload,2));}
     finally{if(options.field!=='payload'){if(descriptor)Object.defineProperty(a,options.field,{...descriptor,value:pointer});else delete a[options.field];}release();}
     // These live submissions await native relayout. A later current promise
     // can belong to another caller and is outside this witness's ownership.
     await Promise.all(work);
     return {layout:a.container._fullLayout.scene.camera,native:a.container._fullLayout.scene._scene.getCamera()};
    }"""


@pytest.mark.parametrize('queued',[False,True])
@pytest.mark.parametrize('field',['_plot_promise','_plot_scheduled','payload'])
@pytest.mark.parametrize('overlap',[False,True])
@pytest.mark.parametrize('reenter',[False,True])
def test_r136_camera_fields_keep_receipt_order_through_inspection(page,viewer_url,queued,field,overlap,reenter,camera_snapshot_assertion):
    """Native 3D camera uses the newest overlapping field while retaining disjoint pending fields."""
    page.goto(viewer_url+'?ownership_probe=r111&dimension=3&single=1')
    expect(plot(page)).to_have_count(1)
    page.evaluate('()=>{window.cameraViews=('+_RENDERER_VIEWS+')();}')
    page.wait_for_function('()=>cameraViews.length===1&&cameraViews.every(v=>v._plotInitialized&&!v._reacting&&!v._plot_scheduled)')
    state=page.evaluate(_CAMERA_RECEIPT_PROBE,dict(field=field,overlap=overlap,reenter=reenter,queued=queued))
    expected=11 if overlap and reenter else 7
    assert state['layout']['eye']['x']==expected
    assert state['native']['eye']['x']==pytest.approx(expected,abs=1e-6)
    if reenter and not overlap:assert state['native']['center']['z']==pytest.approx(11,abs=1e-6)
    caller=page.get_by_label('Independent viewport caller',exact=True)
    caller.fill('camera receipt barrier');caller.press('Tab')
    expect(page.locator('[data-caller-changes]')).to_have_text('camera receipt barrier')
    stable=page.evaluate('()=>cameraViews[0].container._fullLayout.scene._scene.getCamera()')
    camera_snapshot_assertion({'native':stable,'revision':None}, {'native':state['native'],'revision':None})
    page.get_by_role('button',name='Close viewport graph',exact=True).click()
    expect(plot(page)).to_have_count(0)


@pytest.mark.parametrize('dimension',[2,3])
@pytest.mark.parametrize('after',[False,True])
@pytest.mark.parametrize('cancel',[False,True])
def test_r137_callback_release_is_one_physical_attempt_per_close(page,viewer_url,dimension,after,cancel):
    """The native GUI and linked pane share a callback attempt and one original error through public close."""
    page.goto(viewer_url+f'?retirement_probe=1&dimension={dimension}&after={int(after)}&cancel={int(cancel)}')
    expect(plot(page)).to_have_count(2)
    page.get_by_role('button',name='Run review case',exact=True).click()
    state=page.locator('[data-review-state]')
    packet=_review_result_packet(state,'callback')
    assert packet['calls']==packet['leaves']==1
    assert not packet['owned'] and packet['foreign'] and packet['complete'] and packet['pending']==0
    expect(plot(page)).to_have_count(0)
    caller=page.get_by_label('Independent review caller',exact=True)
    caller.fill('caller after one attempt');caller.press('Tab')
    expect(page.locator('[data-review-caller]')).to_have_text('caller after one attempt')



_MULTIFIELD_CAMERA_RECEIPT_PROBE = r"""async options=>{
 const {field,drop}=options,a=cameraViews[0],provider=window.Plotly.relayout;
 let installed=null;
 if(drop){
  installed=function(element,payload,...rest){
   const filtered={...payload};
   for(const key of Object.keys(filtered)){
    if((drop==='projection'&&key==='scene.camera.projection.type')||(drop==='up'&&key.startsWith('scene.camera.up.')))delete filtered[key];
   }
   return provider.call(this,element,filtered,...rest);
  };
  window.Plotly.relayout=installed;
 }
 try{
  let release;const gate=new Promise(r=>release=r);a._plot_promise=gate;
  const work=[],submit=(p,n)=>a._alg_graphs_submit_relayout(p,{source:'multifield-camera',sequence:n,coalesce_camera:true});
  work.push(submit({'scene.camera.eye.x':5},1));
  const latest={'scene.camera.center.z':1.3,'scene.camera.projection.type':'orthographic','scene.uirevision':'r4'};
  const newer={'scene.camera.center.z':.9,'scene.camera.up.x':0,'scene.camera.up.y':1,'scene.camera.up.z':1};
  Object.defineProperty(newer,'scene.camera.eye.x',{enumerable:true,get(){work.push(submit(latest,4));return 11;}});
  const outer={'scene.camera.eye.y':2,'scene.camera.eye.z':3,'scene.camera.center.x':.5,'scene.camera.center.y':.4,'scene.camera.center.z':.2,'scene.camera.projection.type':'perspective','scene.uirevision':'r2'};
  let armed=true;const reenter=()=>{if(armed){armed=false;work.push(submit(newer,3));}};
  let descriptor,pointer;
  if(field==='payload')Object.defineProperty(outer,'scene.camera.eye.x',{enumerable:true,get(){reenter();return 7;}});
  else{
   outer['scene.camera.eye.x']=7;descriptor=Object.getOwnPropertyDescriptor(a,field);pointer=a[field];
   Object.defineProperty(a,field,{configurable:true,get(){const value=pointer;reenter();return value;},set(v){pointer=v;}});
  }
  try{work.push(submit(outer,2));}finally{
   if(field!=='payload'){if(descriptor)Object.defineProperty(a,field,{...descriptor,value:pointer});else delete a[field];}release();
  }
  // These live submissions await native relayout. A later current promise
  // can belong to another caller and is outside this witness's ownership.
  await Promise.all(work);
  return {native:a.container._fullLayout.scene._scene.getCamera(),revision:a.container._fullLayout.scene.uirevision};
 }finally{
  if(installed&&window.Plotly.relayout===installed)window.Plotly.relayout=provider;
 }
}"""


def _multifield_camera_history(page,viewer_url,field,drop=None):
    page.goto(viewer_url+'?ownership_probe=r111&dimension=3&single=1')
    expect(plot(page)).to_have_count(1)
    page.evaluate('()=>{window.cameraViews=('+_RENDERER_VIEWS+')();}')
    page.wait_for_function('()=>cameraViews.length===1&&cameraViews.every(v=>v._plotInitialized&&!v._reacting&&!v._plot_scheduled)')
    state=page.evaluate(_MULTIFIELD_CAMERA_RECEIPT_PROBE,dict(field=field,drop=drop))
    caller=page.get_by_label('Independent viewport caller',exact=True)
    caller.fill('multifield camera barrier');caller.press('Tab')
    expect(page.locator('[data-caller-changes]')).to_have_text('multifield camera barrier')
    stable=page.evaluate('()=>({native:cameraViews[0].container._fullLayout.scene._scene.getCamera(),revision:cameraViews[0].container._fullLayout.scene.uirevision})')
    page.get_by_role('button',name='Close viewport graph',exact=True).click()
    expect(plot(page)).to_have_count(0)
    return state,stable


@pytest.mark.parametrize('field',['payload','_plot_promise','_plot_scheduled'])
def test_r139_multifield_camera_survives_independent_server_round_trip(page,viewer_url,field,camera_snapshot_assertion,multifield_camera_reference):
    """Newest overlap, older disjoint fields and non-default projection/up input match independent native geometry before and after a caller event."""
    state,stable=_multifield_camera_history(page,viewer_url,field)
    native=state['native']
    assert native['eye']['x']==pytest.approx(11,rel=0,abs=1e-6)
    assert native['center']['x']==pytest.approx(.5,rel=0,abs=1e-6)
    assert native['center']['z']==pytest.approx(1.3,rel=0,abs=1e-6)
    assert native['projection']['type']=='orthographic' and state['revision']=='r4'
    direction=[native['eye'][key]-native['center'][key] for key in 'xyz']
    up=[native['up'][key] for key in 'xyz']
    assert sum(value*value for value in up)==pytest.approx(1,rel=0,abs=1e-6)
    assert sum(a*b for a,b in zip(direction,up))==pytest.approx(0,rel=0,abs=1e-6)
    assert up[2]>0
    camera_snapshot_assertion(state,multifield_camera_reference)
    camera_snapshot_assertion(stable,state)


@pytest.mark.parametrize('field',['payload','_plot_promise','_plot_scheduled'])
@pytest.mark.parametrize('drop',['projection','up'])
def test_r142_native_camera_witness_detects_discarded_fields(page,viewer_url,field,drop,camera_snapshot_assertion,multifield_camera_reference):
    """A bounded test-page provider loss must fail the intended projection/up assertion while other fields, caller responsiveness and cleanup stay healthy."""
    from copy import deepcopy
    state,stable=_multifield_camera_history(page,viewer_url,field,drop)
    with pytest.raises(AssertionError,match=drop):
        camera_snapshot_assertion(state,multifield_camera_reference)
    expected_loss=deepcopy(multifield_camera_reference)
    expected_loss['native'][drop]=state['native'][drop]
    camera_snapshot_assertion(state,expected_loss)
    camera_snapshot_assertion(stable,state)


@pytest.mark.parametrize('entrypoint',['README.md','AGENTS.md'])
def test_r140_documentation_navigation_reaches_current_evidence(page,entrypoint):
    """Rendered local Markdown links lead both contributor entrypoints through the shared status page to live evidence."""
    from urllib.parse import unquote, urljoin, urlsplit
    from markdown_it import MarkdownIt
    root=Path(__file__).resolve().parents[2]
    origin='http://viewer-docs.test/'
    def document(route):
        path=(root/unquote(urlsplit(route.request.url).path).lstrip('/')).resolve()
        path.relative_to(root)
        if path.suffix!='.md' or not path.is_file():
            route.fulfill(status=404,body='Missing documentation')
            return
        route.fulfill(content_type='text/html',body=MarkdownIt().render(path.read_text(encoding='utf-8')))
    page.route(origin+'**',document)
    page.goto(origin+entrypoint)
    page.get_by_role('link',name='Current viewer status',exact=True).click()
    status_url=origin+'docs/viewer-status.md'
    expect(page).to_have_url(status_url)
    expect(page.get_by_role('heading',level=1)).to_have_text('Current viewer status')
    summary=' '.join(page.locator('body').inner_text().split()).casefold()
    assert 'completed full hosted qualification' not in summary
    assert 'predecessor' in summary and re.search(r'\b(?:pending|in-progress)\b',summary)
    assert re.search(r'\b(?:exact|final)[ -]source\b',summary)
    for role in ['implementation plan','validation results','independent review','dependency compatibility','Historical handoffs']:
        link=page.get_by_role('link',name=role,exact=True)
        destination=urljoin(status_url,link.get_attribute('href'))
        link.click()
        expect(page).to_have_url(destination)
        expect(page.get_by_role('heading',level=1)).to_have_count(1)
        page.go_back()
        expect(page.get_by_role('heading',level=1)).to_have_text('Current viewer status')



def _review_result_packet(state,case):
    """Wait for a complete retirement packet, rather than accepting transient empty markup as completion."""
    expect(state).to_have_text(re.compile(r'^\s*\{.*"case"\s*:\s*"'+re.escape(case)+r'".*\}\s*$',re.S))
    packet=json.loads(state.inner_text())
    assert packet['case']==case
    return packet


@pytest.mark.parametrize('phase',['ready','empty','complete'])
@pytest.mark.parametrize('case',['callback','provider'])
def test_r142_review_packet_waits_for_complete_publication(page,phase,case):
    """A temporary empty HTML pane must not satisfy retirement-result readiness; an already complete packet remains valid."""
    packet=dict(case=case,calls=1,leaves=1,owned=False,foreign=True,complete=True,pending=0)
    page.set_content('<pre data-review-state></pre>')
    page.evaluate("""({phase,packet})=>{
      const target=document.querySelector('[data-review-state]');
      if(phase==='complete'){target.textContent=JSON.stringify(packet);return;}
      target.textContent=phase==='ready'?'ready':'';
      setTimeout(()=>{target.textContent='';setTimeout(()=>{target.textContent=JSON.stringify(packet);},100);},20);
    }""",dict(phase=phase,packet=packet))
    assert _review_result_packet(page.locator('[data-review-state]'),case)==packet



@pytest.mark.parametrize('helper',['receipt','multifield'])
@pytest.mark.parametrize('field',['payload','_plot_promise','_plot_scheduled'])
@pytest.mark.parametrize('after',[False,True],ids=['before-effect','after-effect'])
def test_r143_camera_witness_awaits_owned_provider_not_later_work(page,viewer_url,helper,field,after,camera_snapshot_assertion,multifield_camera_reference):
    """Both witnesses wait for their native provider result, then capture independently of a later caller-owned promise pointer."""
    page.goto(viewer_url+'?ownership_probe=r111&dimension=3&single=1')
    expect(plot(page)).to_have_count(1)
    page.evaluate('()=>{window.cameraViews=('+_RENDERER_VIEWS+')();}')
    page.wait_for_function('()=>cameraViews.length===1&&cameraViews.every(v=>v._plotInitialized&&!v._reacting&&!v._plot_scheduled)')
    probe=_CAMERA_RECEIPT_PROBE if helper=='receipt' else _MULTIFIELD_CAMERA_RECEIPT_PROBE
    page.evaluate(r"""options=>{
      const a=cameraViews[0],originalSubmit=a._alg_graphs_submit_relayout,originalProvider=window.Plotly.relayout;
      const state=window.r143={atGate:false,providerReturned:false,ownedComplete:false,captured:false,settled:false,
        foreignReleased:false,retired:false,error:null,borrowed:false};
      let releaseProvider,releaseForeign,releaseReceipts;
      const providerGate=new Promise(resolve=>releaseProvider=resolve),foreignGate=new Promise(resolve=>releaseForeign=resolve);
      const receiptsGate=new Promise(resolve=>releaseReceipts=resolve),raw=[];
      state.releaseProvider=releaseProvider;
      state.releaseForeign=()=>{state.foreignReleased=true;releaseForeign();};
      const provider=async function(...args){
        let result;
        if(options.after)result=await originalProvider.apply(this,args);
        state.atGate=true;
        await providerGate;
        if(!options.after)result=await originalProvider.apply(this,args);
        state.providerReturned=true;
        return result;
      };
      const submit=function(...args){
        const result=originalSubmit.apply(this,args);raw.push(result);
        return result.then(async value=>{await receiptsGate;return value;});
      };
      state.cleanup=()=>{
        state.retired=true;releaseProvider();state.releaseForeign();releaseReceipts();
        if(a._alg_graphs_submit_relayout===submit)a._alg_graphs_submit_relayout=originalSubmit;
        if(window.Plotly.relayout===provider)window.Plotly.relayout=originalProvider;
        if(state.borrowed&&a._plot_promise===foreignGate)a._plot_promise=state.previous;
      };
      a._alg_graphs_submit_relayout=submit;window.Plotly.relayout=provider;
      const probe="""+probe+r""";
      state.result=probe({field:options.field,queued:true,reenter:true,overlap:true}).then(value=>{
        state.value=value;state.captured=true;
      },error=>{state.error=error.stack??String(error);}).finally(()=>{state.settled=true;});
      // Publish independent work only after every original submission completes.
      // Wrapped receipts return after that publication, deterministically exposing
      // a witness which incorrectly rereads the mutable current promise pointer.
      state.receipts=Promise.all(raw).then(()=>{
        state.ownedComplete=true;
        if(!state.retired){state.previous=a._plot_promise;state.borrowed=true;a._plot_promise=foreignGate;}
        releaseReceipts();
      },error=>{state.error=error.stack??String(error);releaseReceipts();});
    }""",dict(field=field,after=after))
    try:
        page.wait_for_function('()=>r143.atGate||r143.error',timeout=5000)
        assert page.evaluate('()=>({error:r143.error,captured:r143.captured,owned:r143.ownedComplete,returned:r143.providerReturned})')==dict(error=None,captured=False,owned=False,returned=False)
        page.evaluate('()=>r143.releaseProvider()')
        page.wait_for_function('()=>r143.ownedComplete||r143.error',timeout=5000)
        page.wait_for_function('()=>r143.captured||r143.error',timeout=5000)
        packet=page.evaluate('()=>({error:r143.error,owned:r143.ownedComplete,returned:r143.providerReturned,foreignReleased:r143.foreignReleased,value:r143.value})')
        assert packet['error'] is None and packet['owned'] and packet['returned'] and not packet['foreignReleased']
        state=packet['value']
    finally:
        page.evaluate('()=>r143.cleanup()')
        page.wait_for_function('()=>r143.settled',timeout=5000)
        assert page.evaluate('()=>r143.error') is None
    if helper=='multifield':
        camera_snapshot_assertion(state,multifield_camera_reference)
    else:
        assert state['layout']['eye']['x']==pytest.approx(11,rel=0,abs=1e-6)
        assert state['native']['eye']['x']==pytest.approx(11,rel=0,abs=1e-6)
    caller=page.get_by_label('Independent viewport caller',exact=True)
    caller.fill('owned camera completion barrier');caller.press('Tab')
    expect(page.locator('[data-caller-changes]')).to_have_text('owned camera completion barrier')
    stable=page.evaluate('()=>({native:cameraViews[0].container._fullLayout.scene._scene.getCamera(),revision:cameraViews[0].container._fullLayout.scene.uirevision})')
    if helper=='receipt':stable['revision']=None
    camera_snapshot_assertion(stable,dict(native=state['native'],revision=state.get('revision')))
    page.get_by_role('button',name='Close viewport graph',exact=True).click()
    expect(plot(page)).to_have_count(0)



@pytest.mark.parametrize('helper',['receipt','multifield'])
@pytest.mark.parametrize('field',['payload','_plot_promise','_plot_scheduled'])
@pytest.mark.parametrize('wait_first',[False,True],ids=['all-receipts','first-receipt-fault'])
def test_r144_camera_witness_waits_for_each_owned_receipt(page,viewer_url,helper,field,wait_first,camera_snapshot_assertion,multifield_camera_reference):
    """An independently held outer receipt blocks the witness; a first-only fault must violate the same pending assertion without changing native geometry."""
    page.goto(viewer_url+'?ownership_probe=r111&dimension=3&single=1')
    expect(plot(page)).to_have_count(1)
    page.evaluate('()=>{window.cameraViews=('+_RENDERER_VIEWS+')();}')
    page.wait_for_function('()=>cameraViews.length===1&&cameraViews.every(v=>v._plotInitialized&&!v._reacting&&!v._plot_scheduled)')
    probe=_CAMERA_RECEIPT_PROBE if helper=='receipt' else _MULTIFIELD_CAMERA_RECEIPT_PROBE
    if wait_first:
        assert probe.count('await Promise.all(work);')==1
        probe=probe.replace('await Promise.all(work);','await work[0];')
    page.evaluate(r"""options=>{
      const a=cameraViews[0],original=a._alg_graphs_submit_relayout;
      const state=window.r144={unchanged:0,held:0,atGate:false,outerReturned:false,released:false,
        nativeComplete:false,captured:false,settled:false,error:null};
      let release;const outerGate=new Promise(resolve=>release=resolve),raw=[];
      state.releaseReceipt=()=>{state.released=true;release();};
      const submit=function(payload,token){
        const result=original.call(this,payload,token);raw.push(result);
        if(token.sequence!==2){state.unchanged++;state.firstReceipt??=result;return result;}
        // Sequence 2 is the outer call, returned after its nested submissions.
        // Only this receipt is held. Observation never changes earlier receipts.
        state.held++;
        state.outerReceipt=result.then(async value=>{
          state.atGate=true;await outerGate;state.outerReturned=true;return value;
        });
        return state.outerReceipt;
      };
      state.cleanup=()=>{
        state.releaseReceipt();
        if(a._alg_graphs_submit_relayout===submit)a._alg_graphs_submit_relayout=original;
      };
      a._alg_graphs_submit_relayout=submit;
      const probe="""+probe+r""";
      state.result=probe({field:options.field,queued:true,reenter:true,overlap:true}).then(value=>{
        state.value=value;state.captured=true;
      },error=>{state.error=error.stack??String(error);}).finally(()=>{state.settled=true;});
      state.observation=Promise.all(raw).then(()=>{state.nativeComplete=true;},error=>{state.error=error.stack??String(error);});
    }""",dict(field=field))
    try:
        page.wait_for_function('()=>r144.error||(r144.atGate&&r144.nativeComplete)',timeout=5000)
        if wait_first:
            page.wait_for_function('()=>r144.captured||r144.error',timeout=5000)
        packet=page.evaluate('()=>({error:r144.error,earlier:r144.unchanged,held:r144.held,distinct:r144.firstReceipt!==r144.outerReceipt,nativeComplete:r144.nativeComplete,released:r144.released,outerReturned:r144.outerReturned,captured:r144.captured})')
        assert packet['error'] is None and packet['earlier']>0 and packet['held']==1 and packet['distinct'] and packet['nativeComplete']
        assert not packet['released'] and not packet['outerReturned']
        def require_pending():
            assert not packet['captured'], 'Witness captured before final owned receipt returned'
        if wait_first:
            with pytest.raises(AssertionError,match='final owned receipt'):
                require_pending()
        else:
            require_pending()
        page.evaluate('()=>r144.releaseReceipt()')
        page.wait_for_function('()=>r144.captured||r144.error',timeout=5000)
        assert page.evaluate('()=>r144.error') is None
        state=page.evaluate('()=>r144.value')
    finally:
        page.evaluate('()=>r144.cleanup()')
        page.wait_for_function('()=>r144.settled&&(r144.outerReturned||r144.error)',timeout=5000)
        assert page.evaluate('()=>r144.error') is None
    if helper=='multifield':
        camera_snapshot_assertion(state,multifield_camera_reference)
    else:
        assert state['layout']['eye']['x']==pytest.approx(11,rel=0,abs=1e-6)
        assert state['native']['eye']['x']==pytest.approx(11,rel=0,abs=1e-6)
    caller=page.get_by_label('Independent viewport caller',exact=True)
    caller.fill('independent owned receipt barrier');caller.press('Tab')
    expect(page.locator('[data-caller-changes]')).to_have_text('independent owned receipt barrier')
    stable=page.evaluate('()=>({native:cameraViews[0].container._fullLayout.scene._scene.getCamera(),revision:cameraViews[0].container._fullLayout.scene.uirevision})')
    if helper=='receipt':stable['revision']=None
    camera_snapshot_assertion(stable,dict(native=state['native'],revision=state.get('revision')))
    page.get_by_role('button',name='Close viewport graph',exact=True).click()
    expect(plot(page)).to_have_count(0)



@pytest.mark.parametrize('shadow',[False,True],ids=['document-css','shadow-css'])
def test_tab_input_waits_for_document_and_imported_styles(page,shadow):
    """A visible tab cannot receive input before active imported CSS and document idle; the eventual native click is single and trusted."""
    page.set_content('<div id="shell"></div>')
    held=[]
    page.route('http://viewer-styles.test/delayed.css',lambda route:held.append(route))
    with page.expect_request('http://viewer-styles.test/delayed.css'):
        page.evaluate("""shadow=>{
          window.Bokeh={documents:[{is_idle:false}]};
          const shell=document.querySelector('#shell'),root=shadow?shell.attachShadow({mode:'open'}):shell;
          const button=document.createElement('button');button.role='tab';button.textContent='Nodes';button.setAttribute('aria-selected','false');
          window.styleClicks={count:0,trusted:false};
          button.addEventListener('click',event=>{styleClicks.count++;styleClicks.trusted=event.isTrusted;button.setAttribute('aria-selected','true');});
          root.appendChild(button);window.styleInitialY=button.getBoundingClientRect().y;
          const link=window.styleProbeLink=document.createElement('link');link.rel='stylesheet';link.href='http://viewer-styles.test/delayed.css';
          (shadow?root:document.head).appendChild(link);
        }""",shadow)
    assert page.evaluate(_PAGE_STYLES_READY) is False
    page.evaluate('()=>{Bokeh.documents[0].is_idle=true;}')
    assert page.evaluate(_PAGE_STYLES_READY) is False
    assert len(held)==1
    button=page.get_by_role('tab',name='Nodes',exact=True);before=page.evaluate('styleInitialY')
    held[0].fulfill(content_type='text/css',body='button { display:block; margin-top:60px; }')
    page.evaluate('()=>{Bokeh.documents[0].is_idle=false;}')
    page.wait_for_function('()=>styleProbeLink.sheet!==null',timeout=5000)
    assert page.evaluate(_PAGE_STYLES_READY) is False
    page.evaluate('()=>{Bokeh.documents[0].is_idle=true;}')
    tab(page,'Nodes')
    assert button.bounding_box()['y']>=before+50
    assert page.evaluate('()=>styleClicks')==dict(count=1,trusted=True)


@pytest.mark.parametrize('tab_name',TABS[1:])
def test_r145_audit_rejects_lost_tab_input_before_axe(viewer,tab_name,request,monkeypatch):
    """A missing gesture must fail the real audit's selected-tab prerequisite for every nondefault tab and dimension."""
    from playwright.sync_api import Locator
    target=viewer.get_by_role('tab',name=tab_name,exact=True)
    target_id=target.get_attribute('id');assert target_id
    expect(target).to_have_attribute('aria-selected','false')
    attempts=[];original=Locator.click
    def lost_click(locator,*args,**kwargs):
        if locator.page is viewer and locator.get_attribute('id')==target_id:
            attempts.append(target_id);return
        return original(locator,*args,**kwargs)
    monkeypatch.setattr(Locator,'click',lost_click)
    monkeypatch.setattr(Axe,'run',lambda *args,**kwargs:pytest.fail('Axe started before requested tab validation'))
    with pytest.raises(AssertionError,match='aria-selected'):
        _audit_tab_accessibility(viewer,tab_name,request.node.nodeid)
    assert attempts==[target_id]
    expect(viewer.get_by_role('tab',name='General',exact=True)).to_have_attribute('aria-selected','true')


@pytest.mark.parametrize('boundary',['controls','labelledby'])
def test_r145_audit_rejects_wrong_panel_association_before_axe(viewer,boundary,request,monkeypatch):
    """An attribute-read fault cannot qualify a visible panel with inconsistent reciprocal ARIA identity."""
    from playwright.sync_api import Locator
    tab(viewer,'Nodes')
    header=viewer.get_by_role('tab',name='Nodes',exact=True)
    target_id=header.get_attribute('id');original=Locator.get_attribute
    def mismatched_identity(locator,attribute,*args,**kwargs):
        value=original(locator,attribute,*args,**kwargs)
        field='aria-controls' if boundary=='controls' else 'id'
        if locator.page is viewer and attribute==field and original(locator,'id')==target_id:
            return 'r145-unrelated-panel'
        return value
    # Inject at the read boundary; native reconciliation may repair DOM edits.
    monkeypatch.setattr(Locator,'get_attribute',mismatched_identity)
    monkeypatch.setattr(Axe,'run',lambda *args,**kwargs:pytest.fail('Axe started before panel association validation'))
    with pytest.raises(AssertionError,match='r145-unrelated-panel|aria-labelledby'):
        _audit_tab_accessibility(viewer,'Nodes',request.node.nodeid)



def test_r145_full_audit_waits_for_imported_panel_css(viewer,request,monkeypatch):
    """The real Nodes audit must load imported shadow-root CSS before its single trusted tab gesture in either dimension."""
    from playwright.sync_api import Page
    header=viewer.get_by_role('tab',name='Nodes',exact=True)
    held=[];released=[]
    def intercept(route):
        held.append(route)
        viewer.evaluate('()=>{window.r145RouteReady=true;}')
    viewer.route('http://viewer-styles.test/r145.css',intercept)
    with viewer.expect_request('http://viewer-styles.test/r145.css'):
        header.evaluate("""element=>{
          const link=window.r145Sheet=document.createElement('link');link.rel='stylesheet';link.href='http://viewer-styles.test/r145.css';
          element.getRootNode().appendChild(link);window.r145Inputs=[];
          element.addEventListener('click',event=>r145Inputs.push({trusted:event.isTrusted,loaded:r145Sheet.sheet!==null}));
        }""")
    viewer.wait_for_function('()=>window.r145RouteReady===true',timeout=5000)
    assert viewer.evaluate('()=>r145Sheet.sheet===null')
    assert len(held)==1
    original=Page.wait_for_function
    def ready_after_release(page,expression,*args,**kwargs):
        if page is viewer and expression==_PAGE_STYLES_READY and not released:
            assert not viewer.evaluate(_PAGE_STYLES_READY)
            assert viewer.evaluate('()=>r145Inputs.length')==0
            held[0].fulfill(content_type='text/css',body='.bk-tab { margin-top: 16px !important; }');released.append(True)
        return original(page,expression,*args,**kwargs)
    monkeypatch.setattr(Page,'wait_for_function',ready_after_release)
    _audit_tab_accessibility(viewer,'Nodes',request.node.nodeid)
    assert released==[True]
    assert viewer.evaluate('()=>r145Inputs')==[dict(trusted=True,loaded=True)]


@pytest.mark.parametrize(('tab_name','mode'),
    [pytest.param(name,'none',id=f'{name.lower()}-none') for name in TABS]
    +[pytest.param('General','thin',id='general-thin'),pytest.param('General','minimum',id='general-minimum')])
def test_focus_outline_audit_checks_early_control(viewer,tab_name,mode,request,monkeypatch):
    """The real audit must reject missing/1px early outlines, accept 2px, and restore only the owned CSS property in either dimension."""
    from hashlib import sha256
    from playwright.sync_api import Keyboard
    viewer.evaluate('()=>{window.focusOutlineFault={target:null,visits:[],injections:0};}')
    native_press=Keyboard.press
    def style_first_control(keyboard,key,*args,**kwargs):
        value=native_press(keyboard,key,*args,**kwargs)
        if keyboard is viewer.keyboard and key=='Tab':
            viewer.evaluate("""mode=>{
              let e=document.activeElement;while(e?.shadowRoot?.activeElement)e=e.shadowRoot.activeElement;
              const index=e?.dataset?.gvTestFocus;if(index===undefined)return;
              const f=focusOutlineFault;f.visits.push(Number(index));
              if(f.target)return;
              const before=getComputedStyle(e);f.before={style:before.outlineStyle,width:parseFloat(before.outlineWidth)};
              f.target=e;f.index=Number(index);f.property=mode==='none'?'outline-style':'outline-width';
              f.previous=e.style.getPropertyValue(f.property);f.priority=e.style.getPropertyPriority(f.property);
              f.hadStyle=e.hasAttribute('style');f.installed=mode==='none'?'none':mode==='thin'?'1px':'2px';
              e.style.setProperty(f.property,f.installed,'important');f.injections++;
              const after=getComputedStyle(e);f.after={style:after.outlineStyle,width:parseFloat(after.outlineWidth)};
            }""",mode)
        return value
    monkeypatch.setattr(Keyboard,'press',style_first_control)
    report=None
    try:
        if mode=='minimum':
            report=_audit_tab_accessibility(viewer,tab_name,request.node.nodeid)
        else:
            with pytest.raises(AssertionError,match='Insufficient focus outline') as error:
                _audit_tab_accessibility(viewer,tab_name,request.node.nodeid)
    finally:
        packet=viewer.evaluate("""()=>{
          const f=focusOutlineFault;let restored=false;
          if(f.target&&f.target.style.getPropertyValue(f.property)===f.installed&&f.target.style.getPropertyPriority(f.property)==='important'){
            if(f.previous)f.target.style.setProperty(f.property,f.previous,f.priority);else f.target.style.removeProperty(f.property);
            if(!f.hadStyle&&f.target.style.length===0)f.target.removeAttribute('style');restored=true;
          }
          let active=document.activeElement;while(active?.shadowRoot?.activeElement)active=active.shadowRoot.activeElement;
          return {index:f.index,injections:f.injections,visits:f.visits,before:f.before,after:f.after,restored,
            last_index:active?.dataset?.gvTestFocus??null};
        }""")
        packet['control_count']=viewer.get_by_role('tabpanel',name=tab_name,exact=True).locator('[data-gv-test-focus]').count()
        folder=Path('build/browser-accessibility');folder.mkdir(parents=True,exist_ok=True)
        (folder/('fault-'+sha256(request.node.nodeid.encode()).hexdigest()[:16]+'.json')).write_text(json.dumps(dict(mode=mode,requested_tab=tab_name,**packet)),encoding='utf-8')
    assert packet['injections']==1 and packet['restored']
    assert packet['before']['style'] not in ('none','hidden') and packet['before']['width']>=2
    count=packet['control_count']
    assert count>=1
    if mode=='minimum':
        assert packet['after']['width']==2 and report['control_count']==count
        assert any(row['index']==packet['index'] and row['outline_width']==2 for row in report['observations'])
    else:
        assert (packet['after']['style']=='none' if mode=='none' else packet['after']['width']==1)
        assert packet['visits']==[packet['index']]
        assert f"control {packet['index']}" in str(error.value)


@pytest.mark.parametrize('failure',['before-traversal','outline','publication','publication-after-effect'])
def test_r146_repeated_audit_invalidates_only_owned_success_and_recovers(viewer,request,monkeypatch,failure):
    """R149: precommit failures invalidate success; post-rename errors preserve committed evidence, propagate and permit recovery."""
    from hashlib import sha256
    from playwright.sync_api import Keyboard
    folder=Path('build/browser-accessibility');name=sha256(request.node.nodeid.encode()).hexdigest()[:16]
    ledger=folder/f'focus-{name}.json';history=folder/f'r146-history-{name}.json'
    packet=dict(failure=failure,recovered=False)
    try:
        healthy=_audit_tab_accessibility(viewer,'General',request.node.nodeid)
        assert json.loads(ledger.read_text(encoding='utf-8'))==healthy
        history.write_text('unrelated historical evidence',encoding='utf-8')
        viewer.evaluate('()=>{window.r146Outline=null;}')
        native_press=Keyboard.press;native_replace=Path.replace;publications=[];committed=[]
        def fail_before_traversal(*args,**kwargs):
            raise RuntimeError('R146 pre-traversal sentinel')
        def press(keyboard,key,*args,**kwargs):
            value=native_press(keyboard,key,*args,**kwargs)
            if keyboard is viewer.keyboard and key=='Tab':
                viewer.evaluate("""()=>{let e=document.activeElement;while(e?.shadowRoot?.activeElement)e=e.shadowRoot.activeElement;
                  if(window.r146Outline||e?.dataset?.gvTestFocus===undefined)return;
                  window.r146Outline={e,value:e.style.getPropertyValue('outline-width'),priority:e.style.getPropertyPriority('outline-width'),had:e.hasAttribute('style')};
                  e.style.setProperty('outline-width','1px','important');}""")
            return value
        def fail_publication(path,target):
            if Path(target)==ledger:
                publications.append(str(path))
                if failure=='publication-after-effect':
                    payload=path.read_bytes();identity=path.stat()
                    native_replace(path,target)
                    committed.append((payload,identity.st_dev,identity.st_ino))
                raise OSError('R146 publication sentinel')
            return native_replace(path,target)
        try:
            with monkeypatch.context() as patch:
                if failure=='before-traversal':patch.setitem(globals(),'tab',fail_before_traversal)
                elif failure=='outline':patch.setattr(Keyboard,'press',press)
                else:patch.setattr(Path,'replace',fail_publication)
                expected=(RuntimeError,'R146 pre-traversal') if failure=='before-traversal' else ((AssertionError,'Insufficient focus outline') if failure=='outline' else (OSError,'R146 publication'))
                with pytest.raises(expected[0],match=expected[1]):
                    _audit_tab_accessibility(viewer,'General',request.node.nodeid)
        finally:
            packet['restored']=viewer.evaluate("""()=>{const f=window.r146Outline;if(!f)return null;
              if(f.e.style.getPropertyValue('outline-width')!=='1px'||f.e.style.getPropertyPriority('outline-width')!=='important')return false;
              if(f.value)f.e.style.setProperty('outline-width',f.value,f.priority);else f.e.style.removeProperty('outline-width');
              if(!f.had&&!f.e.style.length)f.e.removeAttribute('style');return true;}""")
            present=ledger.exists()
            installed=(len(committed)==1 and present and ledger.read_bytes()==committed[0][0]
                       and (ledger.stat().st_dev,ledger.stat().st_ino)==committed[0][1:])
            packet.update(ledger_present=present,publication_committed=installed,stale_success=present and not installed,
                          temporary_files=[p.name for p in folder.glob(f'focus-{name}-*.tmp')],
                          unrelated_preserved=history.read_text(encoding='utf-8')=='unrelated historical evidence',publication_faults=len(publications))
        assert not packet['stale_success'] and not packet['temporary_files'] and packet['unrelated_preserved']
        if failure=='outline':assert packet['restored'] is True
        assert packet['ledger_present']==packet['publication_committed']==(failure=='publication-after-effect')
        if failure.startswith('publication'):assert len(publications)==1
        recovered=_audit_tab_accessibility(viewer,'General',request.node.nodeid)
        assert json.loads(ledger.read_text(encoding='utf-8'))==recovered
        packet['recovered']=True
    finally:
        history.unlink(missing_ok=True)
        (folder/f'freshness-{name}.json').write_text(json.dumps(packet,indent=2),encoding='utf-8')



def test_owned_size_controls_keep_native_geometry_and_close(viewer, viewer_url):
    """R152: native Height/Width commits reach the plot and survive style edits before owned cleanup."""
    dimension = diagnostics(viewer)['dimension']
    viewer.goto(viewer_url + f'?dimension={dimension}&tab_reliability=1')
    plot(viewer).wait_for()
    tab(viewer, 'General')
    height = viewer.get_by_label('Height', exact=True)
    width = viewer.get_by_label('Width', exact=True)
    h = float(height.get_attribute('aria-valuenow')) + 1
    w = float(width.get_attribute('aria-valuenow')) + 1
    height.press('ArrowRight')
    wait_plot(viewer, '(p,h)=>p._fullLayout.height===h', h)
    width.press('ArrowRight')
    wait_plot(viewer, '(p,w)=>p._fullLayout.width===w', w)
    tab(viewer, 'Nodes')
    number(viewer, 'Node size', 24)
    wait_plot(viewer, '(p,size)=>p._fullLayout.height===size[0]&&p._fullLayout.width===size[1]', [h,w])
    viewer.get_by_role('button', name='Close main viewer', exact=True).click()
    expect(plot(viewer)).to_have_count(0)


@pytest.mark.parametrize('after', [False, True], ids=['before-effect','after-effect'])
def test_camera_evidence_records_held_provider_without_losing_later_input(viewer, request, after):
    """R154: held native work exposes intent/effect separation while a later actual key remains authoritative."""
    viewer.get_by_role('button', name='Command camera then reject stale event', exact=True).click()
    wait_state(viewer, 'dimension', 3)
    tab(viewer, 'Camera')
    radius = viewer.get_by_label('Camera r', exact=True)
    wait_plot(viewer, 'p=>Math.abs(Math.hypot(...Object.values(p._fullLayout.scene._scene.getCamera().eye))-4)<1e-6')
    viewer.wait_for_function("e=>Number(e.getAttribute('aria-valuenow'))===4", arg=radius.element_handle())
    with _camera_failure_evidence(viewer, request.node.nodeid, defer_release=request.addfinalizer) as witness:
        target = plot(viewer).element_handle()
        viewer.evaluate("""({target,after})=>{
          const original=Plotly.relayout;let release;
          const gate=new Promise(resolve=>release=resolve);
          window.r154Gate={entered:false,returned:false,release,original,after};
          r154Gate.provider=async function(p,payload,...args){
            if(p===target&&!r154Gate.entered&&Object.keys(payload).some(k=>k.startsWith('scene.camera'))){
              r154Gate.entered=true;
              let result;
              if(after)result=await original.call(this,p,payload,...args);
              await gate;
              if(!after)result=await original.call(this,p,payload,...args);
              r154Gate.returned=true;return result;
            }
            return original.call(this,p,payload,...args);
          };Plotly.relayout=r154Gate.provider;
        }""", dict(target=target,after=after))
        try:
            radius.press('ArrowRight')
            viewer.wait_for_function('()=>r154Gate.entered')
            radius.press('ArrowRight')
            viewer.wait_for_function("s=>s.snapshot().events.some(e=>e.kind.endsWith(':commit')&&e.value.value===4.2)", arg=witness)
            packet = _camera_snapshot(viewer, witness, request.node.nodeid)
            assert not packet['capture_errors'] and not packet['frontend']['errors']
            assert len(packet['frontend']['providers']) == 1
            assert packet['backend']['camera_parameters']['r'] == pytest.approx(4.2)
            native = packet['frontend']['native_camera']['eye']
            assert math.hypot(*native.values()) == pytest.approx(4.1 if after else 4., abs=1e-6)
            name = __import__('hashlib').sha256(request.node.nodeid.encode()).hexdigest()[:16]
            folder = Path('build/browser-proof');folder.mkdir(parents=True,exist_ok=True)
            (folder/f'camera-held-{name}.json').write_text(json.dumps(packet,indent=2,allow_nan=False),encoding='utf-8')
        finally:
            viewer.evaluate('()=>{r154Gate.release();if(Plotly.relayout===r154Gate.provider)Plotly.relayout=r154Gate.original;}')
        viewer.wait_for_function('()=>r154Gate.returned')
        wait_plot(viewer, 'p=>Math.abs(Math.hypot(...Object.values(p._fullLayout.scene._scene.getCamera().eye))-4.2)<1e-6')
        tab(viewer, 'Nodes');number(viewer, 'Node size', 24)
        wait_plot(viewer, 'p=>Math.abs(Math.hypot(...Object.values(p._fullLayout.scene._scene.getCamera().eye))-4.2)<1e-6')



def test_camera_failure_bundle_preserves_primary_and_live_controls(viewer, request):
    """R154: a real-browser failed check retains its primary error and a complete bounded observation bundle."""
    from hashlib import sha256
    primary = AssertionError('R154 intentional diagnostic witness')
    with pytest.raises(AssertionError) as caught:
        with _camera_failure_evidence(viewer, request.node.nodeid, defer_release=request.addfinalizer): raise primary
    assert caught.value is primary
    name = sha256(request.node.nodeid.encode()).hexdigest()[:16]
    packet = json.loads((Path('build/browser-proof')/f'camera-failure-{name}.json').read_text())
    assert packet['failure'] == dict(type='AssertionError',message=str(primary))
    assert not packet['capture_errors'] and not packet['frontend']['errors']
    assert len(packet['frontend']['providers']) == 1
    assert len(packet['frontend']['events']) <= 128
    assert isinstance(packet['backend']['camera_epoch'],int)
    tab(viewer, 'Nodes');number(viewer, 'Node size', 24)
    wait_state(viewer,'node_size',24)


@pytest.mark.parametrize('stage', ['attach','release'])
@pytest.mark.parametrize('after', [False,True])
def test_r157_camera_observers_release_real_signal_faults(viewer,request,stage,after):
    """Real Bokeh listeners survive caller ownership, partial acquisition, independent release and repaired retry."""
    witness=viewer.evaluate_handle(_CAMERA_DIAGNOSTICS)
    try:
        result=witness.evaluate("""(state,options)=>{
          const model=window.Bokeh.documents.flatMap(doc=>[...doc._all_models.values()]).find(m=>m.properties?.commit&&m.properties?.revision);
          if(!model)throw Error('Missing native camera commit model');
          const signal=model.properties.commit.change,connect=signal.connect,disconnect=signal.disconnect;
          const ownConnect=Object.getOwnPropertyDescriptor(signal,'connect'),ownDisconnect=Object.getOwnPropertyDescriptor(signal,'disconnect');
          const owned=new Set(),primary=Error('controlled diagnostic fault');let repaired=false,calls=0;
          const caller=()=>calls++;connect.call(signal,caller);
          signal.connect=function(fn){
            owned.add(fn);
            if(options.stage==='attach'&&!options.after&&!repaired)throw primary;
            const result=connect.call(signal,fn);
            if(options.stage==='attach'&&options.after&&!repaired)throw primary;
            return result;
          };
          signal.disconnect=function(fn){
            if(fn===caller)throw Error('Diagnostic tried to release caller');
            if(options.stage==='release'&&!options.after&&!repaired)throw primary;
            const result=disconnect.call(signal,fn);
            if(options.stage==='release'&&options.after&&!repaired)throw primary;
            return result;
          };
          try {
            let caught;
            if(options.stage==='attach')try{state.attach();}catch(e){caught=e;}
            else {state.attach();try{state.dispose();}catch(e){caught=e;}}
            if(options.stage==='attach' ? caught!==primary : caught?.errors?.[0]!==primary)throw Error('Primary diagnostic error was lost');
            const failed=state.snapshot();
            if(!failed.lifecycle.retired||failed.lifecycle.pending_releases!==(options.stage==='attach'?0:1))throw Error('Incorrect pending release ownership');
            repaired=true;state.dispose();state.dispose();
            if(state.snapshot().lifecycle.pending_releases!==0)throw Error('Unfinished cleanup');
            for(const fn of owned)if(disconnect.call(signal,fn)!==false)throw Error('Owned native listener remained registered');
            signal.emit();if(calls!==1)throw Error('Caller observer was changed');
            return {owned:owned.size,retired:state.snapshot().lifecycle.retired,caller_calls:calls};
          } finally {
            repaired=true;
            if(ownConnect)Object.defineProperty(signal,'connect',ownConnect);else delete signal.connect;
            if(ownDisconnect)Object.defineProperty(signal,'disconnect',ownDisconnect);else delete signal.disconnect;
            try{state.dispose();}finally{disconnect.call(signal,caller);}
          }
        }""",dict(stage=stage,after=after))
        assert result==dict(owned=1,retired=True,caller_calls=1)
    finally:
        try: witness.evaluate('state=>state.dispose()')
        finally: witness.dispose()
    from hashlib import sha256
    folder=Path('build/browser-proof');folder.mkdir(parents=True,exist_ok=True)
    identity=sha256(request.node.nodeid.encode()).hexdigest()[:16]
    (folder/f'observer-recovery-{identity}.json').write_text(json.dumps(dict(stage=stage,after=after,result=result),allow_nan=False),encoding='utf-8')
    tab(viewer,'Nodes');number(viewer,'Node size',24)
    wait_state(viewer,'node_size',24)


@pytest.mark.parametrize('error_kind',['ordinary','unprintable'])
def test_r158_camera_errors_are_bounded_and_remain_visible_after_recovery(viewer,request,error_kind):
    """A real failing Bokeh getter bounds diagnostic errors, recovers observation and leaves controls healthy."""
    witness=viewer.evaluate_handle(_CAMERA_DIAGNOSTICS)
    try:
        packet=witness.evaluate("""(state,errorKind)=>{
          state.attach();
          const model=window.Bokeh.documents.flatMap(doc=>[...doc._all_models.values()]).find(m=>m.properties?.commit&&m.properties?.revision);
          const descriptor=Object.getOwnPropertyDescriptor(model,'commit'),signal=model.properties.commit.change;
          try {
            const error=errorKind==='ordinary'?Error('controlled bounded observation failure'):{toString(){throw Error('controlled formatting failure');}};
            Object.defineProperty(model,'commit',{configurable:true,get(){throw error;}});
            for(let i=0;i<200;i++)signal.emit();
            const failed=state.snapshot();
            if(descriptor)Object.defineProperty(model,'commit',descriptor);else delete model.commit;
            signal.emit();const recovered=state.snapshot();
            state.dispose();return {failed,recovered,retired:state.snapshot()};
          } finally {
            if(descriptor)Object.defineProperty(model,'commit',descriptor);else delete model.commit;
            state.dispose();
          }
        }""",error_kind)
        if error_kind=='unprintable':assert set(packet['failed']['errors'])=={'Unprintable diagnostic error'}
        assert len(packet['failed']['errors'])==128 and packet['failed']['dropped_errors']==72
        assert packet['recovered']['errors']==packet['failed']['errors']
        assert len(packet['recovered']['events'])>len(packet['failed']['events'])
        assert packet['retired']['lifecycle']==dict(retired=True,pending_releases=0)
        from hashlib import sha256
        folder=Path('build/browser-proof');folder.mkdir(parents=True,exist_ok=True)
        name=sha256(request.node.nodeid.encode()).hexdigest()[:16]
        (folder/f'bounded-errors-{name}.json').write_text(json.dumps(packet,allow_nan=False),encoding='utf-8')
    finally:
        try:witness.evaluate('state=>state.dispose()')
        finally:witness.dispose()
    tab(viewer,'Nodes');number(viewer,'Node size',24)
    wait_state(viewer,'node_size',24)


@pytest.mark.parametrize('after',[False,True])
def test_r161_failed_diagnostic_release_keeps_retry_handle_and_native_caller(viewer,request,after):
    """The Python owner retains a live handle until native listener release succeeds, then disposes it once."""
    from playwright.sync_api import Error as PlaywrightError
    deferred=[];proof=None;witness=None;handle_closed=False
    try:
        with pytest.raises(BaseExceptionGroup):
            with _camera_failure_evidence(viewer,request.node.nodeid,defer_release=deferred.append) as witness:
                witness.evaluate("""(state,after)=>{
                  const model=window.Bokeh.documents.flatMap(doc=>[...doc._all_models.values()]).find(m=>m.properties?.commit&&m.properties?.revision);
                  const signal=model.properties.commit.change,disconnect=signal.disconnect,own=Object.getOwnPropertyDescriptor(signal,'disconnect');
                  const proof={signal,disconnect,handlers:[],calls:0};proof.caller=()=>proof.calls++;
                  signal.connect(proof.caller);
                  signal.disconnect=function(fn){
                    if(fn===proof.caller)throw Error('Observer tried to release caller');
                    proof.handlers.push(fn);
                    if(after)disconnect.call(signal,fn);
                    throw Error('controlled Python-boundary release failure');
                  };
                  state.repair=()=>{if(own)Object.defineProperty(signal,'disconnect',own);else delete signal.disconnect;};
                  state.proof=proof;
                }""",after)
                proof=witness.get_property('proof')
        assert len(deferred)==1
        assert witness.evaluate('state=>state.snapshot().lifecycle.pending_releases')==1
        witness.evaluate('state=>state.repair()')
        deferred[0]();deferred[0]();handle_closed=True
        result=proof.evaluate("""proof=>{
          const absent=proof.handlers.every(fn=>proof.disconnect.call(proof.signal,fn)===false);
          proof.signal.emit();proof.disconnect.call(proof.signal,proof.caller);
          return {pending_before:1,pending_after:absent?0:1,caller_calls:proof.calls,owned_handlers:proof.handlers.length};
        }""")
        assert result==dict(pending_before=1,pending_after=0,caller_calls=1,owned_handlers=1)
        assert not viewer.is_closed() and viewer.evaluate('()=>17')==17
        with pytest.raises(PlaywrightError):witness.evaluate('()=>17')
        from hashlib import sha256
        folder=Path('build/browser-proof');folder.mkdir(parents=True,exist_ok=True)
        identity=sha256(request.node.nodeid.encode()).hexdigest()[:16]
        (folder/f'diagnostic-owner-{identity}.json').write_text(json.dumps(result,allow_nan=False),encoding='utf-8')
    finally:
        if witness is not None and not handle_closed:
            witness.evaluate('state=>state.repair?.()')
        for release in deferred:release()
        if proof is not None:proof.dispose()
    tab(viewer,'Nodes');number(viewer,'Node size',24)
    wait_state(viewer,'node_size',24)


@pytest.mark.parametrize('throttled',[0,1])
@pytest.mark.parametrize('field,label',[('height','Height'),('width','Width')])
@pytest.mark.parametrize('projection',['settings','public'])
@pytest.mark.parametrize('gesture',['keyboard','pointer'])
def test_r164_repeated_size_target_after_projection(viewer,viewer_url,throttled,field,label,projection,gesture,request):
    """R164: a native repeated release changes size once after settings/public projection, without live-drag updates."""
    dimension=diagnostics(viewer)['dimension']
    viewer.goto(viewer_url+f'?dimension={dimension}&throttled={throttled}&size_releases=1');plot(viewer).wait_for();tab(viewer,'General')
    slider=viewer.get_by_label(label,exact=True)
    original=int(float(slider.get_attribute('aria-valuenow')))
    identity=slider.evaluate('e=>e.id')
    def release():
        slider.scroll_into_view_if_needed()
        before=diagnostics(viewer)['publications'];old=plot(viewer).evaluate('(p,key)=>p._fullLayout[key]',field)
        if gesture=='keyboard':
            target=original+1;slider.press('ArrowRight')
        else:
            box=slider.evaluate("e=>{const r=e.closest('.noUi-target').getBoundingClientRect();return {x:r.x,y:r.y,width:r.width,height:r.height}}")
            handle=slider.bounding_box();viewer.mouse.move(handle['x']+handle['width']/2,handle['y']+handle['height']/2);viewer.mouse.down()
            try:
                viewer.mouse.move(box['x']+.6*box['width'],box['y']+box['height']/2,steps=5)
                viewer.wait_for_function('(args)=>Number(args.element.getAttribute("aria-valuenow"))!==args.old',arg=dict(element=slider.element_handle(),old=old))
                target=int(float(slider.get_attribute('aria-valuenow')))
                viewer.wait_for_timeout(200)
                assert plot(viewer).evaluate('(p,key)=>p._fullLayout[key]',field)==old
            finally:viewer.mouse.up()
        wait_plot(viewer,'(p,args)=>p._fullLayout[args.field]===args.value',dict(field=field,value=target))
        wait_state(viewer,'publications',before+1)
        return target
    first=release()
    if projection=='settings':
        viewer.get_by_label('Load settings',exact=True).set_input_files({'name':'size.json','mimeType':'application/json','buffer':json.dumps({'schema_version':1,'gui':{field:original}}).encode()})
    else:viewer.get_by_role('button',name='Project original size',exact=True).click()
    wait_state(viewer,field,original)
    wait_plot(viewer,'(p,args)=>p._fullLayout[args.field]===args.value',dict(field=field,value=original))
    viewer.wait_for_function('(args)=>Number(args.element.getAttribute("aria-valuenow"))===args.value',arg=dict(element=slider.element_handle(),value=original))
    assert release()==first and slider.evaluate('e=>e.id')==identity
    before=diagnostics(viewer)['publications'];tab(viewer,'Nodes');number(viewer,'Node size',24)
    wait_state(viewer,'publications',before+1)
    assert plot(viewer).evaluate('(p,key)=>p._fullLayout[key]',field)==first
    from hashlib import sha256
    folder=Path('build/browser-proof');folder.mkdir(exist_ok=True,parents=True)
    packet=dict(field=field,dimension=dimension,throttled=bool(throttled),projection=projection,gesture=gesture,original=original,target=first,actual=diagnostics(viewer)[field],identity_stable=True)
    (folder/('size-release-'+sha256(request.node.nodeid.encode()).hexdigest()[:16]+'.json')).write_text(json.dumps(packet),encoding='utf-8')


@pytest.mark.parametrize('after',[False,True])
def test_r165_unprintable_failure_preserves_native_cleanup_and_evidence(viewer,request,monkeypatch,after):
    """R165: Python formatting failures preserve the primary, retry handle and actual native caller on both release boundaries."""
    class Unprintable(RuntimeError):
        def __str__(self):raise ValueError('foreign exception text')
    primary=Unprintable('primary');cleanup=Unprintable('cleanup');deferred=[];proof=None;witness=None;original=None
    try:
        with pytest.raises(Unprintable) as caught:
            with _camera_failure_evidence(viewer,request.node.nodeid,defer_release=deferred.append) as witness:
                witness.evaluate("""state=>{
                  const model=Bokeh.documents.flatMap(d=>[...d._all_models.values()]).find(m=>m.properties?.commit&&m.properties?.revision);
                  const signal=model.properties.commit.change,own=Object.getOwnPropertyDescriptor(signal,'disconnect'),disconnect=signal.disconnect;
                  const proof={signal,disconnect,handlers:[],calls:0};proof.caller=()=>proof.calls++;
                  signal.connect(proof.caller);
                  signal.disconnect=function(fn){if(fn!==proof.caller)proof.handlers.push(fn);return disconnect.call(this,fn);};
                  proof.restore=()=>{if(own)Object.defineProperty(signal,'disconnect',own);else delete signal.disconnect;};
                  state.proof=proof;
                }""")
                proof=witness.get_property('proof');original=witness.evaluate
                def fail_release(expression,*args,**kwargs):
                    if 'state.dispose()' in expression:
                        if after:original(expression,*args,**kwargs)
                        raise cleanup
                    return original(expression,*args,**kwargs)
                monkeypatch.setattr(witness,'evaluate',fail_release)
                raise primary
        assert caught.value is primary and len(deferred)==1
        monkeypatch.setattr(witness,'evaluate',original)
        pending=witness.evaluate('state=>state.snapshot().lifecycle.pending_releases')
        assert pending==0 if after else pending>0
        deferred[0]();deferred[0]()
        result=proof.evaluate("""proof=>{
          proof.restore();const absent=proof.handlers.every(fn=>proof.disconnect.call(proof.signal,fn)===false);
          proof.signal.emit();proof.disconnect.call(proof.signal,proof.caller);
          return {owned_absent:absent,caller_calls:proof.calls,owned_handlers:proof.handlers.length};
        }""")
        assert result==dict(owned_absent=True,caller_calls=1,owned_handlers=1)
        from hashlib import sha256
        folder=Path('build/browser-proof');identity=sha256(request.node.nodeid.encode()).hexdigest()[:16]
        packet=json.loads((folder/f'camera-failure-{identity}.json').read_text())
        assert packet['failure']==dict(type='Unprintable',message='Unprintable Unprintable')
        assert 'cleanup: Unprintable Unprintable' in packet['capture_errors']
        assert not packet['frontend']['errors']
        (folder/f'r165-evidence-{identity}.json').write_text(json.dumps(dict(primary_preserved=True,pending_before=pending,after_effect=after,packet=packet,native=result)),encoding='utf-8')
    finally:
        if witness is not None and original is not None:monkeypatch.setattr(witness,'evaluate',original)
        for release in deferred:release()
        if proof is not None:
            proof.evaluate('proof=>{proof.restore();proof.disconnect.call(proof.signal,proof.caller);}')
            proof.dispose()
    tab(viewer,'Nodes');number(viewer,'Node size',24);wait_state(viewer,'node_size',24)


@pytest.mark.parametrize('field,label',[('height','Height'),('width','Width')])
def test_r166_reentrant_size_publication(viewer,viewer_url,field,label,request):
    """R166: reentrant pane commands converge before native same-target and later releases."""
    dimension=diagnostics(viewer)['dimension']
    viewer.goto(viewer_url+f'?r166=1&dimension={dimension}&field={field}');plot(viewer).wait_for();tab(viewer,'General')
    def state():return json.loads(viewer.locator('[data-r166-state]').text_content())
    wait_state(viewer,'ready',True)
    slider=viewer.get_by_label(label,exact=True);original=int(float(slider.get_attribute('aria-valuenow')))
    viewer.get_by_role('button',name='Resize with observer',exact=True).click()
    wait_state(viewer,'parameter',original+2)
    viewer.wait_for_function('(args)=>Number(args.e.getAttribute("aria-valuenow"))===args.value',arg=dict(e=slider.element_handle(),value=original+2))
    wait_plot(viewer,'(p,args)=>p._fullLayout[args.field]===args.value',dict(field=field,value=original+2))
    before=state();native_before=plot(viewer).evaluate('(p,key)=>p._fullLayout[key]',field)
    slider.scroll_into_view_if_needed();box=slider.bounding_box();x=box['x']+box['width']/2;y=box['y']+box['height']/2
    viewer.mouse.move(x,y);viewer.mouse.down()
    try:
        viewer.mouse.move(x+20,y,steps=3);viewer.mouse.move(x,y,steps=3)
    finally:viewer.mouse.up()
    wait_state(viewer,'sequence',1)
    after=state();native_after=plot(viewer).evaluate('(p,key)=>p._fullLayout[key]',field)
    assert before['parameter']==after['parameter']==original+2
    assert after['figure']==original+2 and after['last_size'][0 if field=='height' else 1]==original+2
    tab(viewer,'Nodes');number(viewer,'Node size',24)
    wait_plot(viewer,"p=>Array.from(p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').marker.size).every(v=>v===24)")
    native_after_style=plot(viewer).evaluate('(p,key)=>p._fullLayout[key]',field)
    assert native_before==native_after==native_after_style==original+2
    tab(viewer,'General')
    slider.press('ArrowRight');wait_plot(viewer,'(p,args)=>p._fullLayout[args.field]===args.value',dict(field=field,value=original+3))
    from hashlib import sha256
    folder=Path('build/browser-proof');folder.mkdir(exist_ok=True,parents=True)
    (folder/('r166-'+sha256(request.node.nodeid.encode()).hexdigest()[:16]+'.json')).write_text(json.dumps(dict(dimension=dimension,field=field,before=before,after=after,native_before=native_before,native_after=native_after,native_after_style=native_after_style,recovered=True)))


@pytest.mark.parametrize('fault,stage,after',[(fault,stage,after) for fault,stages in [('acquire',['start','change','end']),('release',['off']),('remove',['change']),('replace',['change'])] for stage in stages for after in (False,True)])
def test_r167_native_bridge_reclaims_failed_provider_handlers(viewer,fault,stage,after,request):
    """R167: repaired actual noUi APIs physically release partial acquisitions and failed disposals, retaining native callers."""
    tab(viewer,'General');slider=viewer.get_by_label('Height',exact=True)
    old=float(slider.get_attribute('aria-valuenow'))
    probe=slider.evaluate_handle("""(element,args)=>{
     const api=element.closest('.noUi-target').noUiSlider,root=element.closest('.noUi-target').parentElement;
     const ns='.alg_graphs_review_'+crypto.randomUUID().replaceAll('-',''),caller='.review_caller_'+crypto.randomUUID().replaceAll('-','');
     const proof={calls:0,caller_calls:0,failed:false,reentered:false},primary=Error('controlled native provider failure');
     const names=new Set(),on=api.on,off=api.off;
     const data={targets:{review_slider:'height'},revision:0,sequence:0,commit:{},disposed:false},state={};
     const widget={model:{id:'review_slider',disabled:false},el:root};
     const owner={el:root,children:()=>[widget]};const view={model:{id:ns.slice('.alg_graphs_'.length)},parent:{parent:owner}};
     api.on('change'+caller,()=>proof.caller_calls++);
     api.on=function(name,fn){
       if(name.includes(ns+'_')){
         names.add(name.slice(name.indexOf('.')));
         const wrapped=(...args)=>{proof.calls++;return fn(...args);};
         const transition=(args.fault==='remove'||args.fault==='replace')&&name.startsWith(args.stage);
         const reenter=()=>{
          proof.reentered=true;
          if(args.fault==='remove')owner.children=()=>[];
          else widget.el=args.replacement.closest('.noUi-target').parentElement;
          state.reconcile();
         };
         if(transition&&!args.after)reenter();
         if(args.fault==='acquire'&&name.startsWith(args.stage)&&!args.after)throw primary;
         const result=on.call(this,name,wrapped);
         if(transition&&args.after)reenter();
         if(args.fault==='acquire'&&name.startsWith(args.stage)&&args.after)throw primary;
         return result;
       }return on.call(this,name,fn);
     };
     try{
      try{new Function('data','state','view',args.script)(data,state,view);}
      catch(error){if(error!==primary)throw error;proof.failed=true;}
      finally{api.on=on;}
     if(args.fault==='release')api.off=function(name){if(name.startsWith(ns+'_')){if(args.after)off.call(this,name);throw primary;}return off.call(this,name);};
     if(!proof.reentered)try{state.dispose();}catch(error){if(error!==primary)throw error;proof.failed=true;}
     finally{api.off=off;}
     if(!proof.reentered)state.dispose();
     }catch(error){
      api.on=on;api.off=off;
      try{state.dispose?.();}finally{for(const name of names)off.call(api,name);off.call(api,caller);}
      throw error;
     }
     proof.data=data;proof.cleanup=()=>{api.on=on;api.off=off;state.dispose();for(const name of names)off.call(api,name);off.call(api,caller);};
     return proof;
    }""",dict(script=(Path(__file__).resolve().parents[2]/'alg_graphs/alg_graphs/slider_commits.js').read_text(encoding='utf-8'),fault=fault,stage=stage,after=after,replacement=viewer.get_by_label('Width',exact=True).element_handle()))
    try:
        slider.press('ArrowRight');wait_plot(viewer,'(p,h)=>p._fullLayout.height===h',old+1)
        packet=probe.evaluate('p=>({failed:p.failed,reentered:p.reentered,owned_calls_after_retry:p.calls,caller_calls:p.caller_calls,sequence:p.data.sequence})')
        assert packet==dict(failed=fault in ('acquire','release'),reentered=fault in ('remove','replace'),owned_calls_after_retry=0,caller_calls=1,sequence=0)
        slider.scroll_into_view_if_needed();box=slider.bounding_box();x=box['x']+box['width']/2;y=box['y']+box['height']/2
        viewer.mouse.move(x,y);viewer.mouse.down()
        try:
            viewer.mouse.move(x+20,y,steps=3);viewer.mouse.move(x,y,steps=3)
        finally:viewer.mouse.up()
        pointer=probe.evaluate('p=>({owned:p.calls,caller:p.caller_calls,sequence:p.data.sequence})')
        assert pointer==dict(owned=0,caller=2,sequence=0)
        packet['pointer']=pointer
        from hashlib import sha256
        folder=Path('build/browser-proof');folder.mkdir(exist_ok=True,parents=True)
        (folder/('r167-'+sha256(request.node.nodeid.encode()).hexdigest()[:16]+'.json')).write_text(json.dumps(dict(fault=fault,stage=stage,after_effect=after,**packet)))
    finally:
        probe.evaluate('p=>p.cleanup()');probe.dispose()


@pytest.mark.parametrize('field,label',[('height','Height'),('width','Width')])
@pytest.mark.parametrize('boundary,gesture',[('object','pointer'),('widget','keyboard')])
def test_r168_cached_old_size_repairs_failed_publication(viewer,viewer_url,field,label,boundary,gesture,request):
    """R168: cached old-target releases repair failed public pane/widget publication and survive later style edits."""
    dimension=diagnostics(viewer)['dimension']
    viewer.goto(viewer_url+f'?r168=1&dimension={dimension}&field={field}&boundary={boundary}')
    plot(viewer).wait_for();tab(viewer,'General');wait_state(viewer,'ready',True)
    slider=viewer.get_by_label(label,exact=True);original=int(float(slider.get_attribute('aria-valuenow')))
    viewer.get_by_role('button',name='Fail one publication',exact=True).click();wait_state(viewer,'failed',True)
    assert diagnostics(viewer)['pending']
    if gesture=='keyboard':slider.press('ArrowLeft')
    else:
        slider.scroll_into_view_if_needed();box=slider.bounding_box();x=box['x']+box['width']/2;y=box['y']+box['height']/2
        viewer.mouse.move(x,y);viewer.mouse.down()
        try:viewer.mouse.move(x+20,y,steps=3);viewer.mouse.move(x,y,steps=3)
        finally:viewer.mouse.up()
    wait_state(viewer,'sequence',1)
    wait_plot(viewer,'(p,args)=>p._fullLayout[args.field]===args.value',dict(field=field,value=original))
    before=diagnostics(viewer)
    assert before['parameter']==before['cache']==before['figure']==before['pane']==original and not before['pending']
    tab(viewer,'Nodes');number(viewer,'Node size',24)
    wait_plot(viewer,"p=>Array.from(p.data.find(t=>t.meta?.alg_graphs?.layer==='nodes').marker.size).every(v=>v===24)")
    tab(viewer,'General');viewer.get_by_role('button',name='Capture size state',exact=True).click();wait_state(viewer,'capture',1)
    after=diagnostics(viewer);native=plot(viewer).evaluate('(p,key)=>p._fullLayout[key]',field)
    assert after['parameter']==after['figure']==after['pane']==after['cache']==native==original
    from hashlib import sha256
    folder=Path('build/browser-proof');folder.mkdir(parents=True,exist_ok=True)
    (folder/('r168-'+sha256(request.node.nodeid.encode()).hexdigest()[:16]+'.json')).write_text(json.dumps(dict(kind='r168',dimension=dimension,field=field,boundary=boundary,gesture=gesture,target=original,before=before,after=after,native=native)),encoding='utf-8')


@pytest.mark.parametrize('stage',['start','change','end'])
@pytest.mark.parametrize('after',[False,True])
def test_r169_layout_reentry_keeps_native_commit_owner(viewer,stage,after,request):
    """R169: real native reentrant layout reuses one owner and retains live release delivery and independent callers."""
    tab(viewer,'General');slider=viewer.get_by_label('Height',exact=True);original=int(float(slider.get_attribute('aria-valuenow')))
    path=Path('alg_graphs/alg_graphs/slider_commits.js')
    probe=slider.evaluate_handle("""(element,args)=>{
     const api=element.closest('.noUi-target').noUiSlider,root=element.closest('.noUi-target').parentElement;
     const id='review_'+crypto.randomUUID().replaceAll('-',''),ns='.alg_graphs_'+id,caller='.review_caller_'+id;
     const names=new Set(),on=api.on,off=api.off,proof={calls:0,caller:0,entered:false,registrations:0,releases:0};
     const data={targets:{slider:'height'},revision:0,sequence:0,commit:{},disposed:false},state={};
     const owner={el:root,children:()=>[{model:{id:'slider',disabled:false},el:root}]};
     const view={model:{id},parent:{parent:owner}},install=new Function('data','state','view',args.script);
     on.call(api,'change'+caller,()=>proof.caller++);
     api.off=function(name){if(name.startsWith(ns+'_'))proof.releases++;return off.call(this,name);};
     api.on=function(name,fn){
      if(!name.includes(ns+'_'))return on.call(this,name,fn);
      names.add(name.slice(name.indexOf('.')));proof.registrations++;const wrapped=(...args)=>{proof.calls++;return fn(...args);};
      if(!proof.entered&&name.startsWith(args.stage+'.')){
       proof.entered=true;if(args.after)on.call(this,name,wrapped);
       install(data,state,view);if(!args.after)on.call(this,name,wrapped);
      }else on.call(this,name,wrapped);
     };
     try{install(data,state,view);}catch(error){api.on=on;api.off=off;for(const name of names)off.call(api,name);off.call(api,caller);throw error;}
     api.on=on;api.off=off;proof.data=data;proof.reconcile=()=>state.reconcile();
     proof.cleanup=()=>{try{state.dispose();}finally{for(const name of names)off.call(api,name);off.call(api,caller);}};
     return proof;
    }""",dict(script=path.read_text(),stage=stage,after=after))
    try:
        slider.press('ArrowRight');wait_plot(viewer,'(p,h)=>p._fullLayout.height===h',original+1)
        first=probe.evaluate('p=>({sequence:p.data.sequence,calls:p.calls,caller:p.caller,registrations:p.registrations,releases:p.releases,entered:p.entered})')
        probe.evaluate('p=>p.reconcile()');slider.press('ArrowRight');wait_plot(viewer,'(p,h)=>p._fullLayout.height===h',original+2)
        second=probe.evaluate('p=>({sequence:p.data.sequence,calls:p.calls,caller:p.caller})')
        assert first['entered'] and first['registrations']==3 and first['releases']==0 and first['caller']==1 and second['caller']==2
        assert first['sequence']==1 and second['sequence']==2 and first['calls']==1 and second['calls']==2
        from hashlib import sha256
        folder=Path('build/browser-proof');folder.mkdir(parents=True,exist_ok=True)
        (folder/('r169-'+sha256(request.node.nodeid.encode()).hexdigest()[:16]+'.json')).write_text(json.dumps(dict(kind='r169',accepted=True,stage=stage,after_effect=after,first=first,second=second)),encoding='utf-8')
    finally:
        probe.evaluate('p=>p.cleanup()');probe.dispose()


@pytest.mark.parametrize('manual_passes',[1,3])
def test_r170_manual_reconcile_releases_actual_pending_frame(viewer,manual_passes,request):
    """R170: scoped native RAF ownership survives explicit reconciliation and closes without late owned work."""
    tab(viewer,'General');slider=viewer.get_by_label('Height',exact=True)
    packet=slider.evaluate("""async(element,args)=>{
      const root=element.closest('.noUi-target').parentElement,id='frame_'+crypto.randomUUID().replaceAll('-','');
      const data={targets:{slider:'height'},revision:0,sequence:0,commit:{},disposed:false},state={};
      const owner={el:root,children:()=>[{model:{id:'slider'},el:root}]},view={model:{id},parent:{parent:owner}};
      const pending=new Set();let late=0,retired=false,cancelled=0,callerFrames=0,callerHandle=null;
      const request=fn=>{let id=requestAnimationFrame(()=>{pending.delete(id);if(retired)late++;fn();});pending.add(id);return id;};
      const cancel=id=>{cancelled++;pending.delete(id);cancelAnimationFrame(id);};
      new Function('data','state','view','requestAnimationFrame','cancelAnimationFrame',args.script)(data,state,view,request,cancel);
      let monitor;const observed=new Promise(resolve=>{monitor=new MutationObserver(resolve);monitor.observe(root,{childList:true});});
      const marker=document.createElement('span');root.appendChild(marker);
      try{
        await observed;monitor.disconnect();const before=pending.size;
        callerHandle=requestAnimationFrame(()=>{callerFrames++;callerHandle=null;});
        const caller_pending_at_cleanup=callerFrames===0;
        for(let n=0;n<args.passes;n++)state.reconcile();retired=true;state.dispose();const after=pending.size;
        await new Promise(resolve=>requestAnimationFrame(resolve));
        return {before,after,cancelled,late,sequence:data.sequence,caller_frames:callerFrames,caller_pending_at_cleanup};
      }finally{if(callerHandle!==null)cancelAnimationFrame(callerHandle);monitor.disconnect();state.dispose();for(const id of pending)cancelAnimationFrame(id);marker.remove();}
    }""",dict(script=Path('alg_graphs/alg_graphs/slider_commits.js').read_text(),passes=manual_passes))
    _assert_preexisting_caller_frame(packet, 'caller_frames')
    assert packet==dict(caller_pending_at_cleanup=True,before=1,after=0,cancelled=1,late=0,sequence=0,caller_frames=1)
    from hashlib import sha256
    folder=Path('build/browser-proof');folder.mkdir(parents=True,exist_ok=True)
    (folder/('r170-'+sha256(request.node.nodeid.encode()).hexdigest()[:16]+'.json')).write_text(json.dumps(dict(kind='r170',accepted=True,manual_passes=manual_passes,**packet)),encoding='utf-8')
    tab(viewer,'Nodes');number(viewer,'Node size',24);wait_state(viewer,'node_size',24)



@pytest.mark.parametrize('mode',['observe','disconnect','combined'])
@pytest.mark.parametrize('after',[False,True])
def test_r171_native_observer_repair_and_independent_removal(viewer,mode,after,request):
    """R171: actual shadow-root observations and native subscriptions recover independently after controlled provider faults."""
    tab(viewer,'General');width=viewer.get_by_label('Width',exact=True)
    original=int(float(width.get_attribute('aria-valuenow')))
    probe=viewer.get_by_label('Height',exact=True).evaluate_handle("""(element,args)=>{
      const root=element.closest('.noUi-target').parentElement,api=args.width.closest('.noUi-target').noUiSlider;
      const id='observer_'+crypto.randomUUID().replaceAll('-',''),prefix='.alg_graphs_'+id+'_',caller='.caller_'+id;
      const host=document.createElement('div');host.style.display='none';const shadow=host.attachShadow({mode:'open'});document.body.appendChild(host);
      const data={targets:{height:'height',extra:'width'},revision:0,sequence:0,commit:{},disposed:false},state={};
      const extra={model:{id:'extra',disabled:false},el:host};let views=[{model:{id:'height',disabled:false},el:root},extra];
      const owner={el:root,children:()=>views},view={model:{id},parent:{parent:owner}};
      const primary=Error('controlled native observer'),release=Error('controlled native API release');
      const on=api.on,off=api.off,names=new Set(),observers=[];
      const proof={caller:0,owned:0,bound:false,failed:false,error_count:0,observe_attempts:0,disconnect_attempts:0};
      let broken=args.mode==='observe';
      const target=()=>{const node=document.createElement('div');node.className='noUi-target';node.noUiSlider=api;shadow.appendChild(node);};
      if(args.mode!=='observe')target();
      on.call(api,'change'+caller,()=>proof.caller++);
      api.on=function(name,fn){
        if(!name.includes(prefix))return on.call(this,name,fn);
        names.add(name.slice(name.indexOf('.')));
        const result=on.call(this,name,(...args)=>{proof.owned++;return fn(...args);});
        if(name.startsWith('end.'))proof.bound=true;
        return result;
      };
      api.off=function(name){
        if(args.mode==='combined'&&broken&&name.startsWith(prefix)){if(args.after)off.call(this,name);throw release;}
        return off.call(this,name);
      };
      class OwnedObserver{
        constructor(fn){this.native=new MutationObserver(fn);this.roots=new Set();observers.push(this);}
        observe(node,options){
          if(node===shadow)proof.observe_attempts++;
          const effect=()=>{this.native.observe(node,options);this.roots.add(node);};
          if(args.mode==='observe'&&broken&&node===shadow){if(args.after)effect();throw primary;}
          effect();
        }
        disconnect(){
          proof.disconnect_attempts++;
          const effect=()=>{this.native.disconnect();this.roots.clear();};
          if(args.mode!=='observe'&&broken){if(args.after)effect();throw primary;}
          effect();
        }
      }
      const expect=action=>{
        try{action();}catch(error){
          const errors=error instanceof AggregateError?error.errors:[error];
          if(!errors.includes(primary)||errors.some(e=>e!==primary&&e!==release))throw error;
          if(args.mode==='combined'&&!errors.includes(release))throw Error('Missing native API failure');
          proof.failed=true;proof.error_count=errors.length;
        }
        if(!proof.failed)throw Error('Expected controlled provider failure');
      };
      const cleanup=()=>{
        broken=false;api.on=on;api.off=off;
        try{state.dispose?.();}finally{for(const observer of observers)observer.native.disconnect();for(const name of names)off.call(api,name);off.call(api,caller);host.remove();}
      };
      try{
        const install=new Function('data','state','view','MutationObserver',args.script);
        if(args.mode==='observe')expect(()=>install(data,state,view,OwnedObserver));
        else{install(data,state,view,OwnedObserver);views=[views[0]];broken=true;expect(()=>state.reconcile());}
        broken=false;
        proof.repair=()=>state.reconcile();proof.close=()=>state.dispose();
        if(args.mode==='observe'){state.reconcile();target();}
        proof.snapshot=()=>({failed:proof.failed,error_count:proof.error_count,caller:proof.caller,owned:proof.owned,sequence:data.sequence,observe_attempts:proof.observe_attempts,disconnect_attempts:proof.disconnect_attempts,complete:state.sliderCommits.complete(),observed_roots:observers.reduce((n,o)=>n+o.roots.size,0)});
        proof.cleanup=cleanup;return proof;
      }catch(error){cleanup();throw error;}
    }""",dict(script=Path('alg_graphs/alg_graphs/slider_commits.js').read_text(),mode=mode,after=after,width=width.element_handle()))
    try:
        if mode=='observe':viewer.wait_for_function('p=>p.bound',arg=probe)
        width.press('ArrowRight');wait_plot(viewer,'(p,w)=>p._fullLayout.width===w',original+1)
        first=probe.evaluate('p=>p.snapshot()')
        assert first['failed'] and first['error_count']==(2 if mode=='combined' else 1) and first['caller']==1
        assert first['sequence']==(1 if mode=='observe' else 0)
        if mode=='observe':
            assert first['observe_attempts']==2 and first['owned']==1
            probe.evaluate('p=>p.close()')
        else:probe.evaluate('p=>p.repair()')
        width.press('ArrowRight');wait_plot(viewer,'(p,w)=>p._fullLayout.width===w',original+2)
        second=probe.evaluate('p=>p.snapshot()')
        assert second['caller']==2 and second['owned']==first['owned'] and second['sequence']==first['sequence']
        probe.evaluate('p=>p.close()');closed=probe.evaluate('p=>p.snapshot()')
        assert closed['complete'] and closed['observed_roots']==0
        from hashlib import sha256
        folder=Path('build/browser-proof');folder.mkdir(parents=True,exist_ok=True)
        (folder/('r171-'+sha256(request.node.nodeid.encode()).hexdigest()[:16]+'.json')).write_text(json.dumps(dict(kind='r171',accepted=True,mode=mode,after_effect=after,first=first,second=second,closed=closed)),encoding='utf-8')
    finally:probe.evaluate('p=>p.cleanup()');probe.dispose()


@pytest.mark.parametrize('action',['reconcile','dispose','notify'])
@pytest.mark.parametrize('after',[False,True])
def test_r172_cancel_reentry_has_one_ticket_owner(viewer,action,after,request):
    """R172: native cancellation reentry releases once per ticket and preserves callers and healthy controls."""
    tab(viewer,'General');slider=viewer.get_by_label('Height',exact=True)
    original=int(float(slider.get_attribute('aria-valuenow')))
    packet=slider.evaluate("""async(element,args)=>{
      const root=element.closest('.noUi-target').parentElement,id='cancel_'+crypto.randomUUID().replaceAll('-','');
      const data={targets:{slider:'height'},revision:0,sequence:0,commit:{},disposed:false},state={};
      const owner={el:root,children:()=>[{model:{id:'slider',disabled:false},el:root}]},view={model:{id},parent:{parent:owner}};
      const pending=new Set();let notify,attempts=0,broken=true,caller=0,callerHandle=null;
      class OwnedObserver {constructor(fn){notify=fn;this.native=new MutationObserver(fn);}observe(...a){this.native.observe(...a);}disconnect(){this.native.disconnect();}}
      const request=fn=>{let id=requestAnimationFrame(()=>{pending.delete(id);fn();});pending.add(id);return id;};
      const cancel=id=>{
        const effect=()=>{pending.delete(id);cancelAnimationFrame(id);};
        if(!broken){effect();return;}
        attempts++;if(args.after)effect();if(attempts>1)throw Error('bounded cancel reentry');
        if(args.action==='notify')notify();else state[args.action]();if(!args.after)effect();
      };
      const install=new Function('data','state','view','MutationObserver','requestAnimationFrame','cancelAnimationFrame',args.script);
      try{
        install(data,state,view,OwnedObserver,request,cancel);notify();let message=null;
        callerHandle=requestAnimationFrame(()=>{caller++;callerHandle=null;});
        const caller_pending_at_cleanup=caller===0;
        try{state.reconcile();}catch(error){message=error.message;}
        const before=pending.size;broken=false;state.dispose();const after=pending.size;
        await new Promise(resolve=>requestAnimationFrame(resolve));
        return {caller_pending_at_cleanup,attempts,message,before,after,caller,sequence:data.sequence,complete:state.sliderCommits.complete()};
      }finally{if(callerHandle!==null)cancelAnimationFrame(callerHandle);broken=false;state.dispose?.();for(const id of pending)cancelAnimationFrame(id);}
    }""",dict(script=Path('alg_graphs/alg_graphs/slider_commits.js').read_text(encoding='utf-8'),after=after,action=action))
    _assert_preexisting_caller_frame(packet, 'caller')
    assert packet==dict(caller_pending_at_cleanup=True,attempts=1,message=None,before=1 if action=='reconcile' else 0,after=0,caller=1,sequence=0,complete=True)
    slider.press('ArrowRight');wait_plot(viewer,'(p,h)=>p._fullLayout.height===h',original+1)
    from hashlib import sha256
    folder=Path('build/browser-proof');folder.mkdir(parents=True,exist_ok=True)
    (folder/('r172-'+sha256(request.node.nodeid.encode()).hexdigest()[:16]+'.json')).write_text(json.dumps(dict(kind="r172",action=action,after_effect=after,**packet)),encoding='utf-8')


@pytest.mark.parametrize('mode',['native-contract','unsupported-wrapper'])
def test_r173_frame_request_contract_and_recovery(viewer,mode,request):
    """R173: supported no-effect failures recover; an unsupported late callback stays inert without physical-completion claims."""
    tab(viewer,'General');slider=viewer.get_by_label('Height',exact=True)
    original=int(float(slider.get_attribute('aria-valuenow')))
    packet=slider.evaluate("""async(element,args)=>{
      const root=element.closest('.noUi-target').parentElement,id='request_'+crypto.randomUUID().replaceAll('-','');
      const data={targets:{slider:'height'},revision:0,sequence:0,commit:{},disposed:false},state={};
      let visits=0,notify,broken=true,delivered=0,caller=0,callerHandle=null;const pending=new Set(),primary=Error('controlled request');
      const owner={el:root,children:()=>{visits++;return [{model:{id:'slider',disabled:false},el:root}];}},view={model:{id},parent:{parent:owner}};
      class OwnedObserver {constructor(fn){notify=fn;this.native=new MutationObserver(fn);}observe(...a){this.native.observe(...a);}disconnect(){this.native.disconnect();}}
      const request=fn=>{
        const effect=()=>{let id=requestAnimationFrame(()=>{pending.delete(id);delivered++;fn();});pending.add(id);return id;};
        if(broken){if(args.mode==='unsupported-wrapper')effect();throw primary;}
        return effect();
      };
      const cancel=id=>{pending.delete(id);cancelAnimationFrame(id);};
      const barrier=()=>new Promise(resolve=>requestAnimationFrame(resolve));
      try{
        new Function('data','state','view','MutationObserver','requestAnimationFrame','cancelAnimationFrame',args.script)(data,state,view,OwnedObserver,request,cancel);
        let reported=false;try{notify();}catch(error){if(error!==primary)throw error;reported=true;}
        const pending_after_failure=pending.size;broken=false;
        if(args.mode==='native-contract'){notify();await barrier();}
        callerHandle=requestAnimationFrame(()=>{caller++;callerHandle=null;});
        const caller_pending_at_cleanup=caller===0;
        state.dispose();const pending_at_close=pending.size,visits_at_close=visits;
        await barrier();
        return {caller_pending_at_cleanup,reported,pending_after_failure,pending_at_close,pending_after_delivery:pending.size,late_work:visits-visits_at_close,delivered,caller,sequence:data.sequence,complete:state.sliderCommits.complete()};
      }finally{if(callerHandle!==null)cancelAnimationFrame(callerHandle);broken=false;state.dispose?.();for(const id of pending)cancelAnimationFrame(id);}
    }""",dict(script=Path('alg_graphs/alg_graphs/slider_commits.js').read_text(encoding='utf-8'),mode=mode))
    _assert_preexisting_caller_frame(packet, 'caller')
    assert packet==dict(caller_pending_at_cleanup=True,reported=True,pending_after_failure=1 if mode=='unsupported-wrapper' else 0,pending_at_close=1 if mode=='unsupported-wrapper' else 0,pending_after_delivery=0,late_work=0,delivered=1,caller=1,sequence=0,complete=True)
    slider.press('ArrowRight');wait_plot(viewer,'(p,h)=>p._fullLayout.height===h',original+1)
    from hashlib import sha256
    folder=Path('build/browser-proof');folder.mkdir(parents=True,exist_ok=True)
    (folder/('r173-'+sha256(request.node.nodeid.encode()).hexdigest()[:16]+'.json')).write_text(json.dumps(dict(kind='r173',mode=mode,**packet)),encoding='utf-8')


@pytest.mark.parametrize('cancel_caller',[False,True])
@pytest.mark.parametrize('mode',['overlapping-tickets','failed-replacement','zero-handle'])
def test_maintenance_frame_ticket_regressions(viewer,mode,cancel_caller,request):
    """Maintenance: distinct native tickets, failed old cancellation and opaque zero handles preserve exact ownership."""
    tab(viewer,'General');slider=viewer.get_by_label('Height',exact=True)
    original=int(float(slider.get_attribute('aria-valuenow')))
    packet=slider.evaluate("""async(element,args)=>{
      const root=element.closest('.noUi-target').parentElement,id='maintenance_'+crypto.randomUUID().replaceAll('-','');
      const data={targets:{slider:'height'},revision:0,sequence:0,commit:{},disposed:false},state={};
      const owner={el:root,children:()=>[{model:{id:'slider',disabled:false},el:root}]},view={model:{id},parent:{parent:owner}};
      const pending=new Map(),counts=new Map(),primary=Error('controlled cancellation after replacement');
      let notify,first,old,broken=true,reported=false,newer_preserved=true,closed=false,late_owned=0,caller_frames=0,callerHandle=null;
      class OwnedObserver {constructor(fn){notify=fn;this.native=new MutationObserver(fn);}observe(...a){this.native.observe(...a);}disconnect(){this.native.disconnect();}}
      const request=fn=>{
        let handle;const native=requestAnimationFrame(()=>{pending.delete(handle);if(closed)late_owned++;fn();});
        handle=args.mode==='zero-handle'?0:native;pending.set(handle,{native,run:fn});return handle;
      };
      const cancel=handle=>{
        if(args.cancelCaller&&callerHandle!==null)cancelAnimationFrame(callerHandle);
        const attempts=(counts.get(handle)??0)+1;counts.set(handle,attempts);if(attempts>1)throw Error('Repeated cancellation of one ticket');
        const entry=pending.get(handle);if(entry){pending.delete(handle);cancelAnimationFrame(entry.native);}
        if(!broken)return;
        if(args.mode==='overlapping-tickets'){
          if(handle===first){old();notify();state.reconcile();state.dispose();}else state.reconcile();
        }else if(args.mode==='failed-replacement'&&handle===first){old();notify();throw primary;}
      };
      try{
        new Function('data','state','view','MutationObserver','requestAnimationFrame','cancelAnimationFrame',args.script)(data,state,view,OwnedObserver,request,cancel);
        notify();[first,{run:old}]=[...pending][0];
        callerHandle=requestAnimationFrame(()=>{caller_frames++;callerHandle=null;});
        const caller_pending_at_cleanup=caller_frames===0;
        try{if(args.mode==='zero-handle')state.dispose();else state.reconcile();}
        catch(error){if(args.mode!=='failed-replacement'||error!==primary)throw error;reported=true;}
        const pending_before_close=pending.size;
        if(args.mode==='failed-replacement'){
          const [fresh]=pending.keys();old();notify();newer_preserved=pending.size===1&&pending.has(fresh);
        }
        broken=false;state.dispose();closed=true;
        await new Promise(resolve=>requestAnimationFrame(resolve));
        return {caller_pending_at_cleanup,reported,pending_before_close,newer_preserved,distinct_tickets:counts.size,max_attempts:Math.max(...counts.values()),zero_handle_cancelled:counts.has(0),owned_pending:pending.size,late_owned,caller_frames,sequence:data.sequence,retired:state.sliderCommits.retired,closing:state.sliderCommits.closing,complete:state.sliderCommits.complete()};
      }finally{if(callerHandle!==null)cancelAnimationFrame(callerHandle);broken=false;state.dispose?.();for(const entry of pending.values())cancelAnimationFrame(entry.native);}
    }""",dict(script=Path('alg_graphs/alg_graphs/slider_commits.js').read_text(encoding='utf-8'),mode=mode,cancelCaller=cancel_caller))
    assert packet['caller_pending_at_cleanup'] is True
    if cancel_caller:
        assert packet['caller_frames'] == 0
        with pytest.raises(AssertionError, match='Pre-existing caller frame did not survive cleanup'):
            _assert_preexisting_caller_frame(packet, 'caller_frames')
    else:
        _assert_preexisting_caller_frame(packet, 'caller_frames')
    assert packet['max_attempts'] == 1
    assert packet['owned_pending']==packet['late_owned']==packet['sequence']==0
    assert packet['retired'] and not packet['closing'] and packet['complete'] and packet['newer_preserved']
    assert packet['reported']==(mode=='failed-replacement')
    assert packet['pending_before_close']==(1 if mode=='failed-replacement' else 0)
    if mode=='overlapping-tickets':assert packet['distinct_tickets']>=2
    elif mode=='failed-replacement':assert packet['distinct_tickets']==2
    else:assert packet['distinct_tickets']==1 and packet['zero_handle_cancelled']
    slider.press('ArrowRight');wait_plot(viewer,'(p,h)=>p._fullLayout.height===h',original+1)
    from hashlib import sha256
    folder=Path('build/browser-proof');folder.mkdir(parents=True,exist_ok=True)
    (folder/(('caller-sensitivity-' if cancel_caller else 'maintenance-')+sha256(request.node.nodeid.encode()).hexdigest()[:16]+'.json')).write_text(json.dumps(dict(kind='caller-sensitivity' if cancel_caller else 'maintenance',mode=mode,detected=cancel_caller,**packet)),encoding='utf-8')


_OBSERVATION_TEST_CLEANUP = r"""({callerHandle,state,observers,hosts,primary,hasPrimary}) => {
  const errors=[];
  const release=fn=>{try{fn();}catch(error){errors.push(error);}};
  if(callerHandle!==null)release(()=>cancelAnimationFrame(callerHandle));
  release(()=>state.dispose?.());
  for(const observer of observers)release(()=>observer.native.disconnect());
  for(const host of hosts)release(()=>host.remove());
  if(hasPrimary)throw primary;
  if(errors.length)throw new AggregateError(errors,'Observation test cleanup failed');
}"""


@pytest.mark.parametrize('after',[False,True])
def test_observation_cleanup_waits_for_outer_provider(viewer,after,request):
    """Timing: inner and outer native observation providers must return before physical disconnection."""
    tab(viewer,'General');slider=viewer.get_by_label('Height',exact=True)
    original=int(float(slider.get_attribute('aria-valuenow')))
    packet=slider.evaluate("""async(element,args)=>{
      const root=element.closest('.noUi-target').parentElement,id='nested_'+crypto.randomUUID().replaceAll('-','');
      const data={targets:{slider:'height'},revision:0,sequence:0,commit:{},disposed:false},state={};
      const hosts=Array.from({length:2},()=>{const host=document.createElement('div');host.style.display='none';host.attachShadow({mode:'open'});document.body.appendChild(host);return host;});
      const first={model:{id:'first'},el:hosts[0]},second={model:{id:'second'},el:hosts[1]},sliderView={model:{id:'slider',disabled:false},el:root};
      let views=[sliderView],entered=false,disconnects=0,max_depth=0,caller_frames=0,callerHandle=null;
      const stack=[],boundaries=[],observers=[],owner={el:root,children:()=>views},view={model:{id},parent:{parent:owner}};
      const boundary=phase=>{
        boundaries.push({phase,depth:stack.length,disconnects});
        if(disconnects!==0)throw Error('Observation disconnected before outer provider returned');
      };
      class OwnedObserver{
        constructor(fn){this.native=new MutationObserver(fn);this.roots=new Set();observers.push(this);}
        observe(node,options){
          const effect=()=>{this.native.observe(node,options);this.roots.add(node);};
          if(node===hosts[0].shadowRoot&&!entered){
            entered=true;stack.push('outer');max_depth=Math.max(max_depth,stack.length);
            try{if(args.after)effect();views=[sliderView,first,second];state.reconcile();boundary('outer-before-return');if(!args.after)effect();}
            finally{stack.pop();}
          }else if(node===hosts[1].shadowRoot){
            stack.push('inner');max_depth=Math.max(max_depth,stack.length);
            try{if(args.after)effect();state.dispose();boundary('inner-close');if(!args.after)effect();}
            finally{stack.pop();}
          }else effect();
        }
        disconnect(){
          if(stack.length)throw Error('Physical disconnect while observation provider is active');
          this.native.disconnect();this.roots.clear();disconnects++;boundaries.push({phase:'disconnect',depth:stack.length,disconnects});
        }
      }
      let primary,hasPrimary=false;
      try{
        new Function('data','state','view','MutationObserver',args.script)(data,state,view,OwnedObserver);
        views=[sliderView,first];callerHandle=requestAnimationFrame(()=>{caller_frames++;callerHandle=null;});
        const caller_pending_at_cleanup=caller_frames===0;
        state.reconcile();await new Promise(resolve=>requestAnimationFrame(resolve));
        return {caller_pending_at_cleanup,caller_frames,entered,max_depth,boundaries,disconnects,observed_roots:observers.reduce((n,o)=>n+o.roots.size,0),sequence:data.sequence,complete:state.sliderCommits.complete()};
      }catch(error){primary=error;hasPrimary=true;throw error;}
      finally{new Function('return ('+args.cleanup+')')()({callerHandle,state,observers,hosts,primary,hasPrimary});}
    }""",dict(script=Path('alg_graphs/alg_graphs/slider_commits.js').read_text(encoding='utf-8'),after=after,cleanup=_OBSERVATION_TEST_CLEANUP))
    _assert_preexisting_caller_frame(packet, 'caller_frames')
    assert packet['entered'] and packet['max_depth']==2
    assert packet['boundaries']==[dict(phase='inner-close',depth=2,disconnects=0),dict(phase='outer-before-return',depth=1,disconnects=0),dict(phase='disconnect',depth=0,disconnects=1)]
    assert packet['disconnects']==1 and packet['observed_roots']==packet['sequence']==0 and packet['complete']
    slider.press('ArrowRight');wait_plot(viewer,'(p,h)=>p._fullLayout.height===h',original+1)
    from hashlib import sha256
    folder=Path('build/browser-proof');folder.mkdir(parents=True,exist_ok=True)
    (folder/('observation-timing-'+sha256(request.node.nodeid.encode()).hexdigest()[:16]+'.json')).write_text(json.dumps(dict(kind='observation-timing',after_effect=after,**packet)),encoding='utf-8')


@pytest.mark.parametrize('shadow',[False,True],ids=['document-css','shadow-css'])
def test_linked_projection_input_waits_for_imported_css(viewer,shadow,monkeypatch):
    """The real linked action must await held document/shadow CSS before its single trusted click and baseline."""
    button=viewer.get_by_role('button',name='Project linked gui',exact=True)
    held=[];released=[]
    def intercept(route):
        held.append(route)
        viewer.evaluate('()=>{window.linkedProjectionRouteReady=true;}')
    viewer.route('http://viewer-styles.test/linked-projection.css',intercept)
    with viewer.expect_request('http://viewer-styles.test/linked-projection.css'):
        button.evaluate("""(element,shadow)=>{
          const link=window.linkedProjectionSheet=document.createElement('link');link.rel='stylesheet';link.href='http://viewer-styles.test/linked-projection.css';
          (shadow?element.getRootNode():document.head).appendChild(link);window.linkedProjectionInputs=[];
          element.addEventListener('click',event=>linkedProjectionInputs.push({trusted:event.isTrusted,loaded:linkedProjectionSheet.sheet!==null}));
        }""",shadow)
    viewer.wait_for_function('()=>window.linkedProjectionRouteReady===true',timeout=5000)
    assert len(held)==1 and viewer.evaluate('()=>linkedProjectionSheet.sheet===null')
    original=viewer.wait_for_function
    def release_before_input(predicate,*args,**kwargs):
        if predicate==_PAGE_STYLES_READY and not released:
            assert viewer.evaluate('()=>linkedProjectionInputs.length')==0
            assert not viewer.evaluate(_PAGE_STYLES_READY)
            held[0].fulfill(content_type='text/css',body='button { min-width: 120px; } body { padding-top: 16px; }')
            released.append(True)
        return original(predicate,*args,**kwargs)
    monkeypatch.setattr(viewer,'wait_for_function',release_before_input)
    _assert_linked_projection(viewer,'gui')
    assert released==[True]
    assert viewer.evaluate('()=>linkedProjectionInputs')==[dict(trusted=True,loaded=True)]


@pytest.mark.parametrize('primary_kind',['none','error','zero'])
def test_nested_observation_fallback_attempts_all_resources(viewer,primary_kind,request):
    """Test-owned disposal/disconnect failures cannot skip later releases or replace the primary error."""
    packet=viewer.evaluate("""async args=>{
      const cleanup=new Function('return ('+args.cleanup+')')();
      const hosts=Array.from({length:2},()=>{const h=document.createElement('div');h.attachShadow({mode:'open'});document.body.appendChild(h);return h;});
      const events=[],native=hosts.map(h=>{const o=new MutationObserver(()=>{});o.observe(h.shadowRoot,{childList:true});return o;});
      let caller=0;const callerHandle=requestAnimationFrame(()=>caller++);
      const hasPrimary=args.primary_kind!=='none',primary=args.primary_kind==='error'?Error('original witness failure'):0,dispose=Error('dispose failed'),disconnect=Error('disconnect failed');
      const observers=native.map((o,i)=>({native:{disconnect(){events.push('disconnect '+i);o.disconnect();if(i===0)throw disconnect;}}}));
      const trackedHosts=hosts.map((h,i)=>({remove(){events.push('remove '+i);h.remove();}}));
      let caught;try{cleanup({callerHandle,state:{dispose(){events.push('dispose');throw dispose;}},observers,hosts:trackedHosts,primary,hasPrimary});}catch(error){caught=error;}
      await new Promise(resolve=>requestAnimationFrame(resolve));
      for(const h of hosts)h.shadowRoot.appendChild(document.createElement('span'));
      const result={kind:'observation-cleanup',primary:hasPrimary,primary_kind:args.primary_kind,original_preserved:hasPrimary?Object.is(caught,primary):true,aggregate:hasPrimary?false:caught instanceof AggregateError,
        failures:hasPrimary?[]:caught.errors.map(e=>e.message),events,caller,remaining_hosts:hosts.filter(h=>h.isConnected).length,
        pending_records:native.reduce((n,o)=>n+o.takeRecords().length,0)};
      for(const o of native)o.disconnect();for(const h of hosts)h.remove();return result;
    }""",dict(cleanup=_OBSERVATION_TEST_CLEANUP,primary_kind=primary_kind))
    primary_failure=primary_kind!='none'
    assert packet['original_preserved'] and packet['aggregate']==(not primary_failure)
    assert packet['failures']==([] if primary_failure else ['dispose failed','disconnect failed'])
    assert packet['events']==['dispose','disconnect 0','disconnect 1','remove 0','remove 1']
    assert packet['caller']==packet['remaining_hosts']==packet['pending_records']==0
    from hashlib import sha256
    folder=Path('build/browser-proof');folder.mkdir(parents=True,exist_ok=True)
    (folder/('observation-cleanup-'+sha256(request.node.nodeid.encode()).hexdigest()[:16]+'.json')).write_text(json.dumps(packet),encoding='utf-8')


def test_bulk_edge_alpha_palette_reselection_preserves_exact_colors_and_camera(viewer):
    """Bulk color conversion retains alpha/quantization through real custom-palette controls."""
    three = diagnostics(viewer)['dimension'] == 3
    if three:
        viewer.get_by_role('button', name='Command camera then reject stale event', exact=True).click()
        wait_plot(viewer, "p => Math.abs(Math.hypot(...Object.values(p._fullLayout.scene._scene.getCamera().eye))-4)<1e-6")
    settings = {'schema_version': 1, 'vis': {
        'edge_color': [0., .5, 1.], 'edge_color_mode': 'numeric',
        'edge_cmap': [[0., 'rgba(0,0,255,0.2)'], [1., 'white']]}}
    tab(viewer, 'General')
    viewer.get_by_label('Load settings', exact=True).set_input_files({
        'name': 'bulk-alpha.json', 'mimeType': 'application/json',
        'buffer': json.dumps(settings).encode()})
    expected = {'rgba(0,0,255,0.2)', 'rgba(127,127,255,0.6)', 'rgb(255,255,255)'}
    wait_plot(viewer, "(p, colors) => colors.every(c=>p.data.some(t=>t.meta?.alg_graphs?.layer==='edges' && t.line?.color?.replaceAll(' ','')===c))", list(expected))
    tab(viewer, 'Edges')
    select = viewer.get_by_label('Edge cmap', exact=True)
    select.select_option(label='hot')
    select.select_option(label='Custom palette')
    wait_plot(viewer, "(p, colors) => colors.every(c=>p.data.some(t=>t.meta?.alg_graphs?.layer==='edges' && t.line?.color?.replaceAll(' ','')===c))", list(expected))
    assert {t['line']['color'].replace(' ', '') for t in layers(viewer, 'edges')} == expected
    if three:
        wait_plot(viewer, "p => Math.abs(Math.hypot(...Object.values(p._fullLayout.scene._scene.getCamera().eye))-4)<1e-6")
