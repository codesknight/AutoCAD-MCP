"""Real MCP JSON-RPC tests with fake CAD; no external CAD/VQA/model calls."""
import asyncio
import json
from pathlib import Path
import subprocess
import sys

import pytest
from mcp.shared.memory import create_connected_server_and_client_session

from autocad_mcp import state
from autocad_mcp.server import mcp

FIXTURES = Path(__file__).parent / "fixtures"
TOOLS = json.loads((FIXTURES / "mcp-tools-v0.1.json").read_text(encoding="utf-8"))
CALLS = json.loads((FIXTURES / "mcp-calls-v0.1.json").read_text(encoding="utf-8"))


def stable_schema(tool):
    return {key: tool.get(key) for key in ("name", "description", "inputSchema", "outputSchema")}


def test_actual_mcp_selected_entity_export_routes_explicit_scope(monkeypatch):
    from autocad_mcp.tools import document_tools
    calls = []
    class Controller:
        def export_current_view(self, path, **kwargs):
            calls.append((path, kwargs))
            return {'result': path, 'capture': {'fixture': True}}
    monkeypatch.setattr(document_tools, 'get_controller', lambda: Controller())
    async def run():
        async with create_connected_server_and_client_session(mcp) as client:
            result = await client.call_tool('export_current_view', dict(
                file_path='target.wmf', request_id='selected-fixture',
                entity_ids=[7, 8], world_window=[0, 0, 20, 10]))
            assert not result.isError
            assert result.structuredContent['result'] == 'target.wmf'
    asyncio.run(run())
    assert calls == [('target.wmf', {'request_id': 'selected-fixture',
                     'world_window': [0.0, 0.0, 20.0, 10.0], 'min_long_edge': 0,
                     'entity_ids': [7, 8]})]


def normalized(value):
    # Coordinate tuples in Python intentionally correspond to JSON arrays.
    return json.loads(json.dumps(value))


def test_actual_stdio_tool_discovery_matches_baseline(tmp_path):
    target = tmp_path / "tools.json"
    subprocess.run([sys.executable, "scripts/export_mcp_contract.py", "--output", str(target)],
                   cwd=Path(__file__).resolve().parents[1], check=True, timeout=30,
                   capture_output=True)
    actual = json.loads(target.read_text(encoding="utf-8"))
    baseline={tool['name']:stable_schema(tool) for tool in TOOLS}
    discovered={tool['name']:stable_schema(tool) for tool in actual}
    additive=json.loads((FIXTURES/'mcp-source-index-tools-v1.json').read_text(encoding='utf-8'))
    changed={tool['name']:stable_schema(tool) for tool in additive}
    assert {name:discovered[name] for name in changed} == changed
    assert {name:discovered[name] for name in baseline if name not in changed} == {
        name:value for name,value in baseline.items() if name not in changed
    }
    for name in changed:
        old,new=baseline[name]['inputSchema'],discovered[name]['inputSchema']
        assert new.get('required',[]) == old.get('required',[])
        assert all(new['properties'][key] == value for key,value in old['properties'].items())
        assert not set(new.get('required',[])) & (set(new['properties'])-set(old['properties']))
    execution_names = {'get_document_binding','execute_observed_operation','get_execution_status'}
    assert set(discovered)-set(baseline)-execution_names == {
        'get_backend_status','get_job_status','execute_atomic_batch','query_entities_page',
        'create_working_drawing','get_working_drawing','save_working_drawing','reopen_saved_drawing',
    }
    runtime=json.loads((FIXTURES/'mcp-runtime-tools-v0.2.json').read_text(encoding='utf-8'))
    assert {name:discovered[name] for name in set(discovered)-set(baseline)-execution_names} == {
        tool['name']:stable_schema(tool) for tool in runtime
    }
    execution=json.loads((FIXTURES/'mcp-execution-tools-v1.json').read_text(encoding='utf-8'))
    assert {name:discovered[name] for name in execution_names} == {
        tool['name']:stable_schema(tool) for tool in execution
    }


@pytest.mark.parametrize("case", CALLS, ids=lambda row: row["tool"])
def test_legacy_tool_arguments_and_results_over_mcp(case, monkeypatch):
    calls = []
    class Backend:
        def execute(self, operation, payload):
            calls.append((operation, normalized(payload)))
            return case["result"]
        def close(self): pass
    state.close_backend()
    monkeypatch.setattr(state, "create_backend", lambda _: Backend())
    async def run():
        async with create_connected_server_and_client_session(mcp) as client:
            response = await client.call_tool(case["tool"], case["arguments"])
            assert not response.isError
            assert [item.text for item in response.content] == [case["text"]]
            assert response.structuredContent == {"result": case["text"]}
    try:
        asyncio.run(run())
        assert calls == [(case["operation"], case["payload"])]
    finally:
        state.close_backend()


def test_invalid_mcp_arguments_never_reach_backend(monkeypatch):
    def forbidden(*args):
        pytest.fail("Invalid MCP input must not create a backend")
    state.close_backend()
    monkeypatch.setattr(state, "create_backend", forbidden)
    async def run():
        async with create_connected_server_and_client_session(mcp) as client:
            response = await client.call_tool("draw_circle", {"center_x":0,"center_y":0,"center_z":0})
            assert response.isError
    asyncio.run(run())


def test_one_client_disconnect_cannot_close_another_clients_backend(monkeypatch):
    events = []
    class Backend:
        closed = False
        def execute(self, operation, payload):
            assert not self.closed, "Another client disconnected and closed our backend"
            return ["0"]
        def close(self):
            self.closed = True
            events.append("close")
    state.close_backend()
    monkeypatch.setattr(state, "create_backend", lambda _: Backend())
    async def run():
        async with create_connected_server_and_client_session(mcp) as first:
            assert not (await first.call_tool("list_layers", {})).isError
            async with create_connected_server_and_client_session(mcp) as second:
                assert not (await second.call_tool("list_layers", {})).isError
            assert events == []
            assert not (await first.call_tool("list_layers", {})).isError
        assert events == ["close"]
    try:
        asyncio.run(run())
    finally:
        state.close_backend()
