# Use the official Python image with Alpine for a smaller footprint
FROM python:3.12.11-alpine

# Set environment variables to avoid writing .pyc files and ensure stdout/stderr is unbuffered
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

ENV POETRY_VERSION=2.1.3
ENV PATH="/root/.local/bin:$PATH"

# Set the working directory inside the container
WORKDIR /code

# Install build dependencies
RUN apk add --no-cache curl build-base g++ grpc-dev

# Install poetry
RUN /bin/sh -c "curl -sSL https://install.python-poetry.org | python3 -"

COPY pyproject.toml poetry.lock ./

# Install project dependencies without root
RUN poetry install --no-root --no-interaction --no-ansi

# Copy the rest of the application code into the container
COPY . .

# Final install project dependencies with root
RUN poetry install --no-interaction --no-ansi

# Ensure main.py is executable
RUN chmod +x /code/server/main.py

# Command to run the FastAPI application using uvicorn
CMD ["poetry", "run", "uvicorn", "server.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]
