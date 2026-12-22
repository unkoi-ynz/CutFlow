# CutFlow 3.0 · 本地优先的视频自动成片工具包

把一个文件夹里的录屏、图片和口播丢进去，按「口播 / 精华 / 顺序拼接」三种片型自动剪出一支成片：切片、拼接、烧字幕、混音、质检全部在本机 FFmpeg 完成，素材不出本机。

**在线演示** · [打开剪辑工作台](https://unkoi-ynz.github.io/CutFlow/CutFlow.html) ｜ **项目介绍页** · [GitHub Pages](https://unkoi-ynz.github.io/CutFlow/) ｜ **实测样片** · [sample/delivery](sample/delivery/607ab0f38670b5f9/film.mp4)

| 能力 | 说明 |
| --- | --- |
| 三种自动成片片型 | 口播去长静音、精华取每段高光、顺序拼接保留完整段落；尾数对齐 30fps，输出 H.264 + AAC |
| 本地引擎 | `skills/cutflow/scripts/cut.py` 负责切片、拼接、烧字幕、混音与质检，原片只读，计划与字幕自动备份 |
| 单文件工作台 | `CutFlow.html` 自包含前端，可双击直接做规划、改镜头、导出工程 JSON |
| 本机助手 | `bridge.py` 在浏览器与本地渲染链路之间搭桥，仅在启动时选定的目录内处理相对路径 |
| Agent 可复用 | 四个技能包（引擎 / 教程 / 动效 / 作品展示）+ 协议文档，Agent 装上即可按约定调度引擎 |
| 连接外部 AI | 内置 29 个兼容端点与 9 个工具预设，密钥不写入工程与 localStorage |
| 边界 | 单项目 ≤ 120 镜、≤ 600 秒；不自动转录字幕；原素材清晰度不会凭空提升 |

技术栈：Python 3.9+ · FFmpeg 7.x（libx264 / libass / AAC）· 原生 HTML/CSS/JS · `cutflow/1` JSON 工程格式 · Windows / macOS / Linux。

---

## 使用说明

1. 解压完整文件夹。Windows 双击 Start-Windows.cmd，macOS 打开 Start.command，Linux 运行 sh Start.command。首次联网补齐缺项并安装四个技能。已有依赖不会重新安装。选择素材文件夹，或将素材放进 Inbox 后取消选目录。已有 assets 子目录时只读该目录。
2. 浏览器点「自动成片」，选择口播、精华或拼接，点「一键成片」。独立打开 HTML 只能做规划或连接外部接口。无选目录窗口时可使用 Inbox 或指定目录启动。素材按文件名数字顺序排列，图片 3 秒，原声按切点保留。竖拍优先用竖版，其他画幅补边。计划、剪后原声、字幕与原片一起备份。原片只读。
3. 视频旁可放同名 UTF-8 SRT。缺字幕不会自动转录。可选音乐放根目录 music.mp3。口播模式去除较长静音，极低音量语句可能误判。精华模式从每段中间偏前取最多六秒，不做语义选片。顺序拼接保留完整段落，尾数向下取整到 0.1 秒。输出为 H.264/AAC 30fps，短边 1080，原素材清晰度不会凭空提升。单项目 120 镜和 600 秒以内。
4. 可从「连接」选择 29 个兼容端点预设和 9 个工具预设，另含原有连接方式。providers.json 列出内置地址快照，修改地址和模型请在面板内进行。示例模型会退役，控制台当前可用 ID 为准。国内外区域的密钥和域名可能不同。豆包等需要账户提供的模型或接入点 ID。Dify 工作流接收 task，聊天应用接收 query。Flowise 接收 question。n8n、Make、Zapier 接收通用任务 JSON。群机器人直发文本，需使用无需额外签名的自有地址。测试同样可能触发实际动作。没有密钥时仍可离线剪辑。
5. 运行环境通过 Windows winget、macOS Homebrew 或 Linux apt/dnf 补齐，可能触发系统确认。安装器不绕过权限。没有包管理器、无法联网、系统 Python 太旧或 FFmpeg 缺少编码器时，按终端提示安装依赖。macOS 缺 Homebrew 时先从 brew.sh 安装，首次启动如被系统限制可在终端运行 sh Start.command。Windows 缺 winget 时更新微软应用安装程序。建议将项目放在可写目录。首次启动后重开已有 Agent。共享目录与检测到的客户端目录只在当前用户生效，其他客户端可导入 CutFlow-Agent.md。终端里使用 --check 只检测补齐并安装技能，不打开浏览器。

## 计划编辑与高级用法

- **只做计划或连接 Agent**　打开 CutFlow.html。选择片型，点击镜头修改，顶部「交给 Agent」可以复制、下载 JSON 或连接 API。「•••」可以导入工程、导出 SRT、粘贴回复、切换上次编辑版本或开启点按音效。默认演示时间线是无声的节奏示意。切换画幅影响本地输出，示意图仍为横向布局。
- **本机制作或需要跨域中转**　解压完整版。Windows 双击 Start-Windows.cmd。macOS 打开 Start.command。Linux 在目录中运行 python3 bridge.py。选择素材项目根目录，取消选择会使用 Inbox 目录。浏览器会打开本机地址。依次选「自动成片 → 读取目录计划 → 检查素材 → 生成预览 → 导出成片」。没有 plan.json 时可先在网页中填入所有素材路径。助手只在启动时选定的目录内处理相对路径。关闭启动窗口即停止服务。渲染中请保留启动窗口。
- **单独安装技能包**　独立技能包包含四个技能、脚本、协议、安装器和基础测试。完整包另含网页、本机助手及可复做的样片工程。只读文本的客户端可使用 CutFlow-Agent.md。

## 第一次启动
安装 Python 3.9+。直接打开 HTML 编辑无需 Python。剪辑还需要 PATH 中有 ffmpeg、ffprobe，FFmpeg 含 libx264、libass、AAC、alimiter，建议 7.x。请准备系统中文字体。先用「自动成片 → 环境检查」。系统无 tkinter 时默认进入 Inbox 目录，也可指定项目。Windows 将下面的 python3 换成 py -3。
```sh
python3 bridge.py --project "/path/to/project"
```
- 项目示例为 sample/plan.json、sample/audio、sample/assets。输出分为 preview 和 delivery，保留 film.mp4、captions.srt、plan.json 和 report.json。短片上限 600 秒、120 镜，时长对齐 30fps。视频默认静音，若有完整口播，请把该视频也填入旁白。导出前独立检查字幕、声音、口型和小屏效果。
- 同一浏览器、来源和片型只保留一份草稿。独立文件与助手网址、不同端口、不同浏览器的草稿互不共享。切换前先保存 JSON 并妥善备份，导入后再继续。避免多标签页同时修改。缓存只保留可重算片段，读取前核对文件摘要。工程根目录的原始计划不会被渲染覆盖。完整的文件协议见 skills/cutflow/references/engine.md。
- 网页继续使用 cutflow/1 工程格式，兼容旧版计划。在旧网页「交给 Agent」下载 plan.json 后，在新版「••• → 导入工程 JSON」打开。

## 自行连接外部工具
1. 点「连接 → 运行自检」，检查模拟回复与修改对比。自检不访问第三方。使用真实服务时选择协议，填写完整 POST 地址、模型 ID、需要的密钥。密钥不会保存在工程或 localStorage。不要把密钥粘进任务文本或 URL。只在可信设备、可信端点使用受限密钥。
2. 真实的「测试连接」会发出短请求，可能计费或触发接收端流程。Webhook 先处理 test 分支。服务商密钥建议在自有网关使用，默认优先用本机助手转发。直连需服务开放浏览器跨域。遇到 Origin、预检或证书错误请保留安全设置，改用助手或文件交接。
3. 「交给 Agent → 连接 Agent 或 Webhook → 查看发送内容」检查并删去敏感文字，确认后发出。传输文本中可能含文件名、台词和项目描述。接口不附带原始素材和完整工程。纯文本回包可阅读下载，合法 changes 提案先显示差异，用户点击后才应用，之后可在「•••」切回。
4. 协议、错误处理和 n8n / Make 接法见 skills/cutflow/references/connect.md。AI 服务和 Webhook 都需要对方已开通可用接口。若只使用聊天客户端，复制任务再粘回 JSON 即可。OpenFilm 与第三方动效系统为可选外部工具，本包不提供其原生工程生成。

## 复用四个 Skill
- Windows 双击 Install-Windows.cmd，macOS 打开 Install.command，Linux 运行 python3 install.py。系统不允许双击时从终端在解压目录执行脚本，无需管理员权限。默认写入 ~/.agents/skills 及已识别的客户端技能目录。可用 python3 install.py --dry-run 查看目标，或用 --target 指定技能目录。
- 安装器识别原版 v1 的文件摘要，升级时把旧版移到技能目录旁的 cutflow-backups 子目录。检测到未知修改时跳过该目标，不覆盖自定义内容。恢复时先移走对应的新版目录，再放回备份。重启所用 Agent。仍未识别时可明确说「阅读 ~/.agents/skills/cutflow/SKILL.md 和对应片型的说明，再执行本地三秒测试」。能否自动发现取决于客户端。
- python3 tests/smoke.py 验证基础引擎、损坏缓存修复与安装冲突。完整版的 python3 tests/connect.py 为附加测试，需要测试环境另有 Playwright 与 Chromium。模拟端点只在本机运行，不调用真实账号。

## 来源与边界
依据上传文件 47ece8322d8279a6bb2fb62a267274f0.mp4，约 152 秒。「视频拆解」含用户提供的参考帧。三种片型名称和教程切点来自画面，模板内容、程序、连接协议和测试均为补充实现。使用原片前请核实授权。只在可信的本地项目中启动助手，不将服务代理到公网。
