# Sample Google Cloud Run Deployment Script (PowerShell)
# Prerequisites:
# 1. `gcloud auth login`
# 2. A PostgreSQL database (Cloud SQL for PostgreSQL or hosted PostgreSQL URL)
# 3. A private GCS bucket (`gsutil mb ...`)
# 4. A least-privilege Cloud Run service account with Storage Object Admin on the bucket

param(
    [Parameter(Mandatory = $true)]
    [string]$ProjectId,

    [Parameter(Mandatory = $true)]
    [string]$BucketName,

    [Parameter(Mandatory = $true)]
    [string]$DatabaseUrl,

    [string]$Region = "us-central1",
    [string]$ServiceName = "clientpulse-api",
    [string]$FrontendOrigin = "https://your-frontend-domain.vercel.app"
)

$ImageUri = "gcr.io/$ProjectId/$ServiceName:latest"

Write-Host "Building and pushing backend image to $ImageUri..."
gcloud builds submit --tag $ImageUri ./BACKENED --project $ProjectId

Write-Host "Deploying backend to Cloud Run..."
gcloud run deploy $ServiceName `
    --image $ImageUri `
    --project $ProjectId `
    --region $Region `
    --platform managed `
    --allow-unauthenticated `
    --port 8080 `
    --memory 1Gi `
    --set-env-vars "APP_ENV=production,DATABASE_URL=$DatabaseUrl,STORAGE_PROVIDER=gcs,GCP_PROJECT_ID=$ProjectId,GCS_BUCKET_NAME=$BucketName,CORS_ORIGINS=$FrontendOrigin,RUN_MIGRATIONS_ON_STARTUP=true"
