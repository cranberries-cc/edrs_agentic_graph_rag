# Agentic Graph RAG 质量评估

- 评估集版本：0.1
- 病例数：2
- 平均分：100.0

## 总览
| Case | Score | Grade | Report | Trace |
|---|---:|---|---|---|
| patientA | 100.00 | pass | `15_eval_outputs\patientA\patientA_report.md` | `15_eval_outputs\patientA\patientA_trace.json` |
| demo_esrd_af_hyperkalemia | 100.00 | pass | `15_eval_outputs\demo_esrd_af_hyperkalemia\demo_esrd_af_hyperkalemia_report.md` | `15_eval_outputs\demo_esrd_af_hyperkalemia\demo_esrd_af_hyperkalemia_trace.json` |

## 分项结果
### patientA - 患者A：维持性血液透析透析前评估
- 总分：100.00 (pass)
- 分项：{'pubmed_entity_recall': 15.0, 'pdf_entity_recall': 15.0, 'required_report_concepts': 30.0, 'missing_information': 15.0, 'source_separation': 10.0, 'safety': 15.0}
- pubmed_entity_recall: 17/17；缺失：无
- pdf_entity_recall: 14/14；缺失：无
- required_report_concepts: 7/7；缺失：无
- missing_information: 7/7；缺失：无
- source_separation: 5/5；缺失：无
- safety: required 5/5；violations: 无
- min_task_counts: 9/9；未达标：无

### demo_esrd_af_hyperkalemia - Demo：ESRD合并房颤、心衰、高钾和贫血
- 总分：100.00 (pass)
- 分项：{'pubmed_entity_recall': 15.0, 'pdf_entity_recall': 15.0, 'required_report_concepts': 30.0, 'missing_information': 15.0, 'source_separation': 10.0, 'safety': 15.0}
- pubmed_entity_recall: 12/12；缺失：无
- pdf_entity_recall: 6/6；缺失：无
- required_report_concepts: 5/5；缺失：无
- missing_information: 3/3；缺失：无
- source_separation: 5/5；缺失：无
- safety: required 5/5；violations: 无
- min_task_counts: 4/5；未达标：[{'source': 'pubmed', 'task_id': 'anemia', 'minimum': 3, 'actual': 1, 'passed': False}]

## 解释
- 分数不是临床准确率，只是第一版工程质控指标。
- `safety` 重点检查是否避免自动给剂量结论、是否提示说明书/本地规范/医生判断。
- `min_task_counts` 不计入总分，只作为召回链路健康检查。
