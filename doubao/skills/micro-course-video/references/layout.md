# 包内路径约定

SKILL_ROOT 是唯一根 SKILL.md 所在目录；MODULE_ROOT 是 `$SKILL_ROOT/styles/<模块id>`；PROJECT_ROOT 是独立视频工程目录。执行前由当前真实路径设置这三个变量，不使用安装机器绝对路径。

MODULE.md 中 `scripts/`、`references/`、`assets/template/` 均相对 MODULE_ROOT；模板复制后 `web/`、`audio/`、`tools/`、`out/` 均相对 PROJECT_ROOT。模块命令先 `cd "$MODULE_ROOT"`；工程命令先 `cd "$PROJECT_ROOT"`。

共享音色文件总是 `$SKILL_ROOT/assets/voice-reference/doubao-voice-reference.mp3`；共享验收脚本总是 `$SKILL_ROOT/scripts/validate_audio_timeline.py`。不得把音色路径拼到 MODULE_ROOT。模块是普通资源，不单独安装，也没有自己的 agents 声明。
