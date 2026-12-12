#!/usr/bin/env bash
# Build and push the same teaching image to ECR for one App Runner deploy.
# Does not print HIP_API_KEY. Does not create a certificate or a second cloud.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if ! command -v aws >/dev/null 2>&1; then
  echo "aws CLI not found. Configure credentials, then re-run." >&2
  exit 1
fi
if ! command -v docker >/dev/null 2>&1; then
  echo "docker not found." >&2
  exit 1
fi

AWS_REGION="${AWS_REGION:-eu-west-2}"
AWS_ACCOUNT_ID="$(aws sts get-caller-identity --query Account --output text)"
ECR_REPO="${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com/healthcare-intel-platform"
IMAGE_TAG="$(git rev-parse --short HEAD 2>/dev/null || date +%Y%m%d%H%M)"

echo "Account=${AWS_ACCOUNT_ID} region=${AWS_REGION} tag=${IMAGE_TAG}"

aws ecr create-repository --repository-name healthcare-intel-platform >/dev/null 2>&1 || true
aws ecr get-login-password --region "$AWS_REGION" \
  | docker login --username AWS --password-stdin \
    "${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com"

docker build -t "healthcare-intel-platform:${IMAGE_TAG}" .
docker tag "healthcare-intel-platform:${IMAGE_TAG}" "${ECR_REPO}:${IMAGE_TAG}"
docker tag "healthcare-intel-platform:${IMAGE_TAG}" "${ECR_REPO}:latest"
docker push "${ECR_REPO}:${IMAGE_TAG}"
docker push "${ECR_REPO}:latest"

echo "Pushed ${ECR_REPO}:${IMAGE_TAG}"
echo "Next: create or update App Runner with health check /health on port 8000."
echo "Inject HIP_API_KEY from Secrets Manager. See docs/deploy/aws-once.md."
if [[ -z "${HIP_API_KEY:-}" ]]; then
  echo "HIP_API_KEY is unset in this shell (expected for the push step)."
  echo "Create the secret outside git before starting App Runner."
fi
