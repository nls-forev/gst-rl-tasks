FROM public.ecr.aws/docker/library/python:3.13-slim-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends tmux && rm -rf /var/lib/apt/lists/*
COPY data /app/data
RUN mkdir -p /app/output
WORKDIR /app
