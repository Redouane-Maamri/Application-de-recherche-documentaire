# Sample corpus

Synthetic, **fictional** documents written by the DocuMind AI team for demonstration
and evaluation. They contain no personal data and no third-party content, so they can be
versioned and shared freely.

| File | Language | Category | Pages | Content |
|---|---|---|---|---|
| `aquasense_manual_en.pdf` | English | technical | 4 | User manual of a fictional water-quality sensor |
| `ml_course_notes_fr.pdf` | French | academic | 4 | Fictional machine learning course notes |
| `nordatech_q3_2026_report_en.pdf` | English | business | 3 | Quarterly report of a fictional company |
| `politique_teletravail_fr.pdf` | French | administrative | 3 | Telework policy of a fictional company |

The PDFs are generated from the Markdown files in `source/` (one page per
`<!-- pagebreak -->`), so every fact used in the evaluation set has a known page:

```bash
python -m scripts.build_sample_corpus
```

The evaluation questions that reference these documents are in `data/eval/questions.jsonl`.
