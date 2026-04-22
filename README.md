# Password Crack Simulator — Flask App

Educational brute-force & dictionary attack visualizer.

## Setup

```bash
pip install -r requirements.txt
python app.py
```

Then open http://localhost:5000 in your browser.

## Features

- **Real-time analysis** — entropy, keyspace, strength rating, crack time across 4 attacker profiles
- **Brute-force simulator** — live SSE stream showing guess attempts and progress bar
- **Dictionary attack** — paste any custom wordlist, checks against target password
- **Custom attack rate** — override default GPU rate with your own guesses/sec

## API Routes

| Method | Route | Description |
|--------|-------|-------------|
| GET  | `/` | Main UI |
| POST | `/api/analyze` | Returns entropy/strength/crack times |
| GET  | `/api/bruteforce/stream` | SSE stream of brute-force simulation |
| POST | `/api/wordlist` | Dictionary attack result + log |

## Project Structure

```
crack_sim/
├── app.py              # Flask backend + all math models
├── requirements.txt
├── templates/
│   └── index.html      # Full single-page UI
└── README.md
```

For educational and security research purposes only.
