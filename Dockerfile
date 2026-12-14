FROM node:22-bookworm-slim AS frontend
WORKDIR /src
COPY frontend/package*.json ./frontend/
RUN npm --prefix frontend ci
COPY frontend ./frontend
COPY contracts ./contracts
ARG RESEARCHMIND_PUBLIC_DEMO=0
ENV VITE_API_BASE_URL=/
RUN if [ "$RESEARCHMIND_PUBLIC_DEMO" = "1" ]; then \
      VITE_API_MODE=mock npm --prefix frontend run build; \
    else \
      VITE_API_MODE=live npm --prefix frontend run build; \
    fi

FROM python:3.12-slim-bookworm
WORKDIR /app/backend
COPY backend/requirements.txt .
ARG RESEARCHMIND_PUBLIC_DEMO=0
RUN if [ "$RESEARCHMIND_PUBLIC_DEMO" = "1" ]; then \
      grep -v '^sentence-transformers' requirements.txt > /tmp/demo-requirements.txt && \
      pip install --no-cache-dir -r /tmp/demo-requirements.txt; \
    else \
      pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu "torch>=2.5,<3" && \
      pip install --no-cache-dir -r requirements.txt; \
    fi
COPY backend .
COPY --from=frontend /src/frontend/dist /app/frontend/dist
RUN useradd --create-home --system app
USER app
ENV DATABASE_URL=sqlite:////tmp/researchmind.db PYTHONUNBUFFERED=1 \
    RESEARCHMIND_PUBLIC_DEMO=${RESEARCHMIND_PUBLIC_DEMO}
EXPOSE 10000
CMD ["sh", "-c", "exec uvicorn app.hosted:app --host 0.0.0.0 --port \"${PORT:-10000}\""]
