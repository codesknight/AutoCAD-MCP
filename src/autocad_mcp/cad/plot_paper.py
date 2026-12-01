"""Read-only physical paper facts, not an inferred pixel/entity transform."""
import pythoncom
from win32com.client import VARIANT
from autocad_mcp.cad.capture import method, plain, retry_read


def observe_plot_paper(layout, configured):
    def pair(name, vt, initial):
        if getattr(layout, '_oleobj_', None) is None:
            return retry_read(lambda: method(layout, name)())
        def read():
            a = VARIANT(pythoncom.VT_BYREF | vt, initial)
            b = VARIANT(pythoncom.VT_BYREF | vt, initial)
            method(layout, name)(a, b)
            return a.value, b.value
        return retry_read(read)
    try:
        return {'observed': True,
                'paper_size': plain(pair('GetPaperSize', pythoncom.VT_R8, 0.0)),
                'paper_margins': plain(pair('GetPaperMargins', pythoncom.VT_VARIANT, None)),
                'paper_units': configured['PaperUnits'],
                'plot_origin': configured['PlotOrigin'],
                'configuration': {key: configured[key] for key in (
                    'ConfigName', 'CanonicalMediaName', 'PlotType', 'PlotRotation',
                    'UseStandardScale', 'StandardScale', 'CenterPlot',
                    'window', 'custom_scale')}}
    except Exception:
        # Missing read-only metadata does not invalidate a proven restoration or
        # imply an exact frame. The PNG remains usable under its old contract.
        return {'observed': False, 'reason': 'PLOT_PAPER_METADATA_UNAVAILABLE'}
