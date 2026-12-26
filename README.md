# Zippto Night Owl analysis

Should night delivery (00:00-04:00 IST) continue?

| File | What it does |
| --- | --- |
| 01_clean.sql | Cleans orders and builds `orders_clean` |
| 02_answers.sql | Answers the 12 business questions |
| run_all.py | Runs both, plus experiment tables |
| experiment.py | Balance checks, effects, weekly intervals |
| scenario.py | City estimate with the night fee restored |
| app.py | Streamlit dashboard |

Run: `pip install -r requirements.txt`, then `python run_all.py` or `streamlit run app.py`.
