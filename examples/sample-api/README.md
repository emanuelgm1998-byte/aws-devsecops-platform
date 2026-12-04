# Reference service

The API exposes GET / and GET /health on port 8080. It uses only the Python standard library. Launch with `python examples/sample-api/src/app.py` for an application check, or build the pinned Linux x86-64 image with `docker build --platform linux/amd64 -t platform-reference:test examples/sample-api`.

The reference Dockerfile uses the public Chainguard Python image pinned by digest for Linux x86-64. The entrypoint and ECS health probe use the base image's /usr/bin/python.

The service is a functional integration target. It has no business data, authentication or persistence. Keep it private or replace it with an application appropriate for your environment.
