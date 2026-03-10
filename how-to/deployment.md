# Deploy new revisions

Run the blocks below one service at a time. All commands are from the repo root.

---

## wedigg_core

### Mac ARM (Mx)

```bash
docker buildx build --platform linux/amd64 -t wedigg-core -f services/wedigg_core/Dockerfile .
docker tag wedigg-core us-central1-docker.pkg.dev/wedigg-dep-378008/wedigg-dep/wedigg-core
docker push us-central1-docker.pkg.dev/wedigg-dep-378008/wedigg-dep/wedigg-core
```

---

## hook_core

### Mac ARM (Mx)

```bash
docker buildx build --platform linux/amd64 -t hook-core -f services/hook_core/Dockerfile .
docker tag hook-core us-central1-docker.pkg.dev/wedigg-dep-378008/wedigg-dep/hook-core
docker push us-central1-docker.pkg.dev/wedigg-dep-378008/wedigg-dep/hook-core
```

---

# API Keys

The service is protected with a simple `X-API-HEADER` validation. API keys are compared to those
defined in `.env` under `VALID_API_KEYS`, as a JSON-serializable list of strings.
Example: `["key1", "key2", "key3"]`.

To generate a new key:

```python
import secrets

print(secrets.token_urlsafe(16))
```

# Local testing

To test a built image locally, if the service needs GCP auth (e.g. BigQuery),
mount your application default credentials:

```bash
docker run --rm \
  --env-file .env \
  -v ~/.config/gcloud/application_default_credentials.json:/app/gcloud-creds.json \
  -e GOOGLE_APPLICATION_CREDENTIALS=/app/gcloud-creds.json \
  -p 8080:8080 \
  wedigg-core
```

On GCP this isn't needed — the metadata server handles auth automatically.

# Notes

Make sure that you have a top level `gws_reseller_secret.json` file with appropriate credentials in order for
the Google WorkSpace License integration to work.
For more info - checkout permissions provisioned
via https://console.cloud.google.com/apis/credentials?authuser=1&project=iconic-post-404415
