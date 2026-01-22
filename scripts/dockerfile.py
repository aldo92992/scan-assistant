dockerfile = """FROM registry.gitlab.com/golden-gd/servers-files/scan-assistant-base:{}-{}
WORKDIR /app
COPY ./secrets ./secrets
COPY ./config ./config
COPY ./src ./src
COPY ./main.py ./
EXPOSE 8020

RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev
    
CMD ["fastapi", "run", "main.py", "--port", "8020"]
"""
