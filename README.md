 <div align="center">

<img src="https://images.unsplash.com/photo-1761912149936-8f662fc2a13e?auto=format&fit=crop&fm=jpg&q=85&w=1600" width="100%" alt="Omni Hub AI — Futuristic AI Network"/>

# 🇻🇳 OMNI HUB AI

### One Gateway. A World of AI.

**The power of artificial intelligence, unified.**

Proudly developed in Vietnam 🇻🇳

[🌐 Website](https://omni-hub-api.vercel.app/) · [🧠 Explore Models](https://omni-hub-api.vercel.app/v1/models) · [⚡ API Endpoint](https://omni-hub-api.vercel.app/v1)

![Status](https://img.shields.io/badge/Status-Online-brightgreen?style=for-the-badge)
![API](https://img.shields.io/badge/API-OpenAI--Compatible-blue?style=for-the-badge)
![Access](https://img.shields.io/badge/Access-Zero--Key-purple?style=for-the-badge)
![Made in Vietnam](https://img.shields.io/badge/Made%20in-Vietnam-red?style=for-the-badge)

</div>

---

# 🚀 Welcome to Omni Hub AI

**What if the world of AI could fit behind one API?**

Meet **Omni Hub AI** — a unified AI API gateway designed to bring multiple artificial intelligence models and capabilities together in one place.

No complicated integrations. No need to manage multiple API endpoints. Just one gateway connecting you to a world of AI possibilities.

Whether you're a developer building the next generation of applications, a creator exploring generative AI, or an enthusiast experimenting with different models, Omni Hub AI gives you a simple place to start.

## ✨ A World of AI. One Gateway.

| Feature | Description |
|---|---|
| 💬 AI Chat | Conversational AI through supported models |
| 🎨 Image Generation | Create images using supported image models |
| 🧠 Model Catalog | 2,126 model entries reported by the public API |
| 🔌 OpenAI Compatibility | Familiar API structure for developers |
| 🔑 Zero-Key Access | No API key or account required for supported public endpoints |
| 🆓 Free Access | Free access to supported models, subject to upstream limits |
| 🌍 Unified API | One base URL for multiple AI capabilities |

---

# 💬 AI Chat — Give Your Ideas a Voice

Build intelligent applications, AI assistants, chatbots, and conversational experiences.

Use supported models through a familiar Chat Completions interface.

**Endpoint**

`POST /v1/chat/completions`

```javascript
const response = await fetch(
  "https://omni-hub-api.vercel.app/v1/chat/completions",
  {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify({
      model: "YOUR_MODEL_ID",
      messages: [
        {
          role: "user",
          content: "Hello, Omni Hub AI!"
        }
      ],
      stream: false
    })
  }
);

const data = await response.json();
console.log(data);
```

# 🎨 AI Image Generation — Imagine It. Create It.

Turn words into visuals.

Explore supported image-generation models, including FLUX-family models, for creative experiments, digital artwork, and visual applications.

**Endpoint**

`POST /v1/images/generations`

```javascript
const response = await fetch(
  "https://omni-hub-api.vercel.app/v1/images/generations",
  {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify({
      model: "image/flux",
      prompt: "A futuristic Vietnamese city at sunset, cinematic lighting",
      size: "1024x1024"
    })
  }
);

const data = await response.json();
console.log(data);
```

---

# 🧠 Explore the Model Universe

Discover available models dynamically.

**Model listing endpoint**

`GET https://omni-hub-api.vercel.app/v1/models`

The public endpoint currently reports **2,126 model entries**.

### Featured FLUX Models

- `@cf/black-forest-labs/flux-1-schnell`
- `@cf/black-forest-labs/flux-2-dev`
- `@cf/black-forest-labs/flux-2-klein-4b`
- `@cf/black-forest-labs/flux-2-klein-9b`
- `@cf/deepgram/flux`
- `airforce/flux-1.1-pro`
- `airforce/flux.1-kontext-pro`
- `chatannotator/flux`
- `image/Flux.1-Schnell fp8 (Compact)`
- `image/flux`
- `image/flux-3d`
- `image/flux-anime`
- `image/flux-realism`
- `g4f-space/AnyProvider:flux`
- `g4f/AnyProvider:flux`
- `llm7/flux-2-pro`
- `vexa/flux`

This is a featured selection, not the complete catalog. Always check `/v1/models` for the current list.

---

# 🔌 Built for Developers

Omni Hub AI uses an OpenAI-compatible API interface for supported endpoints.

**Base URL**

```text
https://omni-hub-api.vercel.app/v1
```

You can integrate it into applications that support compatible chat-completion APIs.

### JavaScript SDK Example

```javascript
import OpenAI from "openai";

const client = new OpenAI({
  baseURL: "https://omni-hub-api.vercel.app/v1",
  apiKey: "not-needed",
  dangerouslyAllowBrowser: true
});

const completion = await client.chat.completions.create({
  model: "YOUR_MODEL_ID",
  messages: [
    {
      role: "user",
      content: "Explore the possibilities of AI."
    }
  ]
});

console.log(completion.choices[0].message.content);
```

---

# 🇻🇳 Made in Vietnam. Built for the World.

Omni Hub AI is a Vietnamese-developed AI API project with a global vision.

We believe artificial intelligence should be easier to explore, easier to integrate, and more accessible to developers everywhere.

Created with ambition in Vietnam, Omni Hub AI aims to connect people with the possibilities of modern AI.

**From Vietnam to the world.**

---

# 🌟 What Can You Build?

- 🤖 AI chat applications
- 💬 Virtual assistants
- 🎨 AI image generators
- 🧪 AI experimentation platforms
- 🌐 AI-powered websites
- 🛠️ Developer tools and prototypes
- 📚 Educational AI applications

---

# ⚠️ Availability & Usage

Omni Hub AI connects to upstream model services. Availability, performance, and usage limits may vary depending on the model and upstream infrastructure.

- Free access does not mean unlimited usage.
- Some models may become temporarily unavailable.
- Model IDs and availability may change.
- Check the public model endpoint for the latest catalog.

---

<div align="center">

# OMNI HUB AI

### Intelligence Without Borders.

**One Gateway. More Models. More Possibilities.**

🇻🇳 **PROUDLY MADE IN VIETNAM**

[🌐 Visit Omni Hub AI](https://omni-hub-api.vercel.app/)

[🧠 Browse Models](https://omni-hub-api.vercel.app/v1/models)

*Explore. Create. Innovate.*

</div>
