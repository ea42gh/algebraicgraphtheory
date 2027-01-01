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
    assert set(mirror["jobs"]) == {"changes", "documentation", "viewer-ci", "compatibility", "browser-interactions", "camera-javascript", "browser-coverage"}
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
        for command in canonical.get(name, {}).get("script", []):
            if command.startswith("apt-get "):
                continue
            assert command.replace("$CI_COMMIT_SHA", "$GITHUB_SHA") in scripts, (name, command)
        actions = [step for step in job["steps"] if "uses" in step]
        assert all(re.fullmatch(r"actions/[a-z-]+@[0-9a-f]{40}", step["uses"]) for step in actions)
        checkout = next(step for step in actions if step["uses"].startswith("actions/checkout@"))
        assert checkout["with"]["persist-credentials"] is False
        if "artifacts" in canonical.get(name, {}):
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
    record = notebook_stdout_record(result.cells[0].outputs)
    assert Path(record["python"]).resolve() == Path(sys.executable).resolve()
    assert record["png_bytes"] > 0



def _assert_current_status_inventory(root,entrypoint):
    """Contributors must reach the same current plan/results/review through live local links, independent of historical counts."""
    import re
    from pathlib import Path
    root=Path(root).resolve()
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


@pytest.mark.parametrize('entrypoint',['AGENTS.md','README.md'])
def test_r140_contributor_entrypoints_resolve_one_current_status(entrypoint):
    """The real contributor tree must satisfy the same explicit-root contract as disposable routing histories."""
    from pathlib import Path
    _assert_current_status_inventory(Path(__file__).resolve().parents[1],entrypoint)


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
    assert gate['needs']==['changes','browser-interactions'] and not gate.get('continue-on-error',False)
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



@pytest.fixture
def documentation_ci():
    """Use the real standard-library classifier without optional application imports."""
    import runpy
    from pathlib import Path
    return runpy.run_path(str(Path(__file__).resolve().parents[1]/'scripts/check_ci_changes.py'))


@pytest.fixture
def documentation_git(tmp_path):
    """Keep history and identity inside a disposable Git repository."""
    import subprocess
    repo=tmp_path/'repo';repo.mkdir()
    def git(*args):
        return subprocess.check_output(['git',*args],cwd=repo).decode('utf-8').strip()
    git('init','--object-format=sha1');git('config','user.name','CI test');git('config','user.email','ci-test@example.invalid');git('config','core.autocrlf','false')
    def write(path,text='Report.\n'):
        target=repo/path;target.parent.mkdir(parents=True,exist_ok=True);target.write_text(text,encoding='utf-8')
    def commit(message='test'):
        git('add','--all');git('commit','-m',message);return git('rev-parse','HEAD')
    write('docs/report.md');write('README.md');base=commit('baseline')
    return repo,git,write,commit,base


def documentation_push(ci,history,before=None):
    repo,git,_,_,base=history;head=git('rev-parse','HEAD')
    return ci['classify'](repo,'push',{'before':before or base,'after':head},head)


@pytest.mark.parametrize('path',['docs/report.md','docs/new report.md','docs/nested/report.md'])
def test_documentation_ci_accepts_only_regular_report_changes(documentation_ci,documentation_git,path):
    """Added or modified report Markdown takes the light path with a complete scope."""
    repo,git,write,commit,base=documentation_git;write(path,'Updated.\n');commit()
    report=documentation_push(documentation_ci,documentation_git)
    assert report['mode']=='docs' and report['files']==report['docs']==[path]
    assert documentation_ci['check_documentation'](repo,report)['errors']==[]


@pytest.mark.parametrize('path',['README.md','CONTRIBUTING.md','AGENTS.md','pyproject.toml','ci/constraints-current.txt',
 '.github/workflows/viewer-ci.yml','.gitlab-ci.yml','scripts/check_ci_changes.py','tests/test_course_setup.py',
 'alg_graphs/alg_graphs/graph.py','notebooks/lesson.ipynb','docs/script.py','docs/upper.MD','docs/.hidden.md'])
def test_documentation_ci_retains_full_checks_for_other_inputs(documentation_ci,documentation_git,path):
    """Code, notebooks, configuration and unknown files cannot suppress the full matrix."""
    _,_,write,commit,_=documentation_git;write(path,'Modified.\n');commit()
    assert documentation_push(documentation_ci,documentation_git)['mode']=='full'


def test_documentation_ci_push_uses_every_commit_in_range(documentation_ci,documentation_git):
    """An earlier code commit cannot disappear behind a final report-only commit."""
    _,_,write,commit,_=documentation_git;write('module.py');commit();write('docs/report.md','Later.\n');commit()
    report=documentation_push(documentation_ci,documentation_git)
    assert report['mode']=='full' and report['files']==['docs/report.md','module.py']


def test_documentation_ci_pr_uses_merge_base_not_updated_base_tip(documentation_ci,documentation_git):
    """Unrelated base-branch code changes do not become PR report changes, while PR code is still full."""
    repo,git,write,commit,base=documentation_git
    git('checkout','-b','base');write('unrelated.py');tip=commit()
    git('checkout','-b','reports',base);write('docs/report.md','PR.\n');head=commit()
    event={'pull_request':{'base':{'sha':tip},'head':{'sha':head}}}
    report=documentation_ci['classify'](repo,'pull_request',event,head)
    assert report['mode']=='docs' and report['base']==base and report['files']==['docs/report.md']
    write('module.py');head=commit();event['pull_request']['head']['sha']=head
    assert documentation_ci['classify'](repo,'pull_request',event,head)['mode']=='full'


@pytest.mark.parametrize('event',['workflow_dispatch','unknown','missing','initial','unavailable','mismatched','empty'])
def test_documentation_ci_ambiguous_ranges_keep_full_checks(documentation_ci,documentation_git,event):
    """Manual, invalid and unavailable comparisons fail closed to the full path."""
    repo,git,write,commit,base=documentation_git;write('docs/report.md','Later.\n');head=commit()
    payload={'before':base,'after':head};name='push';source=head
    if event=='workflow_dispatch':name=event
    elif event=='unknown':name='schedule'
    elif event=='missing':payload={}
    elif event=='initial':payload['before']='0'*40
    elif event=='unavailable':payload['before']='f'*40
    elif event=='mismatched':source=base
    elif event=='empty':payload['before']=head
    assert documentation_ci['classify'](repo,name,payload,source)['mode']=='full'


@pytest.mark.parametrize('change',['delete','rename','executable','symlink','binary','non-utf8'])
def test_documentation_ci_type_and_nontext_changes_keep_full_checks(documentation_ci,documentation_git,change):
    """Report-looking names cannot disguise removals, executable/type changes or binary data."""
    repo,git,write,commit,base=documentation_git;path=repo/'docs/report.md'
    if change=='delete':path.unlink();head=commit()
    elif change=='rename':git('mv','docs/report.md','docs/moved.md');head=commit()
    elif change in ('executable','symlink'):
        if change=='executable':git('update-index','--chmod=+x','docs/report.md')
        else:
            blob=git('hash-object','-w','README.md');git('update-index','--cacheinfo','120000,'+blob+',docs/report.md')
        git('commit','-m',change);head=git('rev-parse','HEAD')
    else:
        path.write_bytes(b'bad\0text' if change=='binary' else b'\xff');head=commit()
    assert documentation_ci['classify'](repo,'push',{'before':base,'after':head},head)['mode']=='full'


@pytest.mark.parametrize('path',['/docs/a.md','docs/../a.md','docs/./a.md','docs/a\\b.md','docs/new\nline.md','docs/tab\tname.md'])
def test_documentation_ci_rejects_noncanonical_paths(documentation_ci,path):
    """Unsafe or ambiguous filename representations never enter the report whitelist."""
    assert not documentation_ci['report_path'](path)


@pytest.mark.parametrize('content,expected',[
 ('[existing](../README.md)\n',None),
 ('[existing](<../README.md>)\n',None),
 ('[remote](https://example.invalid/path)\n[heading](#local)\n',None),
 ('Heading\n=======\n',None),
 ('```python\n[example](missing.md)\n```\n',None),
 ('[bad](missing.md)\n','missing or outside-repository'),
 ('[ref]: missing.md\n','missing or outside-repository'),
 ('<<<<<<< branch\n','conflict'),
 ('Space. \n','trailing whitespace'),
 ('No newline','terminal newline'),
 ('NUL\0byte\n','NUL'),
])
def test_documentation_ci_checks_changed_markdown(documentation_ci,documentation_git,content,expected):
    """Light validation checks common local links and formatting without fetching remote resources."""
    repo,git,write,commit,_=documentation_git;write('docs/report.md',content);commit()
    report=documentation_push(documentation_ci,documentation_git)
    result=documentation_ci['check_documentation'](repo,report)
    if expected:assert any(expected in e for e in result['errors'])
    else:assert result['errors']==[]


@pytest.mark.parametrize('bad',['source','mode','scope','empty'])
def test_documentation_ci_rejects_stale_or_incomplete_reports(documentation_ci,documentation_git,bad):
    """A report artifact cannot authorize another head or omit a changed path."""
    repo,_,write,commit,_=documentation_git;write('docs/report.md','Changed.\n');commit()
    report=documentation_push(documentation_ci,documentation_git)
    if bad=='source':report['source']='0'*40
    elif bad=='mode':report['mode']='unknown'
    elif bad=='scope':report['docs']=['docs/other.md']
    else:report['docs']=report['files']=[]
    with pytest.raises(ValueError):documentation_ci['check_documentation'](repo,report)


@pytest.mark.parametrize('full',['true','false'])
def test_documentation_ci_gate_requires_exact_successful_path(documentation_ci,full):
    """A real aggregate head check covers either full validation or intentional documentation skips."""
    heavy=documentation_ci['HEAVY'];roles=('changes','documentation',*heavy)
    needs={r:{'result':'skipped' if full=='false' and r in heavy else 'success'} for r in roles}
    assert documentation_ci['check_gate'](full,needs)==('full' if full=='true' else 'docs')
    for role in roles:
        original=needs[role]['result']
        for status in ('failure','cancelled','skipped','success'):
            if status==original:continue
            needs[role]['result']=status
            with pytest.raises(ValueError):documentation_ci['check_gate'](full,needs)
        needs[role]['result']=original
    del needs['changes']
    with pytest.raises(ValueError):documentation_ci['check_gate'](full,needs)
    with pytest.raises(ValueError):documentation_ci['check_gate']('',needs)


def test_documentation_ci_workflow_always_reports_without_global_filters():
    """Only heavy jobs are conditional; classification and the aggregate keep a head check on both paths."""
    from pathlib import Path
    import yaml
    workflow=yaml.safe_load((Path(__file__).resolve().parents[1]/'.github/workflows/viewer-ci.yml').read_text())
    assert all(value is None for value in workflow['on'].values())
    jobs=workflow['jobs'];assert 'if' not in jobs['changes'] and 'if' not in jobs['documentation']
    assert jobs['viewer-ci']['if']=='${{ always() }}'
    assert set(jobs['viewer-ci']['needs'])=={'changes','documentation','compatibility','browser-interactions','camera-javascript','browser-coverage'}
    for role in ('compatibility','browser-interactions','camera-javascript'):
        assert jobs[role]['needs']==['changes']
        assert jobs[role]['if']=="${{ !cancelled() && needs.changes.outputs.full != 'false' }}"
    assert jobs['browser-coverage']['if']=="${{ success() && needs.changes.outputs.full != 'false' }}"
    assert next(s for s in jobs['changes']['steps'] if 'uses' in s and s['uses'].startswith('actions/checkout@'))['with']['fetch-depth']==0
    assert jobs['viewer-ci']['steps'][-1]['env']['CI_NEEDS']=='${{ toJSON(needs) }}'
    assert jobs['documentation']['env']['CI_FULL']=='${{ needs.changes.outputs.full }}'



def notebook_stdout_record(outputs):
    """Keep diagnostics on stderr separate while requiring one valid JSON stdout value."""
    import json
    return json.loads(''.join(item['text'] for item in outputs
                              if item['output_type']=='stream' and item.get('name')=='stdout'))


def test_notebook_stdout_record_preserves_json_after_font_cache_diagnostic():
    """Matplotlib cold-cache stderr must not replace the real notebook JSON result."""
    outputs=[dict(output_type='stream',name='stderr',text='Matplotlib is building the font cache.\n'),
             dict(output_type='stream',name='stdout',text='{"png_bytes":'),
             dict(output_type='stream',name='stdout',text='123}\n')]
    assert notebook_stdout_record(outputs)==dict(png_bytes=123)


@pytest.mark.parametrize('stdout',['','not json','{} trailing'])
def test_notebook_stdout_record_rejects_missing_or_malformed_json(stdout):
    """Filtering stderr cannot manufacture a valid output when stdout is absent or invalid."""
    import json
    with pytest.raises(json.JSONDecodeError):
        notebook_stdout_record([dict(output_type='stream',name='stderr',text='{}'),
                                dict(output_type='stream',name='stdout',text=stdout)])


def test_documentation_ci_cli_publishes_output_and_validates_actual_head(documentation_git,tmp_path):
    """The actual CLI transports a boolean output and source-labelled scope through report and gate jobs."""
    import json,os,subprocess,sys
    from pathlib import Path
    repo,git,write,commit,base=documentation_git;write('docs/report.md','Changed.\n');head=commit()
    script=Path(__file__).resolve().parents[1]/'scripts/check_ci_changes.py'
    event=tmp_path/'event.json';event.write_text(json.dumps(dict(before=base,after=head)))
    report=tmp_path/'changes.json';output=tmp_path/'output.txt';docs=tmp_path/'docs.json'
    summary=tmp_path/'summary.md'
    env=os.environ.copy();env.update(GITHUB_EVENT_PATH=str(event),GITHUB_EVENT_NAME='push',GITHUB_SHA=head,GITHUB_OUTPUT=str(output),GITHUB_STEP_SUMMARY=str(summary))
    def run(*args):
        flags=['-I'] if args[0]=='docs' else ['-I','-S']
        return subprocess.run([sys.executable,*flags,str(script),*args],cwd=repo,env=env,capture_output=True,text=True)
    assert run('classify','--report',str(report)).returncode==0
    assert output.read_text()=='full=false\n'
    env['CI_FULL']='true';assert run('docs','--report',str(report),'--output',str(docs)).returncode!=0
    env['CI_FULL']='false'
    assert run('docs','--report',str(report),'--output',str(docs)).returncode==0
    assert json.loads(docs.read_text())==dict(source=head,mode='docs',checked_files=['docs/report.md'],errors=[])
    env['CI_FULL']='false';env['CI_NEEDS']=json.dumps({r:dict(result='success' if r in ('changes','documentation') else 'skipped') for r in ('changes','documentation','compatibility','browser-interactions','camera-javascript','browser-coverage')})
    assert run('gate').returncode==0
    assert summary.read_text()=='Viewer CI passed: docs validation.\n'
    env['CI_FULL']='true';assert run('gate').returncode!=0
    write('docs/report.md','[missing](missing.md)\n');bad_head=commit()
    event.write_text(json.dumps(dict(before=base,after=bad_head)));env['GITHUB_SHA']=bad_head;env['CI_FULL']='false'
    assert run('classify','--report',str(report)).returncode==0
    assert run('docs','--report',str(report),'--output',str(docs)).returncode!=0
    assert any('missing' in error for error in json.loads(docs.read_text())['errors'])



def test_documentation_ci_pr_report_tracks_synthetic_merge_source(documentation_ci,documentation_git):
    """PR scope uses the topic diff while artifact provenance names the actual merge checkout."""
    repo,git,write,commit,base=documentation_git
    git('checkout','-b','target');write('base-module.py');tip=commit()
    git('checkout','-b','topic',base);write('docs/report.md','Topic.\n');head=commit()
    git('checkout','target');git('merge','--no-ff','topic','-m','synthetic merge');source=git('rev-parse','HEAD')
    event={'pull_request':{'base':{'sha':tip},'head':{'sha':head}}}
    report=documentation_ci['classify'](repo,'pull_request',event,source)
    assert report['mode']=='docs' and report['source']==source and report['head']==head and report['base']==base
    assert documentation_ci['check_documentation'](repo,report)['errors']==[]



def test_documentation_ci_binary_to_text_still_requires_full_checks(documentation_ci,documentation_git):
    """Both sides of a Markdown change must be plain text for the report-only path."""
    repo,git,write,commit,_=documentation_git
    (repo/'docs/report.md').write_bytes(b'old\0binary');before=commit()
    write('docs/report.md','Now text.\n');head=commit()
    report=documentation_ci['classify'](repo,'push',dict(before=before,after=head),head)
    assert report['mode']=='full'



def test_compatibility_ci_installs_git_for_history_regressions():
    """Both providers must supply Git before the new temporary-history regression tests run."""
    from pathlib import Path
    import yaml
    root=Path(__file__).resolve().parents[1]
    canonical=yaml.safe_load((root/'.gitlab-ci.yml').read_text())
    assert canonical['compatibility']['script'][:2]==['apt-get update','apt-get install -y --no-install-recommends git ca-certificates']
    mirror=yaml.safe_load((root/'.github/workflows/viewer-ci.yml').read_text())
    assert 'git ca-certificates' in mirror['jobs']['compatibility']['steps'][0]['run']


@pytest.mark.parametrize('path',[
    'docs/viewer-status.md', 'docs/viewer-api.md',
    'docs/viewer-falsy-cleanup-plan.md', 'docs/viewer-falsy-cleanup-results.md',
    'docs/viewer-falsy-cleanup-review.md', 'docs/viewer-compatibility.md',
    'docs/archive/viewer-handoffs.md',
])
@pytest.mark.parametrize('event',['push','pull_request'])
def test_documentation_ci_semantic_markdown_requires_full_checks(documentation_ci,documentation_git,path,event):
    """DCI-1: Python/browser Markdown inputs retain full checks for both event comparisons and stay in generic QA."""
    repo,git,write,commit,base=documentation_git
    write(path,'Changed semantic input.\n');head=commit()
    payload=({'before':base,'after':head} if event=='push' else
             {'pull_request':{'base':{'sha':base},'head':{'sha':head}}})
    report=documentation_ci['classify'](repo,event,payload,head)
    assert report['mode']=='full' and report['docs']==report['files']==[path]
    assert documentation_ci['check_documentation'](repo,report)['errors']==[]
    report['mode']='docs'
    with pytest.raises(ValueError,match='semantic'):
        documentation_ci['check_documentation'](repo,report)


def test_documentation_ci_protects_actual_markdown_consumers(documentation_ci):
    """DCI-1: new status-linked browser input paths cannot escape the protected inventory when targets change."""
    import re
    from pathlib import Path
    root=Path(__file__).resolve().parents[1]
    status=root/'docs/viewer-status.md'
    roles={'implementation plan','validation results','independent review','dependency compatibility','historical handoffs'}
    links=[target for label,target in re.findall(r'\[([^\]]+)\]\(([^)]+)\)',status.read_text(encoding='utf-8'))
           if label.casefold() in roles]
    assert len(links)==len(roles)
    inputs={'docs/viewer-api.md','docs/viewer-status.md'}
    inputs.update((status.parent/target).resolve().relative_to(root).as_posix() for target in links)
    assert inputs <= documentation_ci['SEMANTIC_MARKDOWN']


@pytest.mark.parametrize('entrypoint',['README.md','AGENTS.md'])
def test_documentation_ci_routes_actual_status_contract_failure_to_full_checks(documentation_ci,documentation_git,entrypoint):
    """DCI-1: generic link QA cannot authorize skipping the shared R140 contract after its required label breaks."""
    import re
    from pathlib import Path
    root=Path(__file__).resolve().parents[1]
    repo,git,write,commit,_=documentation_git
    text=(root/'docs/viewer-status.md').read_text(encoding='utf-8')
    write('docs/viewer-status.md',text)
    for target in re.findall(r'\[[^\]]+\]\(([^)]+)\)',text):
        path=(root/'docs'/target).resolve().relative_to(root).as_posix()
        write(path,(root/path).read_text(encoding='utf-8'))
    for name in ['README.md','AGENTS.md']:
        write(name,(root/name).read_text(encoding='utf-8'))
    base=commit()
    _assert_current_status_inventory(repo,entrypoint)
    assert '[implementation plan]' in text
    write('docs/viewer-status.md',text.replace('[implementation plan]','[plan]'));commit()
    with pytest.raises(AssertionError,match='implementation plan'):
        _assert_current_status_inventory(repo,entrypoint)
    report=documentation_push(documentation_ci,documentation_git,before=base)
    assert documentation_ci['check_documentation'](repo,report)['errors']==[]
    assert report['mode']=='full'


@pytest.mark.parametrize('destination,filename',[
    ('note(v1).md','note(v1).md'),
    ('note(one(two(three))).md','note(one(two(three))).md'),
    (r'note\(v1\).md','note(v1).md'),
    (r'note\(v1.md','note(v1.md'),
    (r'note\[v1\].md','note[v1].md'),
    ('<note(v1).md>','note(v1).md'),
    ('<note version(v1).md>','note version(v1).md'),
    ('note%28v1%29.md#heading','note(v1).md'),
])
@pytest.mark.parametrize('style',['inline','reference'])
def test_documentation_ci_parenthesized_links_resolve_existing_targets(documentation_ci,documentation_git,destination,filename,style):
    """DCI-2: valid inline/reference destinations preserve nested parentheses, escapes, angle spaces and URL encoding."""
    from urllib.parse import unquote,urlsplit
    repo,git,write,commit,_=documentation_git
    write('docs/'+filename,'# Existing target\n');base=commit()
    text=('[version]('+destination+')\n' if style=='inline' else
          '[version][r]\n\n[r]: '+destination+'\n')
    write('docs/report.md',text);commit()
    targets=list(documentation_ci['markdown_targets'](text))
    assert len(targets)==1 and unquote(urlsplit(targets[0][1]).path)==filename
    report=documentation_push(documentation_ci,documentation_git,before=base)
    assert report['mode']=='docs'
    assert documentation_ci['check_documentation'](repo,report)['errors']==[]


@pytest.mark.parametrize('title',['"release (v1)"',"'release (v1)'",'(release title)'])
@pytest.mark.parametrize('style',['inline','reference'])
def test_documentation_ci_parenthesized_destinations_stop_before_titles(documentation_ci,documentation_git,title,style):
    """DCI-2: optional quoted or parenthesized titles are not appended to the local path."""
    repo,git,write,commit,_=documentation_git
    write('docs/note(v1).md');base=commit()
    text=('[version](note(v1).md '+title+')\n' if style=='inline' else
          '[version][r]\n\n[r]: note(v1).md '+title+'\n')
    write('docs/report.md',text);commit()
    assert [target for _,target in documentation_ci['markdown_targets'](text)]==['note(v1).md']
    assert documentation_ci['check_documentation'](repo,documentation_push(documentation_ci,documentation_git,before=base))['errors']==[]


def test_documentation_ci_multiple_parenthesized_links_keep_fences_and_code_excluded(documentation_ci,documentation_git):
    """DCI-2: two same-line destinations are independent and fenced/inline-code examples stay excluded."""
    repo,git,write,commit,_=documentation_git
    for name in ['a(v1).md','b(two(three)).md']:write('docs/'+name)
    base=commit()
    text=('[a](a(v1).md) [b](b(two(three)).md) `code [bad](missing(v1).md)`\n'
          '```markdown\n[bad](missing(v1).md)\n```\n')
    write('docs/report.md',text);commit()
    assert list(documentation_ci['markdown_targets'](text))==[(1,'a(v1).md'),(1,'b(two(three)).md')]
    assert documentation_ci['check_documentation'](repo,documentation_push(documentation_ci,documentation_git,before=base))['errors']==[]


@pytest.mark.parametrize('text,target',[
    ('[bad](missing(v1).md)\n','missing(v1).md'),
    (r'[bad](missing\(v1\).md)'+'\n','missing(v1).md'),
    ('[bad](<missing(v1).md>)\n','missing(v1).md'),
    ('[bad][r]\n\n[r]: missing(v1).md "title"\n','missing(v1).md'),
    ('[bad](../../outside(v1).md)\n','../../outside(v1).md'),
])
def test_documentation_ci_parenthesized_missing_or_outside_links_still_fail(documentation_ci,documentation_git,text,target):
    """DCI-2: recognizing parentheses must not suppress a genuine missing/outside-target error."""
    repo,git,write,commit,_=documentation_git
    write('docs/report.md',text);commit()
    errors=documentation_ci['check_documentation'](repo,documentation_push(documentation_ci,documentation_git))['errors']
    assert len(errors)==1 and errors[0].endswith('local link '+target)


@pytest.mark.parametrize('text,filename',[
    ('[outer [inner]](note(v1).md)\n','note(v1).md'),
    (r'[outer \[inner\]](note(v1).md)'+'\n','note(v1).md'),
    ('[v](note&#40;v1&#41;.md)\n','note(v1).md'),
    ('[v](note&amp;v1.md)\n','note&v1.md'),
    ('[v](note\u00a0(v1).md)\n','note\u00a0(v1).md'),
    ('[v][r]\n\n[r]: note&#40;v1&#41;.md\n','note(v1).md'),
    ('[v][r]\n\n[r]: note\u00a0(v1).md\n','note\u00a0(v1).md'),
    ('[real](note(v1).md "example [fake](missing.md)")\n','note(v1).md'),
    (r'\\[real](note(v1).md)'+'\n','note(v1).md'),
    ('![outer [inner]](note(v1).md)\n','note(v1).md'),
])
def test_documentation_ci_commonmark_targets_resolve_without_false_failures(documentation_ci,documentation_git,text,filename):
    """Parser retirement: nested labels, entity references, NBSP, title text and image sources follow rendered semantics."""
    from urllib.parse import unquote,urlsplit
    repo,git,write,commit,_=documentation_git
    write('docs/'+filename,'# Existing\n');base=commit()
    write('docs/report.md',text);commit()
    targets=list(documentation_ci['markdown_targets'](text))
    assert len(targets)==1 and unquote(urlsplit(targets[0][1]).path)==filename
    assert documentation_ci['check_documentation'](repo,documentation_push(documentation_ci,documentation_git,before=base))['errors']==[]


@pytest.mark.parametrize('text',[
    r'\[v](missing(v1).md)'+'\n',
    r'\\\[v](missing(v1).md)'+'\n',
    '\x60[v](missing(v1).md)\x60\n',
    '\x60\x60\x60markdown\n[v](missing(v1).md)\n\x60\x60\x60\n',
    '    [v](missing(v1).md)\n',
])
def test_documentation_ci_nonlinks_do_not_create_dependencies(documentation_ci,documentation_git,text):
    """Parser retirement: odd escape parity and inline/fenced/indented code must not invent missing dependencies."""
    repo,git,write,commit,_=documentation_git
    write('docs/report.md',text);commit()
    assert list(documentation_ci['markdown_targets'](text))==[]
    assert documentation_ci['check_documentation'](repo,documentation_push(documentation_ci,documentation_git))['errors']==[]


@pytest.mark.parametrize('text',[
    '[outer [inner]](missing(v1).md)\n',
    '[v](missing&#40;v1&#41;.md)\n',
    '[v](missing\u00a0(v1).md)\n',
    '![image](missing(v1).md)\n',
    '[v][r]\n\n[r]: missing&#40;v1&#41;.md\n',
    '[unused]: missing(v1).md\n',
    '[v](&#46;&#46;/&#46;&#46;/outside(v1).md)\n',
])
def test_documentation_ci_commonmark_missing_targets_still_fail(documentation_ci,documentation_git,text):
    """Parser retirement: decoded/nested/image/unused-reference targets retain missing-file and containment failures."""
    repo,git,write,commit,_=documentation_git
    write('docs/report.md',text);commit()
    errors=documentation_ci['check_documentation'](repo,documentation_push(documentation_ci,documentation_git))['errors']
    assert len(errors)==1 and 'missing or outside-repository' in errors[0]


def test_documentation_ci_checks_repeated_reference_target_once(documentation_ci,documentation_git):
    """Parser retirement: repeated use and its reference definition produce one actionable missing-target diagnostic."""
    repo,git,write,commit,_=documentation_git
    text='[a][r] [b][r]\n\n[r]: missing(v1).md\n'
    write('docs/report.md',text);commit()
    assert list(documentation_ci['markdown_targets'](text))==[(3,'missing(v1).md')]
    errors=documentation_ci['check_documentation'](repo,documentation_push(documentation_ci,documentation_git))['errors']
    assert len(errors)==1


def test_documentation_ci_parser_tooling_is_pinned_and_isolated():
    """Parser retirement: the two-wheel lock must agree with root dev metadata, both stacks and the isolated docs command."""
    import re,tomllib
    from pathlib import Path
    from packaging.requirements import Requirement
    import yaml
    root=Path(__file__).resolve().parents[1]
    metadata=tomllib.loads((root/'pyproject.toml').read_text(encoding='utf-8'))
    dev=[Requirement(value) for value in metadata['project']['optional-dependencies']['dev']]
    parser=next(req for req in dev if req.name=='markdown-it-py')
    locked={}
    for line in (root/'ci/requirements-docs.txt').read_text(encoding='utf-8').splitlines():
        if not line or line.startswith('#'):continue
        assert re.fullmatch(r'[a-z-]+==[0-9.]+ --hash=sha256:[0-9a-f]{64}',line)
        requirement=Requirement(line.split()[0]);version=next(iter(requirement.specifier)).version
        locked[requirement.name]=version
    assert set(locked)=={'markdown-it-py','mdurl'} and locked['markdown-it-py'] in parser.specifier
    for stack in ['minimum','current']:
        requirements=(root/('ci/constraints-'+stack+'.txt')).read_text(encoding='utf-8').splitlines()
        for name,version in locked.items():assert name+'=='+version in requirements
    jobs=yaml.safe_load((root/'.github/workflows/viewer-ci.yml').read_text())['jobs']
    commands=[step.get('run','') for step in jobs['documentation']['steps']]
    assert 'python3 -m venv build/docs-ci\nbuild/docs-ci/bin/python -m pip install --only-binary=:all: --require-hashes -r ci/requirements-docs.txt' in commands
    assert 'build/docs-ci/bin/python scripts/check_ci_changes.py docs' in commands
    assert 'python3 scripts/check_ci_changes.py classify' in [step.get('run','') for step in jobs['changes']['steps']]
    assert 'python3 scripts/check_ci_changes.py gate' in [step.get('run','') for step in jobs['viewer-ci']['steps']]


@pytest.mark.parametrize('entrypoint',['README.md','AGENTS.md'])
@pytest.mark.parametrize('as_string',[False,True])
def test_documentation_ci_status_helper_isolates_explicit_roots(tmp_path,entrypoint,as_string):
    """Test ownership: alternating valid/broken roots cannot depend on or mutate the importing module filename."""
    original_file=__file__
    roles=['implementation plan','validation results','independent review','dependency compatibility','historical handoffs']
    roots=[]
    for name in ['valid','broken']:
        root=tmp_path/name;(root/'docs').mkdir(parents=True)
        for page in ['README.md','AGENTS.md']:
            (root/page).write_text('[Current viewer status](docs/viewer-status.md)\n',encoding='utf-8')
        links=[]
        for index,role in enumerate(roles):
            target='target-'+str(index)+'.md'
            (root/'docs'/target).write_text('# Evidence\n',encoding='utf-8')
            label='plan' if name=='broken' and role=='implementation plan' else role
            links.append('['+label+']('+target+')')
        (root/'docs/viewer-status.md').write_text('\n'.join(links)+'\n',encoding='utf-8')
        roots.append(str(root) if as_string else root)
    _assert_current_status_inventory(roots[0],entrypoint)
    with pytest.raises(AssertionError,match='implementation plan'):
        _assert_current_status_inventory(roots[1],entrypoint)
    _assert_current_status_inventory(roots[0],entrypoint)
    assert __file__==original_file


_DOC_LINE_SEPARATORS = (
    pytest.param('\u2028',id='LS'), pytest.param('\u2029',id='PS'),
    pytest.param('\x85',id='NEL'), pytest.param('\x0b',id='VT'), pytest.param('\x0c',id='FF'),
)
_DOC_LINE_ENDINGS = (pytest.param('\n',id='LF'),pytest.param('\r\n',id='CRLF'),pytest.param('\r',id='CR'))


@pytest.mark.parametrize('separator',_DOC_LINE_SEPARATORS)
@pytest.mark.parametrize('ending',_DOC_LINE_ENDINGS)
@pytest.mark.parametrize('placement',['before','after'])
def test_documentation_ci_line_coordinates_preserve_outside_markers(documentation_ci,separator,ending,placement):
    """Line coordinates: valid Unicode prose cannot move an outside marker into a parsed code-block exclusion."""
    fence=chr(96)*3
    lines=['prefix'+separator+'split',fence+'text','example',fence]
    if placement=='before':
        lines.insert(1,'<<<<<<< branch');expected=2
    else:
        lines.append('>>>>>>> branch');expected=5
    assert list(documentation_ci['markdown_targets'](ending.join(lines)+ending))==[(expected,None)]


@pytest.mark.parametrize('separator',_DOC_LINE_SEPARATORS)
@pytest.mark.parametrize('style',['fenced','indented','prose'])
def test_documentation_ci_line_examples_do_not_invent_conflicts(documentation_ci,separator,style):
    """Line coordinates: Unicode separators retain code exclusions and do not create a physical marker line in prose."""
    fence=chr(96)*3
    if style=='fenced':
        text=fence+'text\nprefix'+separator*6+'split\n<<<<<<< example\n'+fence+'\n'
    else:
        text=('    ' if style=='indented' else '')+'prefix'+separator+'<<<<<<< example\n'
    assert list(documentation_ci['markdown_targets'](text))==[]


def _complete_unicode_conflict(separator):
    fence=chr(96)*3
    return ('text'+(separator+'split')*5+'\n<<<<<<< ours\nold\n=======\nnew\n>>>>>>> theirs\n'
            +fence+'text\na\nb\nc\nd\n'+fence+'\n')


@pytest.mark.parametrize('separator',_DOC_LINE_SEPARATORS)
def test_documentation_ci_complete_unicode_conflict_is_rejected(documentation_ci,documentation_git,separator):
    """Line coordinates: a whole unresolved conflict before a later fence cannot receive a clean docs-mode report."""
    repo,git,write,commit,_=documentation_git
    (repo/'docs/report.md').write_bytes(_complete_unicode_conflict(separator).encode('utf-8'));commit()
    report=documentation_push(documentation_ci,documentation_git)
    assert report['mode']=='docs'
    assert documentation_ci['check_documentation'](repo,report)['errors']==[
        'docs/report.md:2: unresolved conflict marker','docs/report.md:6: unresolved conflict marker']


@pytest.mark.parametrize('separator',_DOC_LINE_SEPARATORS)
@pytest.mark.parametrize('ending',['\n','\r\n'],ids=['LF','CRLF'])
def test_documentation_ci_line_diagnostics_align_formatting_and_links(documentation_ci,documentation_git,separator,ending):
    """Line coordinates: whitespace and parsed-link diagnostics share physical CommonMark line numbers."""
    repo,git,write,commit,_=documentation_git
    text=ending.join(['lead'+separator+'split','','bad ','','[missing](missing.md)'])+ending
    (repo/'docs/report.md').write_bytes(text.encode('utf-8'));commit()
    errors=documentation_ci['check_documentation'](repo,documentation_push(documentation_ci,documentation_git))['errors']
    assert errors==['docs/report.md:3: trailing whitespace',
                    'docs/report.md:5: missing or outside-repository local link missing.md']


@pytest.mark.parametrize('ending',_DOC_LINE_ENDINGS)
def test_documentation_ci_line_policy_retains_terminal_lf_requirement(documentation_ci,documentation_git,ending):
    """Line coordinates: normalization does not relax the existing terminal-LF policy or reject Unicode prose."""
    repo,git,write,commit,_=documentation_git
    (repo/'docs/report.md').write_bytes(('prose\u2028split'+ending).encode('utf-8'));commit()
    errors=documentation_ci['check_documentation'](repo,documentation_push(documentation_ci,documentation_git))['errors']
    assert errors==(['docs/report.md: NUL byte or missing terminal newline'] if ending=='\r' else [])


def test_documentation_ci_cli_rejects_complete_unicode_conflict(documentation_ci,documentation_git,tmp_path):
    """Line coordinates: the actual CLI exits unsuccessfully and retains both diagnostics for the complete conflict."""
    import json,os,subprocess,sys
    from pathlib import Path
    repo,git,write,commit,_=documentation_git
    (repo/'docs/report.md').write_bytes(_complete_unicode_conflict('\u2028').encode('utf-8'));commit()
    report=documentation_push(documentation_ci,documentation_git)
    scope=tmp_path/'scope.json';scope.write_text(json.dumps(report),encoding='utf-8')
    output=tmp_path/'diagnostics.json'
    script=Path(__file__).resolve().parents[1]/'scripts/check_ci_changes.py'
    result=subprocess.run([sys.executable,'-I',str(script),'docs','--report',str(scope),'--output',str(output)],
                          cwd=repo,env=dict(os.environ,CI_FULL='false'),capture_output=True,text=True)
    assert result.returncode==1,result.stdout+result.stderr
    packet=json.loads(output.read_text(encoding='utf-8'))
    assert packet['source']==git('rev-parse','HEAD') and packet['mode']=='docs'
    assert packet['errors']==['docs/report.md:2: unresolved conflict marker',
                              'docs/report.md:6: unresolved conflict marker']
