"""Read-only observation fixtures, never actual CAD evidence."""
from types import SimpleNamespace
from autocad_mcp.cad.plot_paper import observe_plot_paper


def test_paper_observation_has_only_native_read_facts():
    config = dict(ConfigName='PublishToWeb PNG.pc3', CanonicalMediaName='fixture',
                  PlotType=4, PlotRotation=0, UseStandardScale=True, StandardScale=0,
                  CenterPlot=True, PaperUnits=2, PlotOrigin=[0, 0],
                  window=[[0, 0], [2560, 1440]], custom_scale=[1, 1])
    calls = []
    def read_size():
        calls.append('GetPaperSize')
        return [2560, 1440]
    layout = SimpleNamespace(GetPaperSize=read_size,
                             GetPaperMargins=lambda: [[0, 0], [0, 0]])
    result = observe_plot_paper(layout, config)
    assert result['observed'] and result['paper_size'] == [2560, 1440]
    assert result['paper_margins'] == [[0, 0], [0, 0]]
    assert result['configuration']['StandardScale'] == 0
    assert calls == ['GetPaperSize']


def test_missing_paper_read_does_not_invent_a_mapping_or_raise_native_unknown():
    assert observe_plot_paper(SimpleNamespace(), {}) == {
        'observed': False, 'reason': 'PLOT_PAPER_METADATA_UNAVAILABLE'}
