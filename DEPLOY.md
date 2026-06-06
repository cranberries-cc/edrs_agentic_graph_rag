# 部署到 Streamlit Community Cloud

主应用：`20_streamlit_app.py`（学术版展示）。线上只演示「患者A / demo」两个固定病例，读本地预计算结果，**线上不放任何 API key**——零 key 泄露、零额度消耗，仍展示真实 LLM 增强效果。

## 第一步：本地预计算（用你的 key，一次性）

线上不放 key，所以先在本地用真 key 把两个病例的 LLM 结果算好、存成预计算 json：

1. 确认项目根 `.env` 里 `DEEPSEEK_API_KEY` 是有效 key，且 `LLM_ENABLED=1`。
2. 运行（会真实调用 DeepSeek API，消耗少量额度）：
   ```powershell
   & 'D:\Anaconda3\python.exe' precompute_results.py
   ```
   它会写 `18_streamlit_patientA_result.json` 与 `18_streamlit_demo_result.json`，并打印 `llm_active=True`。
3. 验证：
   ```powershell
   & 'D:\Anaconda3\python.exe' 20_streamlit_smoke_test.py   # 期望 smoke_ok
   & 'D:\Anaconda3\python.exe' -m streamlit run 20_streamlit_app.py --server.port 8504   # 本地看一眼，应显示「LLM 已启用」
   ```

## 第二步：推到 GitHub（private 私有仓库）

```powershell
git init
git add .
git commit -m "deploy: ESRD 透析前 Agentic Graph RAG 学术版"
git branch -M main
# 先在 GitHub 网页新建一个 private 空仓库，拿到地址后：
git remote add origin https://github.com/<你的用户名>/<repo名>.git
git push -u origin main
```
`.env` 与 `.streamlit/secrets.toml` 已被 `.gitignore` 忽略，不会上传；`.env.example` 是占位模板，会上传，没有真实 key。

## 第三步：Streamlit Community Cloud 部署

1. 登录 https://share.streamlit.io ，用 GitHub 账号授权（private repo 需要授权访问）。
2. **New app** → 选你的 repo、branch `main`、**Main file path 填 `20_streamlit_app.py`**。
3. **Advanced settings → Python version 选 `3.12`**（`networkx>=3.5` 要求 3.11+；3.12 各包最稳）。
4. **Secrets 留空**（本方案线上不需要任何 key）。
5. **Deploy**。部署完访问 `<app-url>/_stcore/health` 应返回 `ok`。

## 线上行为

- 线上没有 key → `resolve_result` 读预计算 json（已含 LLM 增强）→ 显示「LLM 已启用」+ LLM 内容，但不实时调 API，零额度消耗。
- 只演示患者A / demo；自定义粘贴入口已移除。
- 依赖 `requirements.txt`：streamlit / pandas / plotly / networkx。

## 更新 LLM 结果

改了 prompt / 模型后，重跑 `precompute_results.py` 重新生成 json，再 `git add -A && git commit && git push`，Cloud 会自动重新部署。

## 备注：仓库体积

整个仓库约 40 MB，大头是 `04_*~08_*` 等建图中间产物，**线上运行用不到**（线上只读 `09_curated_*`、`13_pdf_*` 图谱和预计算 json）。private 仓库全传最省心、不会漏依赖；若想瘦身，可在 `.gitignore` 里排除 `04_*`～`08_*` 等中间产物后再提交。
