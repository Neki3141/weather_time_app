# Small Debian + Python 3.12 (spec §10)
FROM python:3.12-slim

# Bring in uv, same version as on your laptop (0.9.28)
COPY --from=ghcr.io/astral-sh/uv:0.9.28 /uv /uvx /bin/

# Initialize the app directory 
WORKDIR /app

# Copy the lockfile and pyproject.toml so uv can install dependencies
COPY pyproject.toml uv.lock /app/

# Install dependencies (no dev, no project install)
RUN uv sync --locked --no-dev --no-install-project

# Copy the app code into the container
COPY app/ /app/app/

# Create a non-root user to run the app
RUN useradd --create-home --uid 1000 app
USER app

EXPOSE 8000


CMD ["uv", "run", "--no-sync", "fastapi", "run", "app/main.py", "--port", "8000"]