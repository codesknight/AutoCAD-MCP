# 局部打印纸幅观察（与Cader #20、BUG186联合）

export_current_view的capture/1 view_evidence可选附plot_paper。仅在打印前后读取的纸幅、边距、单位、配置、原点、窗口和custom_scale一致时标observed及verified_after_plot；失败/变化声明不可用，PNG原契约与恢复/ACK保障不变。没有新增工具、写图元、重放或全局精确像素/实体映射。

原4121实体只读副本实际验证：PNG2560×1440、像素单位、零边距，两个窗口比例的Native居中原点分别186.666666667和915.555555556；完整恢复、0图元写入。Cader在严格限定参数下计算名义窗口并裁去留白，使用5个冻结Native顶点核对实际PNG，均在2像素邻域命中墨迹。私有证据plot-frame-probe03/04及其cader-proof.json保留在Cader的native-target-diagnostic02。不是完整图纸验收，原unknown诊断窗口仍保留。

MCP385离线通过、34显式CAD用例跳过；Cader934项初次全量通过，最终及CI继续记录。Native纸幅观察失败不把已确认恢复降级为unknown；客户端必须自行严格校验单位、边距、PNG尺寸、原生居中/缩放、投影与请求身份。PR49/50不因探针通过而自动合并。

兼容性：新增include_plot_paper=false可选参数及COM能力声明；仅客户端显式true时返回额外字段，严格旧客户端的默认PNG回执不变。HTTP在派发前拒绝true。最终386测试通过、34skip；opt-in实机probe05/06验证保留。
