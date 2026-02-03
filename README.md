# InnoFranceSpeakerDetect

基于 Kimi-Audio 的单人说话人声纹信息检测服务。输入一段只包含单一说话人的音频片段，输出说话人 JSON 配置（`design_text` + `design_instruct`）。

## 功能
- CLI 调用
- FastAPI 服务 + Web 页面
- MCP Server（stdio / SSE）

## 安装
```bash
cd InnoFranceSpeakerDetect
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

配置模型路径：
```bash
cp env.example .env
# 编辑 .env
```

## CLI 使用
```bash
python3 -m app.cli /path/to/speaker.wav -o speaker.json
```

## 服务启动
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8012
```
访问 `http://localhost:8012` 使用 Web UI。

Web UI 也支持填写音频链接（`.wav` / `.mp3`）。

## MCP Server
stdio 模式：
```bash
python3 -m app.mcp_server --transport stdio
```

SSE 模式：
```bash
python3 -m app.mcp_server --transport sse --host 127.0.0.1 --port 8013
```

工具：
- `detect_speaker(audio_path, output_path=None, model_path=None)`
- `detect_speaker_from_url(audio_url, output_path=None, model_path=None)`

## 输出说明
输出是 JSON 数组，示例：
```json
[
  {
    "design_text": "主持人，负责引导对话。",
    "design_instruct": "女性，30岁左右，语速适中，音色清亮，表达亲和。"
  }
]
```
