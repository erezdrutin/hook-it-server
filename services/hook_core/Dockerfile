FROM python:3.13.3-slim
WORKDIR /app
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

ENV PYTHONUNBUFFERED=True
ENV PYTHONPATH=/app

COPY common/ common/
COPY config/ config/
COPY ruff.toml ruff.toml
COPY services/hook_core/ services/hook_core/

RUN uv pip install --system --no-cache -r services/hook_core/requirements.txt

# Fetch latest GWS SKU definitions (excluded via .dockerignore so we always get a fresh copy)
RUN python -c "import urllib.request; urllib.request.urlretrieve('https://raw.githubusercontent.com/GAM-team/GAM/main/src/gam/gamlib/glskus.py', 'common/async_gws_client/glskus.py')"

RUN ruff check .

EXPOSE 8080
CMD ["python", "-m", "services.hook_core.main"]
