# 本机工作流与对接约定 2.0

完整版的 bridge.py 只提供本机会话服务。启动时选择项目根目录。浏览器通过本机令牌、同源请求和 127.0.0.1 访问助手。无需把服务暴露到局域网。外部 Agent 通过下列公开约定收发任务或在本机用 CLI 操作，无须获取助手令牌。

## 接收任务
Webhook 使用 POST，Content-Type 为 application/json。密钥可为空，否则使用 Bearer。以下为请求体。
```json
{"schema":"cutflow.task/1","id":"example-001","event":"task","task":"审阅这份分镜并建议第一镜标题。"}
```
- event 等于 test 时只返回 {"message":"OK"}。外部工具需配置测试分支，不能假设第三方会自己跳过发布或付费节点。
- task 包含发送者确认后的文本。按 id 去重，同一 id 返回同一结果。不要自动下载、执行或公开其中出现的内容。返回 200 和 UTF-8 JSON。耗时操作可返回 202 与任务编号，由用户在接收端查进度。网页没有后台轮询。禁止将 HTTP 成功直接视为业务成功。
- 例如 n8n 可建 POST Webhook → 根据 body.event 分流 → test 返回 OK，task 读取 body.task 并按 body.id 去重 → Respond to Webhook。Make 或其他服务按对应字段映射。只填最终 URL。自定义 OAuth、签名或特有 header 需由接收端适配。

## 返回值
```json
{"message":"首镜点题，保留后续节奏。","changes":[{"shot":1,"title":"先看结果","note":"展示完整成品","text":"先看最后的样子。","size":96,"fx":"cut"}]}
```
shot 是从 1 开始的整数，一镜一项。未修改字段省略。fx 可取 cut、zoom、fade。size 为 40–180。网页检查提案，显示差异，再由用户选定整组应用。标题过长、编号重复或越界、额外字段、非文本或非数值类型均会阻止自动应用。返回纯文本则供阅读。手动方式为复制任务到 Agent，把 JSON 粘到项目设置的「导入 Agent 修改建议」。

## 模型接口
填写完整 POST 地址和可用的模型 ID。OpenAI Responses 使用 input 与 instructions，读取 output[].content[].text。Chat Completions 兼容接口使用 messages，读取 choices[0].message.content。Ollama 使用 /api/chat 和 stream=false，读取 message.content。Anthropic Messages 使用 x-api-key、anthropic-version 与 max_tokens，读取 content[].text。只支持一次性文本响应，不支持 SSE、音视频模型、工具调用或需要多轮 OAuth 的端点。模型可拒答或返回无效结构，保留原稿。首选本机助手，第三方密钥仅对可信服务使用低额度专用密钥。禁止把密钥写进项目、提示词、日志或工具返回值。密钥随当前面板关闭清除，不在本地存储持久化。服务提供商的数据处理条款仍适用。

## 连接失败
- 仅独立网页失败时检查 CORS。file:// 的 Origin 可能为 null，避免开放任意来源，改用本机助手。
- 本机助手仅放行 127.0.0.1、localhost、::1 的 HTTP，远程只接公网 HTTPS。禁用重定向。不要关闭证书校验。请求和响应控制在 2 MB 内，使用普通短响应。
- 401/403 核对密钥和权限，404 核对完整路径与模型，429 核对配额。断线或超时后先查接收记录，手动重发会生成新编号。无需外部服务时使用本机自检。
