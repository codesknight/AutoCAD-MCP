# 2026-11-29 PID复用的恢复预检

原始大图attempt23正常退出专用Node45716后，Windows把该PID分配给Chrome。attempt24因此被MCP旧PID-only预检拒绝，stage=not_dispatched、native_invoked=false、无claim、未复制/Open、0 unknown；原失败保留。没有结束Chrome。

补本地授权可选原executable身份，复用同一OpenProcess有限权限句柄的退出状态和QueryFullProcessImageNameW，再用samefile核验。原路径来自实际记录的Node24启动命令，并非以当前进程名或空journal猜测原writer死亡。实际Native查询证明45716映像为Chrome，与原Node文件不同。相同映像、不能查询、文件缺失继续拒绝；复制前/映射后双检。旧grant及unknown规则不变。

依据：[Microsoft QueryFullProcessImageNameW](https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-queryfullprocessimagenamew)允许有限查询权限句柄，flags=0返回Win32完整映像路径。

38个checkpoint测试通过，涵盖不同映像、相同映像、查询失败、缺文件、无原路径、非法路径及双阶段检查。全量365 passed / 34 skipped。真实原始图的新恢复请求已成功返回3620实体完整映射（已接入Cader），本地恢复预检及副本校验实机通过；整图视觉与最终文件验收仍在进行，不以恢复通过冒充图纸质量通过。
