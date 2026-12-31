<div align="center">

# 🎌 Hybrid Anime Recommender System

**Enter a user ID and get ten anime picks, based on viewers with similar taste and the shows related to their favourites.**

![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![TensorFlow](https://img.shields.io/badge/TensorFlow-FF6F00?logo=tensorflow&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-000000?logo=flask&logoColor=white)
![DVC](https://img.shields.io/badge/DVC-13ADC7?logo=dvc&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white)
![Kubernetes](https://img.shields.io/badge/Kubernetes-326CE5?logo=kubernetes&logoColor=white)
![Jenkins](https://img.shields.io/badge/Jenkins-D24939?logo=jenkins&logoColor=white)

[Example](#-example) · [How it works](#-how-it-works) · [Quick start](#-quick-start) · [Project structure](#-project-structure) · [Deployment](#-deployment) · [Troubleshooting](#-troubleshooting)

</div>

---

A neural network learns a 128-number "taste vector" for every user and every anime from millions of ratings. A small Flask app uses those vectors to make recommendations. The repo also covers the path to production: data versioning with DVC, experiment tracking with Comet ML, and a Jenkins pipeline that deploys to Google Kubernetes Engine.

| Ratings loaded | Ratings after filtering | Users | Anime | Model parameters |
|:---:|:---:|:---:|:---:|:---:|
| 5,000,000 | 3,246,641 | 4,203 | 17,149 | 2,733,062 |

<sub>Figures from the run saved in <a href="notebook/anime.ipynb">notebook/anime.ipynb</a>. The training pipeline now also removes unrated entries, so its totals will be lower.</sub>

## 🍿 Example

What does user `11880` get?

<details>
<summary><b>▶ Reveal the recommendations</b></summary>

<br>

| # | Anime |
|:---:|---|
| 1 | Attack on Titan Season 2 |
| 2 | Angel Beats! |
| 3 | anohana: The Flower We Saw That Day |
| 4 | Attack on Titan |
| 5 | The Devil is a Part-Timer! |
| 6 | Code Geass: Lelouch of the Rebellion R2 |
| 7 | Aldnoah.Zero |
| 8 | Demon Slayer: Kimetsu no Yaiba |
| 9 | Soul Eater |
| 10 | Beyond the Boundary |

This is the notebook's saved output, from before unrated entries were removed. Retraining will change the list, and this user may no longer have enough ratings to be included.

</details>

## 🧠 How it works

```mermaid
flowchart TD
    A([User ID]) --> B[Find the 10 most similar users]
    B --> C[Collect their top-rated anime]
    C --> D[Remove the user's own favourites]
    D --> E[Keep the 10 most common titles]
    E --> F[Find 10 similar anime for each title]
    E -- "+0.5 each" --> G[Add up the scores]
    F -- "+0.5 per appearance" --> G
    G --> H([Top 10 recommendations])
```

Click a step for the details:

<details>
<summary><b>1. Preparing the data</b></summary>

<br>

[`src/data_processing.py`](src/data_processing.py)

- Removes entries with a rating of 0, which means "not rated".
- Keeps only users with at least 400 actual ratings.
- Scales ratings from 1–10 to 0–1.
- Maps user and anime IDs to consecutive indexes for the embedding layers.
- Shuffles the data and holds out 1,000 ratings for validation.

</details>

<details>
<summary><b>2. Training the model</b></summary>

<br>

[`src/base_model.py`](src/base_model.py) · [`src/model_training.py`](src/model_training.py)

```mermaid
flowchart LR
    U[User] --> UE[Embedding, 128]
    A[Anime] --> AE[Embedding, 128]
    UE --> D[Normalized dot product]
    AE --> D
    D --> N[Dense, 1] --> B[Batch norm] --> S[Sigmoid] --> R([Predicted rating, 0–1])
```

It trains with Adam and binary cross-entropy for up to 20 epochs, in batches of 10,000. Training stops early after 3 epochs without improvement in validation loss, and the best weights are kept. The normalized embeddings are then saved for the app to use.

</details>

<details>
<summary><b>3. Finding similar users and anime</b></summary>

<br>

[`utils/helpers.py`](utils/helpers.py)

The embeddings have unit length, so a dot product gives their cosine similarity. A user's "favourites" are the anime they rated at or above their own 75th percentile.

</details>

<details>
<summary><b>4. Combining the scores</b></summary>

<br>

[`pipeline/prediction_pipeline.py`](pipeline/prediction_pipeline.py)

Each title from similar users scores `0.5`. A title also scores `0.5` every time it appears in a similar-anime list, so one that turns up repeatedly rises to the top. You can change the balance:

```python
from pipeline.prediction_pipeline import hybrid_recommendation

hybrid_recommendation(11880, user_weight=0.7, content_weight=0.3)
```

The code calls the second part "content" recommendation, but its similarity comes from rating patterns. Genres and synopses don't affect the ranking.

</details>

## 🚀 Quick start

**You'll need** Git, a Python version [supported by TensorFlow](https://www.tensorflow.org/install/pip) (the notebook used 3.12), and optionally a [Comet ML](https://www.comet.com/) account to track training.

### 1. Install

```bash
git clone https://github.com/swasti-jain19/Hybrid_Anime_Recommender_System.git
cd Hybrid_Anime_Recommender_System
python -m venv venv
```

Activate the environment with `venv\Scripts\activate` on Windows or `source venv/bin/activate` on macOS and Linux, then run:

```bash
pip install -e .
```

### 2. Get the data

The data and trained model aren't stored in Git. Choose one route:

<details>
<summary><b>Option A: I have access to the project's DVC storage</b> (no training needed)</summary>

<br>

Sign in to Google Cloud, then pull everything:

```bash
gcloud auth application-default login
dvc pull
```

This fetches the raw data, processed data and trained weights. **Skip to step 4.**

> If you downloaded the project as a ZIP, run `git init` first, because DVC expects a Git repository.

</details>

<details>
<summary><b>Option B: I don't have access</b> (use the public dataset and train)</summary>

<br>

1. Download the [Anime Recommendation Database 2020](https://www.kaggle.com/datasets/hernan4444/anime-recommendation-database-2020) from Kaggle, which has files with the same names.
2. Put `anime.csv`, `anime_with_synopsis.csv` and `animelist.csv` in `artifacts/raw/`.
3. Cut the very large ratings file down to the 5 million rows this project uses:

```bash
python -c "import pandas as pd; p='artifacts/raw/animelist.csv'; df=pd.read_csv(p, nrows=5000000); df.to_csv(p, index=False)"
```

</details>

<details>
<summary><b>Option C: I have the CSVs in my own Google Cloud bucket</b></summary>

<br>

Set `bucket_name` in [`config/config.yaml`](config/config.yaml), sign in with `gcloud auth application-default login`, then run:

```bash
python src/data_ingestion.py
```

</details>

### 3. Train

<details>
<summary><b>Optional: track training in Comet ML</b></summary>

<br>

Set these environment variables before training. Without an API key, training still works but isn't tracked.

| Variable | Default |
|---|---|
| `COMET_API_KEY` | None (tracking off) |
| `COMET_WORKSPACE` | Your default workspace |
| `COMET_PROJECT_NAME` | `hybrid_anime_recommendation_system` |

```bash
export COMET_API_KEY="your-key"     # macOS, Linux or Git Bash
$env:COMET_API_KEY = "your-key"     # Windows PowerShell
```

Never commit your key.

</details>


```bash
python pipeline/training_pipeline.py
```

This processes the data, trains the model and saves the results in `artifacts/`.

### 4. Run the app

```bash
python application.py
```

Open **http://localhost:5000** and enter a user ID. The next section shows how to find one.

For local development, set `FLASK_DEBUG=1` to turn on debug mode. The app then only accepts connections from your own computer.

<details>
<summary><b>Which user IDs can I use?</b></summary>

<br>

Only users with at least 400 actual ratings. To list a few:

```bash
python -c "import joblib; print(list(joblib.load('artifacts/processed/user2user_encoded.pkl'))[:20])"
```

</details>

## 📁 Project structure

<details>
<summary><b>Show the file tree</b></summary>

```text
├── application.py               Flask web app
├── config/
│   ├── config.yaml              Bucket and model settings
│   └── paths_config.py          File locations
├── src/
│   ├── data_ingestion.py        Download CSVs from Google Cloud Storage
│   ├── data_processing.py       Filter, scale, encode and split
│   ├── base_model.py            Model architecture
│   ├── model_training.py        Training and Comet ML logging
│   ├── logger.py                Daily log files in logs/
│   └── custom_exception.py      Errors with file and line details
├── pipeline/
│   ├── training_pipeline.py     Process data, then train
│   └── prediction_pipeline.py   Hybrid recommendation logic
├── utils/
│   ├── common_functions.py      YAML reader
│   └── helpers.py               Similarity and lookup functions
├── templates/, static/          Web page and styles
├── notebook/anime.ipynb         Original exploration
├── artifacts/                   DVC-tracked data and models
├── custom_jenkins/Dockerfile    Jenkins image with Docker
├── Dockerfile                   App image
├── Jenkinsfile                  CI/CD pipeline
└── deployment.yaml              Kubernetes deployment and service
```

</details>

## 🚢 Deployment

```mermaid
flowchart LR
    A[GitHub] --> B[Jenkins]
    B --> C[Install packages]
    C --> D[DVC pull]
    D --> E[Build image and train]
    E --> F[Push to GCR]
    F --> G[Deploy to GKE]
```

<details>
<summary><b>Run with Docker</b></summary>

<br>

The model is trained **while the image builds**, so first put the raw CSVs in `artifacts/raw/` ([step 2](#2-get-the-data)).

```bash
docker build -t anime-recommender .
docker run -p 5000:5000 anime-recommender
```

To track training in Comet ML, set `COMET_API_KEY` and pass it as a build secret, which isn't stored in the image:

```bash
docker build --secret id=comet_api_key,env=COMET_API_KEY -t anime-recommender .
```

</details>

<details>
<summary><b>Set up the Jenkins pipeline</b></summary>

<br>

Add these Jenkins credentials:

| ID | Purpose |
|---|---|
| `github-token` | Clone the repository |
| `gcp-key` | Google Cloud service account key file, for DVC, GCR and GKE |

The Jenkins machine also needs Python, Docker, the `gcloud` CLI, `kubectl` and the GKE auth plugin. The image in [`custom_jenkins/`](custom_jenkins/Dockerfile) only adds Docker.

Training in the pipeline isn't tracked in Comet ML by default. To track it, store your key as a Jenkins credential and add the `--secret` option shown above to the `docker build` command.

To use your own Google Cloud project, change the project ID, cluster name and region in the [`Jenkinsfile`](Jenkinsfile), and the image path in [`deployment.yaml`](deployment.yaml). The Kubernetes service exposes the app on port 80.

</details>

> [!WARNING]
> Debug mode is off by default, but `application.py` still uses Flask's development server. Use a production server such as Gunicorn before exposing the app publicly.

## 🔧 Troubleshooting

<details>
<summary><b>The app says my user was not found, or that something went wrong</b></summary>

<br>

- **User not found:** the ID isn't in the trained data. Try one from the [list command above](#4-run-the-app).
- **Something went wrong:** the full error is in today's file in `logs/`. Missing files in `artifacts/` are a common cause.

</details>

<details>
<summary><b><code>ModuleNotFoundError: No module named 'src'</code> (or <code>config</code>, <code>utils</code>)</b></summary>

<br>

Activate the virtual environment and run `pip install -e .` from the project root.

</details>

<details>
<summary><b><code>FileNotFoundError</code> for something in <code>artifacts/</code></b></summary>

<br>

Run commands from the project root, and make sure you've completed [step 2](#2-get-the-data), plus [step 3](#3-train) if you're training it yourself.

</details>

<details>
<summary><b>pip can't find a TensorFlow version to install</b></summary>

<br>

Your Python version is probably too new for TensorFlow. Recreate the virtual environment with a [supported version](https://www.tensorflow.org/install/pip).

</details>

## ⚠️ Known limitations

- **Existing users only.** New users need ratings in the dataset and a retrained model.
- **Already-watched anime can appear.** Only a user's favourites are filtered out, and only in the similar-users step.
- **Requests can be slow,** because the CSV files are reloaded many times for each recommendation.

---

<div align="center">

Created by **Swasti Jain**

</div>
