# cronics♣︎ AI backend (educational chart study)

This backend matches the Android app's current request format:
- `POST /` accepts `market`, `timeframe`, `image_base64`, `mime_type`,
  `learning_history`, and `purpose`.
- Returns `assessment`, `summary`, and `confidence`.
- `GET /health` checks whether the service is running.

## Important
- This is an educational chart-image explanation service only. It does not provide
  buy/sell instructions, price targets, or automated trading.
- Learning history is supplied as context for consistency checks. It does not train
  or fine-tune the AI model.
- The API key is stored as a server environment variable, never in the Android app.
- API usage can cost money. Have a parent/guardian manage any account, billing,
  and secret API credentials. Do not share an API key in chat or commit it to GitHub.
- This starter endpoint does not yet authenticate individual app users. Before
  public use, add an app-to-server access token and per-user rate limits to prevent
  strangers from using your endpoint and creating API charges.
- Do not use chart explanations as financial advice or as a basis for real-money trades.

## Deploy from GitHub using Render
1. Upload these files to the root of your GitHub repository `cronics-ai-backend`.
2. In Render, create a new **Blueprint** and connect that GitHub repository.
3. Render reads `render.yaml`. When prompted, add `OPENAI_API_KEY` as a secret
   environment variable. A parent/guardian should handle the provider account and key.
4. Deploy. Render will assign an HTTPS address such as
   `https://cronics-ai-backend.onrender.com` (your actual name may differ).
5. Test `https://YOUR-ACTUAL-HOST/health` in your phone browser. It should return
   `{"ok":true,"service":"cronics-ai-backend"}`.
6. In the app's Settings, enter the exact deployed HTTPS base URL, without `/health`.

## Local run (optional)
Python 3.11+:
```bash
pip install -r requirements.txt
export OPENAI_API_KEY="your-key"  # never commit this value
uvicorn main:app --reload
```
