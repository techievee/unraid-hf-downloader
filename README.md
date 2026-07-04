# Hugging Face Model Downloader for Unraid

A Docker-based web application for searching, downloading, and managing Hugging Face models — designed for Unraid.

## Features

- 🔍 **Search** — Search Hugging Face models by name, tags, pipeline type
- ⬇️ **Download** — Download models to a mounted directory with progress tracking
- 📋 **Queue** — Concurrent downloads with configurable limits
- ⏰ **Schedule** — Scheduled downloads via cron expressions
- 📁 **File Browser** — Browse downloaded model files
- 🔐 **Auth** — Support for gated models via Hugging Face token

## Quick Start

```bash
docker compose up -d
```

Then navigate to `http://localhost:5555`.

## Unraid Setup

1. Go to **Docker** → **Add Container**
2. Import the template: `unraid-template.xml`
3. Configure:
   - **MODEL_PATH** → `/mnt/user/models` (where models are stored)
   - **APP_DATA** → `/mnt/user/appdata/hf-downloader`
   - **HF_TOKEN** → (optional) Your Hugging Face token for gated models
4. Start the container and access at `http://<unraid-ip>:5555`

## Building Locally

```bash
docker build -t hf-downloader .
docker run -p 5555:5555 -v ./models:/models -v ./config:/config hf-downloader
```

## Publishing to Community Applications

1. Push the Docker image to Docker Hub:
   ```bash
   docker tag hf-downloader <your-username>/hf-downloader:latest
   docker push <your-username>/hf-downloader:latest
   ```
2. Update `unraid-template.xml` with your Docker Hub username in `<Repository>`
3. Fork [Squidly271/Community.Apps](https://github.com/Squidly271/Community.Apps)
4. Add the XML template to `plugins/dockerMan/templates/`
5. Add a 250×250 logo to `plugins/dockerMan/images/`
6. Submit a PR

## Environment Variables

| Variable | Default | Description |
|---|---|---|
| `HF_TOKEN` | (empty) | Hugging Face API token |
| `MAX_CONCURRENT` | 2 | Max parallel downloads |
| `MAX_WORKERS` | 8 | HF download threads per model |
| `WEB_PORT` | 5555 | Web UI port |
| `PUID` | 99 | User ID |
| `PGID` | 100 | Group ID |

## License

MIT