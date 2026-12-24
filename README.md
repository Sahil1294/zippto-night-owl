# Zippto Night Owl

Should a 10-minute grocery app keep delivering from midnight to 4 AM?

**Live dashboard:** https://zippto-night-owl-6z6oummrftpgdzrftexy6f.streamlit.app

**Answer:** not as it is. End free night delivery, keep Bengaluru, trial Mumbai, pause Hyderabad and Gurugram.

| Deliverable | File |
|---|---|
| Report (M1-M7, bonus) | [report/REPORT.pdf](report/REPORT.pdf) |
| CFO memo | [report/CFO_MEMO.pdf](report/CFO_MEMO.pdf) |
| 12 answers with queries | [report/ANSWERS.md](report/ANSWERS.md) |
| Cleaning and question SQL | [sql/](sql/) |
| Experiment, scenarios, bonus, checks | [src/](src/) |

## Run it
Put the dataset files in `data/raw/`, then:

```
pip install -r requirements.txt -r requirements-analysis.txt
python src/build.py
python src/experiment.py
python src/scenarios.py
python src/bonus.py
python src/verify.py
streamlit run app.py
```

The dashboard alone needs only the files already in `data/processed/`.
