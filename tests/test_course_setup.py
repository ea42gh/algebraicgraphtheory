"""Check the package/viewer integration used by the introductory notebooks."""

import networkx as nx
import numpy as np
import pytest

from alg_graphs import GraphVisualization


def test_labeled_graph_signal_and_viewer_construction():
    graph = nx.path_graph(["sensor-c", "sensor-a", "sensor-b"])
    nodes = list(graph.nodes())
    signal = np.array([1.0, 0.0, -1.0])
    adjacency = nx.to_numpy_array(graph, nodelist=nodes)
    laplacian = np.diag(adjacency.sum(axis=1)) - adjacency
    np.testing.assert_allclose(signal @ laplacian @ signal, 2.0)
    positions = {node: (float(i), 0.0) for i, node in enumerate(nodes)}
    viewer = GraphVisualization(graph, pos=positions, node_color=dict(zip(nodes, signal)))
    assert viewer.node_list == nodes
    assert viewer.graph is graph



def test_compatibility_jobs_have_distinct_pinned_endpoints():
    """CI must exercise both declared minima and current versions with reproducible inputs."""
    from pathlib import Path
    import tomllib
    from packaging.requirements import Requirement
    import yaml
    root = Path(__file__).resolve().parents[1]
    pipeline = yaml.safe_load((root / ".gitlab-ci.yml").read_text(encoding="utf-8"))
    job = pipeline["compatibility"]
    matrix = job["parallel"]["matrix"]
    assert {row["COMPATIBILITY"] for row in matrix} == {"minimum", "current"}
    for row in matrix:
        assert "@sha256:" in row["PYTHON_IMAGE"]
        pins = [Requirement(line) for line in (root / "ci" / f"constraints-{row['COMPATIBILITY']}.txt")
                .read_text(encoding="utf-8").splitlines() if line and not line.startswith("#")]
        assert all(len(pin.specifier) == 1 and next(iter(pin.specifier)).operator == "==" for pin in pins)
        pin_map = {pin.name.lower(): next(iter(pin.specifier)).version for pin in pins}
        project = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))["project"]
        for dependency in project["dependencies"]:
            requirement = Requirement(dependency)
            assert pin_map[requirement.name.lower()] in requirement.specifier
        if row["COMPATIBILITY"] == "minimum":
            assert pin_map["panel"] == "1.11.0" and pin_map["param"] == "2.1.0"
            assert pin_map["plotly"] == "5.24.0"
            from packaging.specifiers import SpecifierSet
            supported = SpecifierSet(project["requires-python"])
            assert "3.11.18" not in supported and "3.12.0" in supported
            assert row["PYTHON_IMAGE"].startswith("python:3.12.")
            assert pin_map["bokeh"] == "3.10.2"
            requirement = next(Requirement(item) for item in project["dependencies"] if Requirement(item).name == "bokeh")
            assert "3.10.0" not in requirement.specifier and "3.10.2" in requirement.specifier
    assert job.get("allow_failure", False) is False
    assert any("pip install --no-build-isolation" in command for command in job["script"])
    assert any("build --no-isolation" in command for command in job["script"])
    assert job["artifacts"]["when"] == "always"
    assert any("check_package.py" in command for command in job["script"])
    assert any("check_notebooks.py --execute" in command for command in job["script"])


def test_package_smoke_rejects_an_unexpected_import_origin(tmp_path):
    """The smoke check must fail if a checkout shadows the intended installed package."""
    import runpy
    import pytest
    from pathlib import Path
    script = Path(__file__).resolve().parents[1] / "scripts" / "smoke_viewer.py"
    smoke = runpy.run_path(str(script))["smoke"]
    with pytest.raises(RuntimeError, match="import origin"):
        smoke(tmp_path)


def test_installed_package_smoke_covers_both_dimensions_and_shipped_javascript():
    """The same smoke contract runs against editable imports and a clean wheel installation."""
    import runpy
    from pathlib import Path
    import alg_graphs
    script = Path(__file__).resolve().parents[1] / "scripts" / "smoke_viewer.py"
    result = runpy.run_path(str(script))["smoke"](Path(alg_graphs.__file__).resolve().parent)
    assert result["dimensions"] == [2, 3]
    assert set(result["javascript"]) == {"camera_pane.js", "benchmark_browser.js", "accessibility.js", "tab_headers.js", "viewport.js"}
    assert result["gui_publications"] == [1, 1]



def test_browser_ci_requires_real_interactions_and_preserves_failure_artifacts():
    """Browser checks are explicit required jobs with pinned tooling and debug evidence."""
    from pathlib import Path
    import tomllib
    import yaml
    root = Path(__file__).resolve().parents[1]
    pipeline = yaml.safe_load((root / ".gitlab-ci.yml").read_text(encoding="utf-8"))
    job = pipeline["browser-interactions"]
    compatibility = pipeline["compatibility"]["parallel"]["matrix"]
    matrix = job["parallel"]["matrix"]
    assert [{k: row[k] for k in ("COMPATIBILITY", "PYTHON_IMAGE")} for row in matrix] == compatibility
    assert all(row["BROWSER"] == ["chromium", "webkit"] for row in matrix)
    assert not job.get("allow_failure", False)
    script = "\n".join(job["script"])
    assert "--ui" in script and '--browser "$BROWSER"' in script
    assert "--tracing retain-on-failure" in script and "--screenshot only-on-failure" in script
    assert "playwright install --with-deps chromium" in script
    assert "playwright install --with-deps webkit" in script
    assert job["artifacts"]["when"] == "always"
    browser = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))["project"]["optional-dependencies"]["browser"]
    assert all("==" in dependency for dependency in browser)
    assert "viewport.test.cjs" in "\n".join(pipeline["camera-javascript"]["script"])
    assert "accessibility.test.cjs" in "\n".join(pipeline["camera-javascript"]["script"])



def test_public_exports_include_both_viewers_once_and_resolve_without_dynamic_lookup():
    """The documented package entry points must work for explicit and wildcard imports."""
    import alg_graphs
    namespace = {}
    exec("from alg_graphs import *", namespace)
    assert len(alg_graphs.__all__) == len(set(alg_graphs.__all__))
    assert namespace["GraphVisualization"] is alg_graphs.GraphVisualization
    assert namespace["GraphVisualizationGUI"] is alg_graphs.GraphVisualizationGUI
    assert all(namespace[name] is getattr(alg_graphs, name) for name in alg_graphs.__all__)



def test_public_viewer_methods_and_properties_have_release_api_inventory():
    """New public viewer entry points must not silently escape the release/migration matrix."""
    import ast
    import inspect
    from pathlib import Path
    from alg_graphs import GraphVisualization, GraphVisualizationGUI
    text = (Path(__file__).resolve().parents[1] / 'docs/viewer-api.md').read_text(encoding='utf-8')
    for cls in [GraphVisualization, GraphVisualizationGUI]:
        definition = ast.parse(inspect.getsource(cls)).body[0]
        for item in definition.body:
            if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)) and not item.name.startswith('_'):
                assert f'{cls.__name__}.{item.name}' in text


def test_github_mirror_ci_retains_gitlab_gates_and_pinned_environments():
    """The mirror must run all canonical jobs without dropping validation or failure evidence."""
    import re
    from pathlib import Path
    import yaml
    root = Path(__file__).resolve().parents[1]
    canonical = yaml.safe_load((root / ".gitlab-ci.yml").read_text(encoding="utf-8"))
    mirror = yaml.safe_load((root / ".github/workflows/viewer-ci.yml").read_text(encoding="utf-8"))
    assert set(mirror["on"]) == {"push", "pull_request", "workflow_dispatch"}
    assert mirror["permissions"] == {"contents": "read"}
    assert set(mirror["jobs"]) == {"compatibility", "browser-interactions", "camera-javascript", "browser-coverage"}
    expected_browser = [
        {"COMPATIBILITY": row["COMPATIBILITY"], "PYTHON_IMAGE": row["PYTHON_IMAGE"], "BROWSER": engine, "BROWSER_SHARD": shard}
        for row in canonical["browser-interactions"]["parallel"]["matrix"] for engine in row["BROWSER"] for shard in row["BROWSER_SHARD"]
    ]
    assert mirror["jobs"]["compatibility"]["strategy"]["matrix"]["include"] == canonical["compatibility"]["parallel"]["matrix"]
    assert mirror["jobs"]["browser-interactions"]["strategy"]["matrix"]["include"] == expected_browser
    for name, job in mirror["jobs"].items():
        assert not job.get("continue-on-error", False)
        if "strategy" in job:
            assert job["strategy"]["fail-fast"] is False
        scripts = "\n".join(step.get("run", "") for step in job["steps"])
        for command in canonical[name]["script"]:
            if command.startswith("apt-get "):
                continue
            assert command.replace("$CI_COMMIT_SHA", "$GITHUB_SHA") in scripts, (name, command)
        actions = [step for step in job["steps"] if "uses" in step]
        assert all(re.fullmatch(r"actions/[a-z-]+@[0-9a-f]{40}", step["uses"]) for step in actions)
        checkout = next(step for step in actions if step["uses"].startswith("actions/checkout@"))
        assert checkout["with"]["persist-credentials"] is False
        if "artifacts" in canonical[name]:
            upload = next(step for step in actions if step["uses"].startswith("actions/upload-artifact@"))
            assert upload["if"] == "always()"
            assert 1 <= upload["with"]["retention-days"] <= 7
            assert all(path in upload["with"]["path"].splitlines() for path in canonical[name]["artifacts"]["paths"])


def test_notebook_kernel_can_render_matplotlib_under_its_ipython_version(tmp_path):
    """Minimum Matplotlib must create and draw a figure inside the real notebook kernel."""
    import json
    import os
    import sys
    from pathlib import Path
    import nbformat
    from nbclient import NotebookClient
    notebook = nbformat.v4.new_notebook(cells=[nbformat.v4.new_code_cell(
        "import io, json, sys\n"
        "import matplotlib\n"
        "matplotlib.use('Agg')\n"
        "import matplotlib.pyplot as plt\n"
        "figure, axes = plt.subplots()\n"
        "axes.plot([0, 1], [1, 0])\n"
        "figure.canvas.draw()\n"
        "image = io.BytesIO()\n"
        "figure.savefig(image, format='png')\n"
        "assert image.getvalue().startswith(b'\\x89PNG\\r\\n\\x1a\\n')\n"
        "plt.close(figure)\n"
        "print(json.dumps({'python': sys.executable, 'png_bytes': len(image.getvalue())}))\n"
    )])
    environment = os.environ.copy()
    for variable, directory in [("IPYTHONDIR", "ipython"), ("MPLCONFIGDIR", "matplotlib"),
                                ("JUPYTER_RUNTIME_DIR", "jupyter-runtime")]:
        location = tmp_path / directory
        location.mkdir()
        environment[variable] = str(location)
    result = NotebookClient(notebook, timeout=60, kernel_name="python3",
                            resources={"metadata": {"path": str(tmp_path)}}).execute(env=environment)
    output = next(item["text"] for item in result.cells[0].outputs if item["output_type"] == "stream")
    record = json.loads(output)
    assert Path(record["python"]).resolve() == Path(sys.executable).resolve()
    assert record["png_bytes"] > 0



@pytest.mark.parametrize('entrypoint',['AGENTS.md','README.md'])
def test_r140_contributor_entrypoints_resolve_one_current_status(entrypoint):
    """Contributors must reach the same current plan/results/review through live local links, independent of historical counts."""
    import re
    from pathlib import Path
    root=Path(__file__).resolve().parents[1]
    def links(path):
        return [(label.casefold(), target) for label,target in re.findall(r'\[([^\]]+)\]\(([^)]+)\)',path.read_text(encoding='utf-8'))]
    targets=[target for label,target in links(root/entrypoint) if label=='current viewer status']
    assert targets==['docs/viewer-status.md']
    status=(root/targets[0]).resolve()
    status.relative_to(root)
    assert status.is_file()
    inventory=links(status)
    for role in ['implementation plan','validation results','independent review','dependency compatibility','historical handoffs']:
        destinations=[target for label,target in inventory if label==role]
        assert len(destinations)==1,(entrypoint,role)
        destination=(status.parent/destinations[0]).resolve()
        destination.relative_to(root)
        assert destination.is_file(),(entrypoint,role,destination)


@pytest.fixture
def focus_ledger():
    return dict(requested_tab='General',header_id='gv-tab-1',panel_id='gv-panel-1',
                minimum_width=2,control_count=2,reached=[0,1],
                observations=[dict(index=i,element_id=f'field-{i}',outline_style='solid',outline_width=3,rendered=True) for i in range(2)])


@pytest.fixture
def inspect_focus_ledger(tmp_path):
    import json
    from pathlib import Path
    book=json.loads((Path(__file__).resolve().parents[1]/'notebooks/viewer_r141_r142_remediation.ipynb').read_text(encoding='utf-8'))
    source=''.join(next(cell for cell in book['cells'] if cell['id']=='focus-outline-native-ledgers')['source'])
    assert source.count('focus_ledger_paths = []')==1
    def inspect(ledger):
        path=tmp_path/'focus.json'
        path.write_text(json.dumps(ledger).replace('Infinity','1e309'),encoding='utf-8')
        code=source.replace('focus_ledger_paths = []','focus_ledger_paths = '+repr([str(path)]))
        exec(compile(code,'focus-outline-native-ledgers','exec'),{})
    return inspect


@pytest.mark.parametrize('history',['native-shape','minimum-boundary','repeated-focus','anonymous-field'])
def test_r147_notebook_inspects_valid_focus_ledgers(inspect_focus_ledger,focus_ledger,history):
    """The exact notebook cell accepts native-shaped, 2px, repeated and nullable-ID histories without browser packages."""
    if history=='minimum-boundary':focus_ledger['observations'][0]['outline_width']=2
    elif history=='repeated-focus':focus_ledger['observations'].append(focus_ledger['observations'][0].copy())
    elif history=='anonymous-field':focus_ledger['observations'][0]['element_id']=None
    inspect_focus_ledger(focus_ledger)


@pytest.mark.parametrize('path,value',[
    *[pytest.param(('observations',0,'outline_width'),value,id='width-'+name) for name,value in
      [('zero',0),('thin',1.999),('negative',-1),('infinite',float('inf')),('negative-infinite',-float('inf')),
       ('nan',float('nan')),('string','3'),('boolean',True),('null',None),('array',[]),('object',{}),('overflow-integer',10**400)]],
    pytest.param(('requested_tab',),'',id='empty-tab'),
    pytest.param(('header_id',),' ',id='blank-header'),
    pytest.param(('panel_id',),None,id='null-panel'),
    pytest.param(('panel_id',),'gv-tab-1',id='identical-header-panel'),
    pytest.param(('minimum_width',),1,id='wrong-minimum'),
    pytest.param(('minimum_width',),'2',id='string-minimum'),
    pytest.param(('control_count',),True,id='boolean-count'),
    pytest.param(('control_count',),0,id='empty-count'),
    pytest.param(('control_count',),2.0,id='float-count'),
    pytest.param(('reached',),[0],id='missing-reached'),
    pytest.param(('reached',),[1,0],id='unordered-reached'),
    pytest.param(('reached',),[False,True],id='boolean-reached'),
    pytest.param(('observations',),[],id='empty-observations'),
    pytest.param(('observations',),{},id='object-observations'),
    pytest.param(('observations',0),None,id='null-observation'),
    pytest.param(('observations',0,'rendered'),False,id='unrendered'),
    pytest.param(('observations',0,'rendered'),'true',id='string-rendered'),
    pytest.param(('observations',0,'rendered'),1,id='numeric-rendered'),
    pytest.param(('observations',0,'outline_style'),'none',id='none-style'),
    pytest.param(('observations',0,'outline_style'),'hidden',id='hidden-style'),
    pytest.param(('observations',0,'outline_style'),'',id='empty-style'),
    pytest.param(('observations',0,'outline_style'),None,id='null-style'),
    pytest.param(('observations',0,'index'),False,id='boolean-index'),
    pytest.param(('observations',0,'index'),-1,id='negative-index'),
    pytest.param(('observations',0,'index'),2,id='out-of-range-index'),
    pytest.param(('observations',0,'index'),0.0,id='float-index'),
    pytest.param(('observations',0,'element_id'),12,id='numeric-element-id'),
])
def test_r147_notebook_rejects_malformed_focus_ledger_fields(inspect_focus_ledger,focus_ledger,path,value):
    """R147: malformed schema, coverage and non-finite numeric evidence must be rejected by the committed cell itself."""
    target=focus_ledger
    for part in path[:-1]:target=target[part]
    target[path[-1]]=value
    with pytest.raises(AssertionError):
        inspect_focus_ledger(focus_ledger)


@pytest.mark.parametrize('field',['requested_tab','header_id','panel_id','minimum_width','control_count','reached','observations'])
def test_r147_notebook_rejects_missing_focus_ledger_fields(inspect_focus_ledger,focus_ledger,field):
    """Every completed-ledger field is required; filenames and truthy data cannot establish completeness."""
    del focus_ledger[field]
    with pytest.raises(AssertionError):
        inspect_focus_ledger(focus_ledger)


@pytest.mark.parametrize('field',['index','element_id','outline_style','outline_width','rendered'])
def test_r147_notebook_rejects_missing_focus_observation_fields(inspect_focus_ledger,focus_ledger,field):
    """A per-field observation must retain its nullable identity, actual style, numeric width and rendered flag."""
    del focus_ledger['observations'][0][field]
    with pytest.raises(AssertionError):
        inspect_focus_ledger(focus_ledger)


@pytest.mark.parametrize('ledger',[None,[],True,2,'incomplete'])
def test_r147_notebook_rejects_non_object_focus_ledgers(inspect_focus_ledger,ledger):
    """The optional JSON input must be an object before individual fields are inspected."""
    with pytest.raises(AssertionError):
        inspect_focus_ledger(ledger)



def test_r148_shared_status_delegates_source_qualification_to_results():
    """The durable contributor entry point must not promote pending source results into unconditional hosted completion."""
    import re
    from pathlib import Path
    text=(Path(__file__).resolve().parents[1]/'docs/viewer-status.md').read_text(encoding='utf-8')
    summary=' '.join(text.split()).casefold()
    assert 'completed full hosted qualification' not in summary
    assert 'predecessor' in summary and re.search(r'\b(?:pending|in-progress)\b',summary)
    assert re.search(r'\b(?:exact|final)[ -]source\b',summary)



def test_current_snapshot_covers_r151_qualified_dependency_families():
    """R151: the refreshed current lane must retain the qualified stable Panel/Param/Plotly families while the minimum stays independent."""
    from pathlib import Path
    from packaging.requirements import Requirement
    from packaging.version import Version
    source=Path(__file__).resolve().parents[1]/'ci/constraints-current.txt'
    pins={requirement.name.lower():Version(next(iter(requirement.specifier)).version)
          for line in source.read_text(encoding='utf-8').splitlines() if line and not line.startswith('#')
          for requirement in [Requirement(line)]}
    for name,floor in [('panel','1.12.0'),('param','2.6.0'),('plotly','7.3.0'),('bokeh','3.10.2')]:
        assert pins[name]>=Version(floor) and not pins[name].is_prerelease,(name,pins[name])



def test_browser_ci_shards_preserve_timeouts_and_require_complete_source_coverage():
    """R151: all engine/stack/shard jobs and an independent coverage gate are required without extending the 60-minute budget."""
    from pathlib import Path
    import yaml
    root=Path(__file__).resolve().parents[1]
    canonical=yaml.safe_load((root/'.gitlab-ci.yml').read_text(encoding='utf-8'))
    mirror=yaml.safe_load((root/'.github/workflows/viewer-ci.yml').read_text(encoding='utf-8'))
    rows=canonical['browser-interactions']['parallel']['matrix']
    assert all(row['BROWSER_SHARD']==['0','1'] for row in rows)
    browser=mirror['jobs']['browser-interactions']
    assert len(browser['strategy']['matrix']['include'])==8 and browser['timeout-minutes']==60
    scripts='\n'.join(canonical['browser-interactions']['script'])
    assert '--browser-shard "$BROWSER_SHARD/2"' in scripts and ' -k ' not in scripts and '--collect-only' not in scripts
    assert 'build/browser-coverage/' in canonical['browser-interactions']['artifacts']['paths']
    gate=mirror['jobs']['browser-coverage']
    assert gate['needs']==['browser-interactions'] and not gate.get('continue-on-error',False)
    assert canonical['browser-coverage']['needs']==['browser-interactions']
    assert gate['container']['image']==canonical['browser-coverage']['image']
    assert any('check_browser_shards.py' in step.get('run','') for step in gate['steps'])


@pytest.fixture
def diagnostic_count_reader():
    """Use the committed notebook's actual error-count consumer, without executing its viewer cells."""
    import ast,json
    from pathlib import Path
    book=json.loads((Path(__file__).resolve().parents[1]/'notebooks/viewer_r156_r159_remediation.ipynb').read_text(encoding='utf-8'))
    cell=next(c for c in book['cells'] if c['id']=='r158-count-reader')
    source=cell['source'];tree=ast.parse(''.join(source) if isinstance(source,list) else source)
    selected=[n for n in tree.body if isinstance(n,ast.FunctionDef)]
    namespace={};exec(compile(ast.Module(body=selected,type_ignores=[]),'count-reader.py','exec'),namespace)
    return namespace['inspect_diagnostic_counts']


@pytest.mark.parametrize('retained,dropped', [(0,0),(1,0),(128,0),(128,72)])
def test_r158_notebook_retains_diagnostic_failure_visibility(diagnostic_count_reader,retained,dropped):
    """Bounded retained messages plus dropped count preserve the complete observation-error total."""
    packet=dict(events=[],dropped=0,errors=['failure']*retained,dropped_errors=dropped)
    counts=diagnostic_count_reader(packet)
    assert counts==dict(retained_errors=retained,dropped_errors=dropped,
                        total_observation_errors=retained+dropped,has_observation_errors=bool(retained+dropped))


@pytest.mark.parametrize('changes', [dict(dropped_errors=True),dict(dropped_errors=-1),dict(dropped_errors=1.2),
    dict(dropped_errors=float('nan')),dict(errors=['failure']*129),dict(dropped_errors=1),dict(errors='failure'),
    dict(errors=[None]),dict(events=[{}]*129),dict(dropped=True),dict(dropped=1)])
def test_r158_notebook_rejects_malformed_or_unbounded_counts(diagnostic_count_reader,changes):
    """Booleans, nonfinite/count-type errors and inconsistent/overflow histories cannot certify a diagnostic packet."""
    packet=dict(events=[],dropped=0,errors=[],dropped_errors=0);packet.update(changes)
    with pytest.raises(AssertionError):diagnostic_count_reader(packet)
