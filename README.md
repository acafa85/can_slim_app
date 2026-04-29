# Mango.io Institutional Terminal v3.0

Mango.io is a high-performance financial intelligence engine designed for professional investors. It leverages a dual-stack architecture (Next.js 15 & FastAPI) and a multi-model AI suite (Ollama/Gemma4 + Gemini/Claude fallback) to provide institutional-grade analysis in seconds.

## Core Features

- **Mango AI (Agentic Chat)**: A smart, context-aware chatbot that analyzes financial statements, historical data, and news using Ollama Gemma4. It can automatically fetch balance sheets for any recognized ticker.
- **CAN SLIM Scorer**: A quantitative + LLM hybrid engine that audits stocks against William O'Neil's legendary metrics.
- **Alpha Momentum Scanner**: Multi-factor quantitative engine for detecting explosive volatility and trend reversals.
- **Trader Pro Analysis**: Sophisticated technical modules including Ichimoku clouds, SMA backtesting, and institutional flow tracking.
- **Risk Lab**: Professional risk assessment using Sharpe/Sortino ratios, VaR, and Max Drawdown metrics.

## Tech Stack

- **Frontend**: Next.js 15, Tailwind CSS, Lucide Icons, Axios.
- **Backend**: FastAPI, Pydantic v2, Uvicorn.
- **Data Engine**: 100% Tiingo API (Fundamentals, EOD, News). Technical indicators computed locally.
- **AI Engine**: Local Ollama (Gemma4 default) or Google Gemini via `backend/api/services/ai_clients.py`.

## Getting Started

### Local Development

1. **Backend**:
   ```bash
   cd backend
   pip install -r requirements.txt
   uvicorn main:app --reload
   ```

2. **Frontend**:
   ```bash
   cd frontend
   npm install
   npm run dev
   ```

3. **Ollama**:
   Ensure Ollama is running and you have the `gemma4` (or preferred model) pulled:
   ```bash
   ollama pull gemma4
   ```

## Design Aesthetics

Mango.io follows a "Premium Onyx" design language:
- High-contrast dark modes with vibrant accents.
- Professional typography (Inter & JetBrains Mono).
- Glassmorphic components and smooth transitions.
- Institutional-grade data visualization.
