# Native批次定位辅助证据（与Cader #20联合）

原始4121实体大图的局部真实PNG没有精确像素/实体映射，模型无法可靠指认本批实体。新增可选entity_ids，复用export_current_view/P1journal/COM身份边界；每目标严格Native字段与Handle/ID/hash、实际WMF字节hash、非空选择集、完整目标窗口、视图/背景恢复和ACK记录进入autocad-entity-capture/1。HTTP明确修改前拒绝，无COM回退。不新增绘图/保存/删除或重放入口。

仅选择集WMF用于身份辅助，不称精确像素变换或任务通过。隐藏AutoCAD采用ActiveViewport配置及恢复，不依赖可见主窗口ZoomWindow。请求前拒绝非模型空间/非俯视/扭转/不支持实体/越界/重复或空ID；失败恢复不消除unknown ACK。

383离线测试通过、34个显式实机测试跳过。新增16个确定性COM模拟测试、真实MCP内存协议参数路由、HTTP派发前拒绝；旧44工具兼容性快照增加可选字段，旧参数与required不变。原全量第一次合同快照失败保留，更新增量快照后通过。

实机使用专用只读原始大图副本：Native WMF1362字节，选择/视图/背景/目标字段前后一致，原DWG hash不变；Cader严格解析回执并Windows GDI渲染2055×955PNG，0图元写入。是证据链实际验证，非真实模型/整图验收。早期ZoomWindow隐藏窗口ACK未知的专用诊断窗口仍保留，不接管、不重放或改写。Cader待冷加载执行原始大图35窗/全局/文件联合回归。

私有证据位于Cader .cader/runs/source-worklist-20261127/native-target-diagnostic02/report07.json和renderer07.json。公共记录不提交私有图纸或截图。协同实现位于独立worktree/分支，不修改MCP原工作区未提交的用户文件。PR49保持草稿，不自动合并。
