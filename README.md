# Zippto Night Owl: are late-night orders making or losing money?

Night orders lose Rs 21.52 each; day orders earn Rs 97.17.

**Live dashboard:** https://zippto-night-owl-nhwio6q8tenqun2keah6o9.streamlit.app

**Start here:** [report.md](report.md)

| File | Contents |
|---|---|
| `report.md` | Full report: M1 to M7 and bonus |
| `zippto_night_owl.ipynb` | Cleaning, pandas queries, margin, experiment and bonus code |
| `answer_table.md`, `answers.csv` | The 12 answers |
| `experiment_effects.csv`, `experiment_weekly.csv`, `novelty.png` | Experiment results |
| `scenarios.csv` | Scenarios used in the CFO memo |
| `M6_cfo_memo.md`, `M7_ai_judgment.md` | Memo and AI note |
| `app.py`, `requirements.txt` | Streamlit dashboard |

## Run it
The dataset is not included.

**Notebook:** unzip the dataset into a `data/` folder next to it, then
`pip install pandas numpy scipy matplotlib jupyter` and run all cells.

**Dashboard:** `pip install -r requirements.txt`, then `streamlit run app.py`. Without a `data/` folder it downloads the official dataset zip.
