# Production image: build the static app with Node, serve it with nginx.
# nginx also forwards /api and /health to the backend, so the browser sees a
# single origin (no CORS) exactly as in development.

# ---- build ----
FROM node:22-alpine AS build
WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund

COPY . .
# Typed API contracts (src/lib/api/schema.d.ts) are committed, so the build
# doesn't need Python. Regenerate them with `npm run api:generate` after
# backend schema changes.
RUN npm run build

# ---- serve ----
FROM nginx:1.27-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html

EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s CMD wget -qO- http://127.0.0.1:8080/healthz || exit 1
