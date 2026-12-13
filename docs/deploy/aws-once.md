# One AWS deploy (App Runner)

Same service image as local Docker. One cloud only. No custom domain and no certificate before this deploy exists.

**Limits.** Synthetic or public data only. Not a production agent, not a bank system, not the NHS system. Local JSONL traces under `HIP_TRACE_DIR` do not survive a task replacement.

## Ideas applied from Machine Learning in Production

| Idea | How it shows up here |
| --- | --- |
| Data check | `GET /health` returns **503** unless the four synthetic markdown files are present |
| Monitor | One measured latency figure for `GET /health` after the service is up (fill in below) |
| Failure | Missing `HIP_API_KEY` when set → HTTP 401 on gated routes; rollback = previous image tag or pause the service |

## Prerequisites

- AWS account and CLI credentials already configured (`aws sts get-caller-identity` works)
- Docker available locally
- A secret value for `HIP_API_KEY` that you generate yourself and **never** commit

## Secret outside the repository

```bash
# Generate locally; do not print into chat logs or commit.
export HIP_API_KEY="$(openssl rand -hex 24)"

aws secretsmanager create-secret \
  --name hip/api-key \
  --secret-string "$HIP_API_KEY"
```

The App Runner service receives `HIP_API_KEY` as an environment variable from that secret. `.env` stays gitignored. CI continues to scan for obvious key patterns.

## Build and push

```bash
export AWS_REGION="${AWS_REGION:-eu-west-2}"
export AWS_ACCOUNT_ID="$(aws sts get-caller-identity --query Account --output text)"
export ECR_REPO="${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com/healthcare-intel-platform"
export IMAGE_TAG="$(git rev-parse --short HEAD 2>/dev/null || date +%Y%m%d%H%M)"

aws ecr create-repository --repository-name healthcare-intel-platform 2>/dev/null || true
aws ecr get-login-password --region "$AWS_REGION" \
  | docker login --username AWS --password-stdin "${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com"

docker build -t "healthcare-intel-platform:${IMAGE_TAG}" .
docker tag "healthcare-intel-platform:${IMAGE_TAG}" "${ECR_REPO}:${IMAGE_TAG}"
docker tag "healthcare-intel-platform:${IMAGE_TAG}" "${ECR_REPO}:latest"
docker push "${ECR_REPO}:${IMAGE_TAG}"
docker push "${ECR_REPO}:latest"
```

Or use the helper script (same steps; does not print the secret):

```bash
bash scripts/deploy_aws_once.sh
```

## App Runner

Create a service that:

- Uses the ECR image above
- Listens on port **8000**
- Health check path **`/health`**
- Injects `HIP_API_KEY` from Secrets Manager
- Sets `HIP_EMBEDDER=hash`, `HIP_USE_QDRANT=0`, `HIP_RERANK=0`

Keep the smallest CPU/memory tier suitable for a teaching demo. Pause or delete the service after the demo so cost stays near zero.

## Verify

```bash
# Replace with the App Runner default URL.
export HIP_URL="https://xxxxx.eu-west-2.awsapprunner.com"
curl -sS -o /tmp/hip-health.json -w "%{http_code} time_total=%{time_total}\n" "$HIP_URL/health"
cat /tmp/hip-health.json
```

Expect HTTP 200, `"status":"ok"`, `"clinical_use":false`, and the four limit strings.

## Measured figures

| Metric | Value | Notes |
| --- | --- | --- |
| Latency (`GET /health`) | _fill after first live deploy_ | Record `time_total` from curl once |
| Cost note | App Runner smallest instance; pause/delete after demo | Roughly low single-digit USD/day if left running idle; treat as a demo charge, not a production budget |
| Rollback | Redeploy previous `${IMAGE_TAG}`, or pause/delete the App Runner service | Previous tag remains in ECR until you delete it |

## Rollback note

If the new revision fails health checks or behaves badly:

1. Point App Runner at the previous ECR image tag, **or**
2. Pause or delete the App Runner service.

Do not rotate secrets into the repository as part of recovery.

## Chosen / set aside / limit (session note)

- **Chose:** ECR + App Runner, hash embedder, in-memory vectors, Secrets Manager for `HIP_API_KEY`.
- **Set aside:** Kubernetes, GCP, custom domain, TLS certificate, durable trace storage, Qdrant in the cloud.
- **Limit:** One cloud, one service, teaching data only; not a claim of production agents in a bank or the NHS.
