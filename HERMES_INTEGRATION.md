# Integration Guide: Vector + Hermes Agent

This guide explains how to convert your Anki Vector robot into a smarter AI companion by integrating `wire-pod` with [Nous Research's Hermes Agent](https://github.com/nousresearch/hermes-agent).

## Overview

`wire-pod` serves as Vector's hardware interface (Voice, Animations, Camera), while `Hermes Agent` provides advanced reasoning, memory, and a custom personality.

The integration works by running a "Bridge Adapter" that makes Hermes Agent look like an OpenAI-compatible API to `wire-pod`.

## Prerequisites

1.  **wire-pod** installed and running on a server (Raspberry Pi, Linux PC, or Docker).
2.  **Vector Robot** configured to talk to your `wire-pod` instance.
3.  **Python 3.10+** installed on the server that will run Hermes Agent.

## Step 1: Install Hermes Agent

Clone the Hermes Agent repository and install its dependencies:

```bash
git clone https://github.com/nousresearch/hermes-agent.git
cd hermes-agent
./setup-hermes.sh
```

Ensure you have your LLM API keys (e.g., OpenAI, OpenRouter, or Anthropic) configured in your environment or via `hermes setup`.

## Step 2: Setup the Hermes-Vector Bridge

Copy the `hermes_vector_bridge.py` and `vector_soul.md` files from this project into the `hermes-agent` root directory.

Install the bridge dependencies:
```bash
pip install fastapi uvicorn pydantic httpx
```

Run the bridge:
```bash
python hermes_vector_bridge.py
```
The bridge will start listening on `http://0.0.0.0:8000`.

## Step 3: Configure wire-pod

1.  Open the `wire-pod` web interface (usually `http://<your-ip>:8080`).
2.  Navigate to **Knowledge Graph**.
3.  Enable Knowledge Graph if it's disabled.
4.  Configure the following settings:
    *   **Provider**: `Custom`
    *   **Endpoint**: `http://<server-ip>:8000/v1`
    *   **Model**: `hermes`
    *   **API Key**: `any-value`
    *   **Enable Commands**: `Checked` (Required for animations)
5.  Click **Save**.

## Step 4: Talk to Vector

Wake your robot and ask a question:
> "Hey Vector, I have a question... Who are you?"

Vector should now respond with the personality defined in `vector_soul.md` and use animations like `thinking` or `happy`.

## Customization

You can edit `vector_soul.md` to change Vector's personality, add more rules, or define new examples. Hermes Agent will automatically pick up these changes when it handles a new request.
