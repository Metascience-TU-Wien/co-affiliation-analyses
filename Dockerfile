# Use official Python 3.12 slim image
FROM python:3.12-slim

# Set working directory
WORKDIR /app

# Set locale
ENV LANG=C.UTF-8
ENV LC_ALL=C.UTF-8
ENV PATH="/root/.local/bin:$PATH"

# Install system dependencies
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      curl \
      ca-certificates \
      build-essential \
      git \
      less \
 && rm -rf /var/lib/apt/lists/*

# Install Poetry
RUN curl -sSL https://install.python-poetry.org | python3 -

# Copy only pyproject.toml and lock file first for caching
COPY pyproject.toml poetry.lock /app/

# Copy package source code
COPY src /app/src

# Copy miscellaneous files
COPY README.md LICENSE mypy.ini /app/

# Create mount points
RUN mkdir -p /app/config /app/data

# Install dependencies with Poetry AND install your package so scripts work
# Use pip editable install for PEP 621 scripts
RUN --mount=type=cache,id=pypoetrycache,target=/root/.cache/pypoetry \
    poetry config virtualenvs.create false \
 && poetry install --no-interaction --no-ansi \
 && pip install -e .

# Default command can be overridden
CMD ["--help"]
