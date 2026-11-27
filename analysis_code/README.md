# Analysis code

Install the packages listed in `requirements.txt`.

`run_analysis.py` performs mDISCERN, readability, risk-theme and weighted-risk
analyses using the supplied data. `sensitivity_analysis.py` evaluates alternative
weights and thresholds. Input locations in `config.py` are package-relative;
there are no machine-specific absolute paths.

`guideline_concordance_analysis.py` provides `analyze(scores)`, accepting a pandas
DataFrame with the columns in S2, worksheet `S3_GC_scores`. It returns response
scores, product/question summaries, Friedman tests, paired comparisons, ICC
confidence intervals and kappa as DataFrames. It does not modify source files. `nursing_summary` accepts the score, question-map,
risk-label and risk-weight DataFrames and returns the nursing-group summaries.

The clinical-content subtotal ranges from 0 to 8. The full composite adds the
0–2 evidence source/timeliness score. Paired product comparisons use the same
20 question IDs and Bonferroni adjustment across the three pairs.

Readability uses complete original responses and one shared glossary. Character
counts exclude punctuation, symbols and whitespace. Sentence counting excludes
numeric decimal points and numbered-list markers; terminology coverage uses
longest non-overlapping matches.
