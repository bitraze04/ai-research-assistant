# Kubernetes

- `base/`: the API, web, documents disk and migration Job, shared by all environments
- `local/`: your own computer, with PostgreSQL in the cluster
- `aws/`: Amazon EKS Auto Mode with RDS. Not deployed yet; replace the `REPLACE_ME` values first

Run **one** API pod only: its indexing queue is in memory. Running more needs
shared file storage (S3) and a real queue (SQS) with a separate worker.

## Run locally

Turn on Kubernetes in Docker Desktop's settings, then use Git Bash from the
project folder:

```bash
docker build -t ai-research-api:v3 .
docker build -t ai-research-web:v3 frontend

kubectl config use-context docker-desktop
kubectl create namespace ai-research
kubectl -n ai-research create secret generic app-secrets \
  --from-literal=DATABASE_URL=postgresql+psycopg://postgres:password@db:5432/ai_research_assistant \
  --from-literal=SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(64))')" \
  --from-literal=LLM_API_KEY=your-key

kubectl apply -k k8s/local
kubectl -n ai-research wait --for=condition=complete job/migrate --timeout=180s
kubectl -n ai-research get pods
kubectl -n ai-research port-forward service/web 8080:8080   # http://localhost:8080
```

## Deploy a new version

Build both images with a **new tag** (`v4`, `v5`, ...) and put it in
`k8s/local/kustomization.yaml`. Reusing a tag keeps the old version running.
Then replace the finished migration Job:

```bash
kubectl -n ai-research delete job migrate --ignore-not-found
kubectl apply -k k8s/local
kubectl -n ai-research wait --for=condition=complete job/migrate --timeout=180s
kubectl -n ai-research rollout status deployment/api
```

Run the `port-forward` command again afterwards: it stops when the web pod is replaced.

Never commit secrets. `kubectl delete namespace ai-research` removes everything
locally, including uploaded documents and the database.
