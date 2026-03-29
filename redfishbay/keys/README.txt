Google Cloud credentials (not committed to git)

1. Create a service account in Google Cloud Console and download its JSON key.
2. Save it as a .json file in this folder (e.g. google-service-account.json).
3. Set GOOGLE_SERVICE_ACCOUNT_JSON_FILE in your .env to that filename.

You can start from google-service-account.json.example: copy it to your real filename
and replace every placeholder with values from the downloaded key.
