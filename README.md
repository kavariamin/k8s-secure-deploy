# k8s-secure-deploy

A small Python API, deployed to Kubernetes **the secure way**: a hardened container, a Helm chart that passes the *restricted* Pod Security Standard, default-deny networking, and a CI/CD pipeline that tests, scans and smoke-deploys every change before it ships to GHCR.

![CI/CD](https://github.com/kavariamin/k8s-secure-deploy/actions/workflows/ci.yml/badge.svg) ![k8s](https://img.shields.io/badge/kubernetes-helm-326CE5?logo=kubernetes&logoColor=white) ![trivy](https://img.shields.io/badge/scanned%20with-Trivy-1904DA)

## Pipeline

```mermaid
flowchart LR
    A[push / PR] --> T[pytest]
    A --> M[helm lint<br/>kubeconform<br/>Trivy config scan]
    T --> B[docker build]
    M --> B
    B --> S[Trivy image scan<br/>fail on HIGH/CRITICAL]
    S --> K[kind cluster<br/>helm install + smoke test]
    K -->|main only| P[push to GHCR]
```

## Security controls

| Layer | Control | Where |
|---|---|---|
| **Image** | Multi-stage build, no compilers in runtime image | `Dockerfile` |
| | Runs as unprivileged UID 10001, `nologin` shell | `Dockerfile` |
| | Vulnerability scan blocks HIGH/CRITICAL with available fixes | CI `image` job |
| **Pod** | `runAsNonRoot`, `readOnlyRootFilesystem`, `allowPrivilegeEscalation: false` | `deployment.yaml` |
| | All Linux capabilities dropped, `seccompProfile: RuntimeDefault` | `deployment.yaml` |
| | CPU/memory requests **and** limits (no noisy-neighbour DoS) | `values.yaml` |
| **Namespace** | Pod Security Admission `enforce: restricted` | `namespace.yaml` |
| **Identity** | Dedicated ServiceAccount, **no API token mounted**, no RBAC Role needed | `serviceaccount.yaml` |
| **Network** | NetworkPolicy default-deny: ingress only from the ingress controller, egress only DNS | `networkpolicy.yaml` |
| | Ingress forces TLS and rate-limits to 20 req/s per client | `ingress.yaml` |
| **App** | Strict input validation (Pydantic), security headers, server banner removed, API docs disabled | `app/main.py` |
| **Availability** | 2+ replicas, HPA, PodDisruptionBudget, zero-downtime rolling updates, liveness/readiness probes | chart |
| **Supply chain** | Pinned dependencies, least-privilege `GITHUB_TOKEN` permissions | `requirements.txt`, workflow |

## Run it

```bash
# tests
pip install -r app/requirements.txt pytest httpx && pytest -v

# local cluster (requires Docker + kind)
docker build -t notes-api:dev .
kind create cluster && kind load docker-image notes-api:dev
kubectl apply -f namespace.yaml
helm install demo chart/notes-api -n notes \
  --set image.repository=notes-api --set image.tag=dev --set image.pullPolicy=Never
kubectl -n notes port-forward svc/demo 8080:80
curl -X POST localhost:8080/api/notes -H 'content-type: application/json' -d '{"title":"hello"}'
```

## API

| Method | Path | Description |
|---|---|---|
| GET | `/healthz` | Liveness probe |
| GET | `/readyz` | Readiness probe |
| GET / POST | `/api/notes` | List / create notes |
| GET / DELETE | `/api/notes/{id}` | Fetch / delete a note |

## What I'd add next

- Sign images with **cosign** and verify them with a Kyverno admission policy
- **External Secrets** + Vault instead of plain env vars
- Prometheus metrics endpoint + Grafana dashboard
- GitOps delivery with **Argo CD**

## License

MIT
