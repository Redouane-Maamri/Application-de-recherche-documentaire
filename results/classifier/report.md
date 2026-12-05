# Document classifier — evaluation report

- Trained: 2026-12-04T20:50:36+00:00 · selected model: **nomic-embed-text embeddings + Logistic Regression** (promoted)
- Data: 38 documents, 277 segments · academic: 8, administrative: 8, business: 6, legal: 8, technical: 8
- Evaluation: stratified group 5-fold x 3, grouped by document (no leakage)
- Uncertainty threshold: 0.459

## Model comparison (document-level, out-of-fold)

| Model | Macro-F1 | ± std | Accuracy |
|---|---|---|---|
| Baseline: class prior (no learning) | 0.09 | 0.00 | 0.17 |
| TF-IDF + Logistic Regression | 0.62 | 0.05 | 0.64 |
| TF-IDF + Complement Naive Bayes | 0.60 | 0.01 | 0.61 |
| TF-IDF + Linear SVM | 0.67 | 0.01 | 0.68 |
| nomic-embed-text embeddings + Logistic Regression **(selected)** | 0.75 | 0.02 | 0.76 |
| TF-IDF + neural network (NumPy, trained from scratch) | 0.67 | 0.01 | 0.68 |

## Per-class results (selected model)

| Class | Precision | Recall | F1 | Documents |
|---|---|---|---|---|
| academic | 0.71 | 0.83 | 0.77 | 6 |
| administrative | 0.64 | 1.00 | 0.78 | 7 |
| business | 0.80 | 0.80 | 0.80 | 5 |
| legal | 1.00 | 0.67 | 0.80 | 6 |
| technical | 1.00 | 0.50 | 0.67 | 6 |

## Confusion matrix (rows = true, columns = predicted)

| | academic | administrative | business | legal | technical |
|---|---|---|---|---|---|
| **academic** | 5 | 0 | 1 | 0 | 0 |
| **administrative** | 0 | 7 | 0 | 0 | 0 |
| **business** | 0 | 1 | 4 | 0 | 0 |
| **legal** | 0 | 2 | 0 | 4 | 0 |
| **technical** | 2 | 1 | 0 | 0 | 3 |

## Misclassified documents

- cnil_bpi_guide_rgpd_tpe_pme.pdf: true legal, predicted administrative (confidence 0.457)
- TD1 image.pdf: true academic, predicted business (confidence 0.423)
- 6 AI Engineering Projects You Should Build — Instagram Carousel.pdf: true technical, predicted academic (confidence 0.647)
- anssi_fondamentaux_sauvegarde.pdf: true technical, predicted administrative (confidence 0.316)
- us_public_law_104-191_hipaa.pdf: true legal, predicted administrative (confidence 0.474)
- irs_p583_starting_a_business.pdf: true business, predicted administrative (confidence 0.63)
- From Raw Data to AI-Ready Data — Instagram Carousel.pdf: true technical, predicted academic (confidence 0.692)

## Held-out test set (8 documents)

Macro-F1 1.00 · accuracy 1.00

## External check: independent sample corpus

| Document | True category | Predicted | Confidence | Correct |
|---|---|---|---|---|
| aquasense_manual_en.pdf | technical | technical | 0.74 | ✓ |
| ml_course_notes_fr.pdf | academic | academic | 0.572 | ✓ |
| nordatech_q3_2026_report_en.pdf | business | business | 0.891 | ✓ |
| politique_teletravail_fr.pdf | administrative | legal | 0.525 | ✗ |

## Limitations

- 6 AI Engineering Projects You Should Build — Instagram Carousel.pdf: source_url or license not documented
- From Raw Data to AI-Ready Data — Instagram Carousel.pdf: source_url or license not documented
- TD1 image.pdf: source_url or license not documented
- Polytechnique_Machine_Learning_Notes.pdf: source_url or license not documented
- UC_Merced_Machine_Learning_Notes.pdf: source_url or license not documented
- Sample_Business_Plan.pdf: source_url or license not documented
- Iowa_Business_Plan_Guide.pdf: source_url or license not documented
