# DeepSeek LLM 增强层配置

当前实现使用一个 DeepSeek/OpenAI-compatible 模型，复用为三个逻辑 LLM agent：

1. `Clinical Parser Agent`：病例复核和关键事实摘要。
2. `Graph Query Planner Agent`：把病例事实转成图谱检索 query 和扩展检索词。
3. `Evidence Fusion Critic Agent`：基于 PubMed 与说明书/指南证据进行重排、融合解释和安全边界审查。

## `.env` 设置

推荐把配置写在项目根目录的 `.env` 中。`.gitignore` 已忽略 `.env`，避免 API key 被提交。

```env
DEEPSEEK_API_KEY=你的key
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-v4-pro
LLM_ENABLED=1
LLM_TEMPERATURE=0.1
LLM_TIMEOUT_SECONDS=45
LLM_MAX_TOKENS=1800
```

然后直接启动：

```powershell
streamlit run 18_streamlit_app.py --server.port 8502
```

当前固定推荐模型：

- `deepseek-v4-pro`：能力更强，适合最终展示或复杂病例。

临时关闭 LLM：

```env
LLM_ENABLED=0
```

## 汇报表述

建议表述为：

> 本系统使用一个 DeepSeek LLM，通过三套 prompt 组织成三个逻辑 agent：病例解析 agent、图谱 query 规划 agent、证据融合与安全审查 agent。事实依据仍然来自 PubMed 图谱和说明书/指南图谱。

不建议表述为“用了三个不同的大模型”，除非实际配置了三个不同模型。
