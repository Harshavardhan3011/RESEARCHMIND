# RESEARCHMIND frontend

React workspace for academic search, PDF uploads, paper comparison, and evidence-backed research reports. The routes are `/`, `/workspace`, `/explore`, `/library`, `/analysis`, `/comparison`, and `/insights`.

## Local development

Use Node 20.19+ or 22.12+. Run commands from `frontend/`.

```sh
npm ci
npm run dev
npm test
npm run build
```

Live mode is the default and expects the [shared API](../contracts/README.md) at `http://localhost:8000`. Set `VITE_API_BASE_URL` to change it. The API must allow requests from your frontend origin. Configure Vite values in `.env.local` or pass them to the shell before starting Vite. Model-provider credentials belong on the backend.

For an offline interface walkthrough, set `VITE_API_MODE=mock` and restart Vite. Open the workspace, select **Load sample study**, and proceed to **Start analysis**. The preview uses the shared synthetic fixtures. Fixture uploads demonstrate partial-success reporting and return metadata-only records because text extraction is a backend operation.

Open **Research insights** after analysis to see exact source quotes and PDF page numbers. Use **Print report** for the system print or PDF dialog. For deployment, configure the static host to serve `index.html` on frontend routes.
