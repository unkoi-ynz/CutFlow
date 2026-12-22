# 本地执行协议 · cutflow/1

Python 3.9+，系统 PATH 里需有带 libass、libx264、AAC、alimiter 的 FFmpeg 与 ffprobe，建议 7.x。中文字体优先 Noto Sans CJK SC、Microsoft YaHei、PingFang SC。使用当前用户权限。以下从 cutflow 技能目录运行，Windows 可用 py -3。实际项目用绝对路径。
```sh
python3 scripts/cut.py doctor
python3 scripts/cut.py demo "/path/empty-test"
python3 scripts/cut.py init "/path/project"
python3 scripts/cut.py check "/path/project/plan.json"
python3 scripts/cut.py preview "/path/project/plan.json"
python3 scripts/cut.py compare "/path/old.mp4" "/path/new.mp4" 2 "/path/check02.png"
python3 scripts/cut.py export "/path/project/plan.json"
python3 scripts/cut.py qa "/path/film.mp4"
```
demo 会生成三秒合成音、画面和预览。init 只建目录和占位计划。若已有 HTML 导出的计划，直接放工程根目录，无需 init。相对路径从计划所在目录解析。历史版本复做时将历史 JSON 复制回根目录并换名。可直接在 demo 上运行 export。

```json
{
  "schema":"cutflow/1", "project":"操作演示", "profile":"tutorial", "aspect":"16:9",
  "voice":"audio/voice.wav", "music":"audio/bed.mp3", "srt":"audio/voice.srt",
  "sounds":[{"source":"audio/ok.wav","at":3.2,"gain":0.2}],
  "shots":[
    {"source":"assets/封面.png","duration":2,"title":"先看效果","size":96,"text":"先看效果","fx":"fade"},
    {"source":"assets/操作.mp4","in":1.5,"duration":4,"text":"点击右侧的导出","fx":"zoom","x":0.84,"y":0.46,"note":"保留点击后反馈"}
  ]
}
```
- 有效画幅 16:9、9:16、1:1，短边 1080，预览短边 540。所有时间为秒，每镜至少 0.1 秒，时长建议按 0.1 秒增减。最多 120 镜、600 秒。图片入点必须为 0。视频按 in 取片，素材不足会阻止出片。画幅不合时补边；需要重新构图时先制作裁切副本。视频默认静音，voice 可直接指向含完整口播的 MP4。音轨与总长允许 0.1 秒误差，空值输出静音主轨。音乐循环，以原振幅 10% 混入，音效各自指定触发时间与增益，最多 32 个。主混音带限幅，仍需试听。测试提示音只验证通路。
- text 作为整镜字幕。全局 srt 非空时用 UTF-8 纯文本、标准毫秒时间、无重叠的 SRT 完全替代 text。建议按意群拆成一至两行，手机预览检查换行。font 可指定系统字体族。title 为顶部短标题，size 为基准字号 40–180，fx 取 cut、fade 或 zoom。zoom 约前 55% 时间推近 25% 后停住，x、y 为归一化锚点。note、project、profile、brief、workflow 仅给人和 Agent 使用，光标跟踪、复杂动效、转录与配音须由 Agent 用有权限的工具完成。
- 每次校验文件、轨道、时长、字幕、空间。preview 或 delivery 下的版本目录含 film.mp4、captions.srt、plan.json、report.json。报告包含 SHA-256、缓存命中、总帧数、解码验证和音画差。qa 检查 H.264 / AAC、30fps、像素格式、音画差与完整解码，不能判断字幕语义、错字或听感。工程计划与素材一起备份。缓存按输入内容与渲染参数复用，换字体文件或发现坏缓存时将 cache 改名隔离后再预览。中断后重跑同一命令，不并行写同一项目。每秒 4/10 MiB 加 128 MiB 是预览/导出的粗略空间预留，高复杂素材按实测放大。
- 遇到可变帧率或尾帧不足，先在临时目录转 CFR 30 并复查口型。中文方框先核实字体与 libass。缺文件、卡顿、黑屏先定位镜头，保留错误信息。任何源文件变动后重新校验。不要将不可信脚本、远程协议或播放列表作为素材。
