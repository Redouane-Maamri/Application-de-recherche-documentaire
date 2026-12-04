# Document classifier — evaluation report

- Trained: 2026-12-04T19:19:01+00:00 · selected model: **nomic-embed-text embeddings + Logistic Regression** (promoted)
- Data: 7 documents, 32 segments · academic: 3, business: 2, technical: 2
- Evaluation: leave-one-document-out, grouped by document (no leakage)
- Uncertainty threshold: 0.383

## Model comparison (document-level, out-of-fold)

| Model | Macro-F1 | ± std | Accuracy |
|---|---|---|---|
| Baseline: class prior (no learning) | 0.20 | 0.00 | 0.43 |
| TF-IDF + Logistic Regression | 0.72 | 0.00 | 0.71 |
| TF-IDF + Complement Naive Bayes | 0.49 | 0.00 | 0.57 |
| TF-IDF + Linear SVM | 0.72 | 0.00 | 0.71 |
| nomic-embed-text embeddings + Logistic Regression **(selected)** | 0.84 | 0.00 | 0.86 |
| TF-IDF + neural network (NumPy, trained from scratch) | 0.84 | 0.00 | 0.86 |

## Per-class results (selected model)

| Class | Precision | Recall | F1 | Documents |
|---|---|---|---|---|
| academic | 0.75 | 1.00 | 0.86 | 3 |
| business | 1.00 | 1.00 | 1.00 | 2 |
| technical | 1.00 | 0.50 | 0.67 | 2 |

## Confusion matrix (rows = true, columns = predicted)

| | academic | business | technical |
|---|---|---|---|
| **academic** | 3 | 0 | 0 |
| **business** | 0 | 2 | 0 |
| **technical** | 1 | 0 | 1 |

## Misclassified documents

- 6 AI Engineering Projects You Should Build — Instagram Carousel.pdf: true technical, predicted academic (confidence 0.35)

## External check: independent sample corpus

| Document | True category | Predicted | Confidence | Correct |
|---|---|---|---|---|
| aquasense_manual_en.pdf | technical | uncertain | 0.34 | ✗ |
| ml_course_notes_fr.pdf | academic | academic | 0.397 | ✓ |
| nordatech_q3_2026_report_en.pdf | business | uncertain | 0.38 | ✗ |
| politique_teletravail_fr.pdf | administrative (not a trained class → expect uncertain) | uncertain | 0.346 | ✓ |

## Limitations

- Only 7 documents: no held-out test set; scores have a high variance and must not be read as real-world performance.
- 6 AI Engineering Projects You Should Build — Instagram Carousel.pdf: source_url or license not documented
- From Raw Data to AI-Ready Data — Instagram Carousel.pdf: source_url or license not documented
- TD1 image.pdf: source_url or license not documented
- Polytechnique_Machine_Learning_Notes.pdf: source_url or license not documented
- UC_Merced_Machine_Learning_Notes.pdf: source_url or license not documented
- Sample_Business_Plan.pdf: source_url or license not documented
- Iowa_Business_Plan_Guide.pdf: source_url or license not documented
