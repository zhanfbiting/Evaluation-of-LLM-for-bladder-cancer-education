# Supplementary File 4. Analysis code and shared glossary

Place `analysis_code/` and `source_data/model_outputs/` beside Supplementary Tables S1–S4. The original model responses are read only from the three DOCX files in `source_data/model_outputs/`.

```bash
python -m pip install -r analysis_code/requirements.txt
python analysis_code/run_analysis.py
```

Inputs are Supplementary Tables S1–S3, original response DOCX files and `medical_glossary.txt`. The scripts read final scores and risk codes from Table S2 and AHP matrices from Table S3. They do not modify these inputs. Table S4 contains supplementary results.

Results are written to `analysis_results/`: one analysis workbook and the six figures. Set the environment variable `APJON_RESULTS_DIR` to choose another output directory. Generated results are not part of the submitted source package, and complete response text is never exported.

`run_analysis.compute_results()` returns the numerical analyses in memory. `guideline_concordance_analysis.analyze()` implements the paired guideline comparisons and agreement statistics. `sensitivity_analysis.analyze()` implements the weighting/threshold analyses.

The archive identifiers used internally to locate response headings are mapped to the paper's Q1–Q20 identifiers in Table S1. They do not specify the collection sequence.
