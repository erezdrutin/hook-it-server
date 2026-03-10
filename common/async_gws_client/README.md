# async_gws_client

## GWS SKU definitions

SKU-to-product mappings come from `glskus.py`, sourced from the
[GAM repo](https://github.com/GAM-team/GAM/blob/main/src/gam/gamlib/glskus.py).

### Local development

Sync the file locally (run from the repo root):

```bash
curl -fsSL -o common/async_gws_client/glskus.py \
    https://raw.githubusercontent.com/GAM-team/GAM/main/src/gam/gamlib/glskus.py
```

### Docker builds

The Dockerfile runs the same curl at build time. The local copy is excluded via
`.dockerignore` so each build always gets a fresh version.
