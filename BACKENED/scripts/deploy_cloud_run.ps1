# Sample Google Cloud Run Deployment Script (PowerShell)
# Do NOT run until you have authenticated (`gcloud auth login`), set your GCP project,
# created a GCS bucket, enabled Firestore, and created a least-privilege service account.

param(
    [Parameter(Mandatory = $true)]
    [string]$ProjectId,

    [Parameter(Mandatory = $true)]
    [string]$BucketName,

    [string]$Region = "us-central1",
    [string]$ServiceName = "clientpulse-api",
    [string]$FrontendOrigin = "https://your-frontend-domain.web.app"
)

$ImageUri = "gcr.io/$ProjectId/$ServiceName:latest"

Write-Host "Building and pushing container image to $ImageUri..."
gcloud builds submit --tag $ImageUri ./BACKENED --project $ProjectId

Write-Host "Deploying to Cloud Run..."
gcloud run deploy $ServiceName `
    --image $ImageUri `
    --project $ProjectId `
    --region $Region `
    --platform managed `
    --allow-unauthenticated `
    --port 8080 `
    --memory 1Gi `
    --set-env-vars "ENVIRONMENT=production,STORAGE_PROVIDER=gcs,DATA_PROVIDER=firestore,AUTH_MODE=firebase,GCP_PROJECT_ID=$ProjectId,GCS_BUCKET_NAME=$BucketName,FIREBASE_PROJECT_ID=$ProjectId,CORS_ORIGINS=$FrontendOrigin"

