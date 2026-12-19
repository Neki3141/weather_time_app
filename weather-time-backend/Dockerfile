# Small Debian + Python 3.12 (spec §10)
FROM python:3.12-slim

# Bring in uv, same version as on your laptop (0.9.28)
COPY --from=ghcr.io/astral-sh/uv:0.9.28 /uv /uvx /bin/

# TODO 1: make /app the working folder inside the image (hint: WORKDIR)
WORKDIR /app

# TODO 2: copy ONLY pyproject.toml and uv.lock into /app
COPY pyproject.toml uv.lock /app/

# TODO 3: install the locked dependencies, without dev tools (pytest, respx)
#   hint: RUN uv sync --locked --no-dev --no-install-project
#   question for yourself: what does --locked protect you from?
RUN uv sync --locked --no-dev --no-install-project

# TODO 4: now copy the app/ folder
COPY app/ /app/app/

# TODO 5: document the port the server uses (hint: EXPOSE)
EXPOSE 8000

# TODO 6: the start command from spec §10, in JSON-array form: CMD ["...", "..."]
#   hint: start with "uv", "run", "--no-sync", then the fastapi command
#   (--no-sync = "don't try to install anything at startup, it's already done")
CMD ["uv", "run", "--no-sync", "fastapi", "run", "app/main.py", "--port", "8000"]