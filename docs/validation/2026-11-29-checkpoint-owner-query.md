# 已退出writer的Windows查询权限（PR #49 协同回归）

来源：Cader REQ-053 / Issue #20 的原始大图恢复回归。原writer38636已退出，CIM/Get-Process不再列出；OpenProcess(PROCESS_QUERY_INFORMATION)返回5，但PROCESS_QUERY_LIMITED_INFORMATION可取得句柄，GetExitCodeProcess返回0。这是已终止进程对象的权限兼容性问题，不以CIM查无进程推断退出。

最小修复：require_dead使用GetExitCodeProcess所需的最低查询权限，仍读取真实退出码。259仍拒绝，OpenProcess无权限/状态不可查仍拒绝，无法确认PID或仍运行的复用PID不放行。仅ERROR_INVALID_PARAMETER（87）保持现有PID不存在规则。不修改grant、claim、Native恢复或未知写入政策。

依据：[Microsoft GetExitCodeProcess](https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-getexitcodeprocess)明确支持两类查询权限。

实测：真实原writer38636以limited rights读取退出码0；真实当前Python PID仍被require_dead拒绝。`C:/Users/LiuYanhong/.conda/envs/autocad-mcp/python.exe -m pytest -q tests/test_checkpoint.py`：30 passed；`... -m pytest -q tests`：347 passed、34 skipped（未启用CAD集成项）。新增5个离线用例覆盖退出/运行/不存在/权限拒绝/退出查询失败及句柄关闭。

Ruff：通过Cader工具环境执行`uv run --project cader-mcp python -m ruff check --isolated --select E4,E7,E9,F <两修改文件>`通过；`uv run --project cader-mcp ruff format --check <两修改文件>`通过。继承Cader严格规则的无select检查发现28项既有SIM905/C408等问题，未为本最小修复批量改写无关代码，不将该检查标为通过。

原始DWG、attempt19未知/claim、attempt21已批准基线及attempt22只读观察证据均在Cader私有run中保留。本修复不把恢复成功或Native字段一致升级为整图验收；真实修复版联合回归继续中，PR49仍保持草稿，不合并。
