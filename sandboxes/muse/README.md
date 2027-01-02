# Muse sandbox

Use Python 3.12. The HTTP adapter uses the standard library. The local model also requires NumPy and CPU PyTorch. The dependency pins are for Linux x86-64 with the PyTorch CPU wheel index.

- Run `python catalog.py` to query the public Vercel catalog without credentials or inference charges. A listing does not verify model access.
- Run `python auto_check.py` to run isolated tests and generate eight synthetic sequences using the bundled toy transformer. The exit status covers offline checks only.
- Run `python run.py --output new-receipt.json` in a separate copy to retrain. This replaces the checkpoint in the output directory. Keep the matching receipt with it as receipt.json for verification.

Live text inference is opt-in. The adapter requires an authorized Gateway credential in the runtime environment and explicit approval of a metered call. Never commit credentials. It sends a single arithmetic question with a 64-token reply cap and checks the answer, model and request ID. It does not retry or follow redirects.

HTTP classifications use the IANA HTTP Status Code Registry snapshot in status.csv.
