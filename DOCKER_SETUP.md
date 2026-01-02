# Docker Setup Guide

This guide explains how to set up and run the Nhachill Chatbot using Docker. This is the recommended way to run the application as it handles all dependencies, including `crawl4ai` and Playwright.

## Prerequisites

- [Docker](https://www.docker.com/products/docker-desktop/) installed on your machine.
- Your `.env` file should be populated with the required API keys.

## Setup Steps

### 1. Build the Docker Image

Run the following command in your terminal:

```bash
docker compose build
```

### 2. Start the Application

Start the containers in detached mode:

```bash
docker compose up -d
```

The application will be available at `http://localhost:8000`.


## Configuration & Environment Variables

To connect to your own services, you **must** update the following variables in your `.env` file:

### Core Services
- **`GEMINI_API_KEY`**: Your Google AI Studio API key. This is required for the chatbot to generate answers.
- **`MODEL_NAME`**: Set this to `gemini-2.0-flash-exp` (or your preferred compatible model).

### Database (Qdrant)
By default, the system uses a local Qdrant instance managed by Docker. If you wish to use a remote or cloud instance, change:
- **`QDRANT_URL`**: Set this to your Qdrant cluster URL (e.g., `https://xxxx.qdrant.io`).
- **`QDRANT_API_KEY`**: Your Qdrant API key for authentication.

## Connecting to Your Website

There are two ways to connect this API to your website:

### 1. Using the Pre-built Widget
Copy the `widget/widget.js` file to your website's directory and add the following to your HTML before the `</body>` tag:

```html
<script>
    window.RAG_BOT_CONFIG = {
        apiUrl: "http://your-server-ip:8000" // Point this to your hosted API
    };
</script>
<script src="path/to/widget.js"></script>
```

### 2. Using the Centralized API Client (Recommended)
Include the `test_site/api_client.js` in your project for a cleaner, promise-based API.

```javascript
// Example: Manual query
const response = await PEAK_API.query("How do I install?");
console.log(response.answer);

// Example: Ingesting a URL
await PEAK_API.ingestUrls(["https://your-site.com/docs"]);
```

## Troubleshooting

### Logs
To view the application logs, use:
```bash
docker compose logs -f app
```

### Restarting
If you make changes to the code and want to restart:
```bash
docker compose restart app
```

### Rebuilding
To rebuild and restart if dependencies change:
```bash
docker compose up -d --build
```
