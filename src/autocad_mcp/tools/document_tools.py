import json
from uuid import uuid4

from mcp.server.fastmcp import FastMCP
from mcp.types import CallToolResult, TextContent

from autocad_mcp import state
from autocad_mcp.cad.capture import CADCaptureError
from autocad_mcp.cad.connection import CADNewDocumentError
from autocad_mcp.state import get_controller


def register(mcp: FastMCP) -> None:
    @mcp.tool()
    def new_drawing(request_id: str = "") -> CallToolResult:
        """新建一张空白图纸并切换过去（不会碰当前正在编辑的图纸），
        返回新图纸的名字。做实验性的绘图操作前建议先调用这个，
        避免不小心画到用户正在编辑的真实图纸上。
        """
        try:
            name = state.new_document()
            return CallToolResult(content=[TextContent(type="text", text=name)],
                                  structuredContent={"result": name})
        except CADNewDocumentError as exc:
            evidence = {**exc.evidence, "request_id": request_id or str(uuid4())}
            return CallToolResult(isError=True, structuredContent=evidence,
                                  content=[TextContent(type="text", text=json.dumps(evidence, ensure_ascii=False))])

    @mcp.tool()
    def save_drawing(file_path: str, overwrite: bool = False) -> str:
        """将当前图纸另存为指定路径。默认不允许 file_path 和当前文档的原始路径相同
        （避免覆盖用户正在编辑的真实图纸）；确实要覆盖原文件时传 overwrite=True。
        """
        get_controller().save_drawing(file_path, overwrite=overwrite)
        return f"saved to {file_path}"

    @mcp.tool()
    def export_current_view(file_path: str = "", request_id: str = "",
                            world_window: list[float] | None = None,
                            min_long_edge: int = 0,
                            entity_ids: list[int] | None = None,
                            include_plot_paper: bool = False) -> CallToolResult:
        """把当前 AutoCAD 模型布局全图导出成 PNG；纸布局在修改前拒绝，不自动切换。
        不填 file_path 会生成临时路径。可选 request_id 关联打印状态恢复证据，
        不是重放授权。成功返回路径，关联调用附恢复回执；失败保留阶段及恢复证据。
        world_window=[xmin,ymin,xmax,ymax]可指定WCS XY平面局部窗口（仅俯视、无扭转）；
        min_long_edge=0沿用默认，512..4096选择真实PNG介质像素，不作插值放大。
        COM可选entity_ids（1..64个非重复模型空间实体）仅导出这些实体的原生WMF，
        此时file_path须是新.wmf路径，world_window须完整包含目标；返回选择集/视图恢复证据。
        include_plot_paper=True可请求PNG打印前后纸幅纯读观测；默认不增加此字段，
        严格旧客户端保持原回执格式。不可用/变化时不推断像素映射。
        WMF是实体身份辅助证据，不是完整图纸或精确像素到CAD变换，仍需原始PNG验收。
        """
        try:
            controller = get_controller()
            options = ({"world_window": world_window, "min_long_edge": min_long_edge}
                       if world_window is not None or min_long_edge else {})
            if entity_ids is not None:
                options["entity_ids"] = entity_ids
            if include_plot_paper:
                options["include_plot_paper"] = True
            value = (controller.export_current_view(file_path or None, request_id=request_id, **options)
                     if request_id else controller.export_current_view(file_path or None, **options))
            payload = value if isinstance(value, dict) else {"result": value}
            return CallToolResult(content=[TextContent(type="text", text=payload["result"])],
                                  structuredContent=payload)
        except CADCaptureError as exc:
            return CallToolResult(isError=True, structuredContent=exc.evidence,
                                  content=[TextContent(type="text", text=json.dumps(exc.evidence, ensure_ascii=False))])
