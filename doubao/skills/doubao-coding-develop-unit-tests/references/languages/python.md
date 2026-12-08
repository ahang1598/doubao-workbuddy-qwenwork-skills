# Python 适配

- 从 `pyproject.toml`、pytest/tox 配置、锁文件、环境说明和邻近测试确认 runner、fixture 与命令。
- patch 被测代码实际查找名称的位置，并用 fixture、`mock.patch` 或 cleanup 自动恢复。
- 对 async 函数、生成器和 context manager 驱动完整生命周期，验证结果、异常和资源释放。管理器可返回独立对象时，用一个角色可区分的替身验证使用进入返回值、清理仍走管理器；协议要求异常三元组时，在退出调用当时记录 traceback 与原异常的对应关系，不只检查类型，也不锁定无契约依据的帧名。
- 设置与断言相同的输入分区可参数化合并；断言完整返回结构和关键状态。
- 用 `tmp_path`、`tempfile`、`monkeypatch` 或 `addCleanup` 隔离文件、环境与全局状态。
- 使用项目环境运行聚焦测试和文件/模块回归，确认收集数非零。
- 禁用或外置 bytecode、pytest、coverage 和报告缓存；只清理本任务生成的临时产物。
