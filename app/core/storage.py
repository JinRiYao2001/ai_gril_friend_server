from typing import Optional
import aioboto3
from app.config import settings

_session = aioboto3.Session()


def _client_kwargs() -> dict:
    kwargs = {
        "region_name": settings.aws_s3_region,
        "aws_access_key_id": settings.aws_access_key_id,
        "aws_secret_access_key": settings.aws_secret_access_key,
    }
    if settings.aws_s3_endpoint_url:
        kwargs["endpoint_url"] = settings.aws_s3_endpoint_url
    return kwargs


async def upload_file(key: str, data: bytes, content_type: str) -> str:
    """Upload bytes to S3/MinIO, returns the key."""
    async with _session.client("s3", **_client_kwargs()) as s3:
        await s3.put_object(
            Bucket=settings.aws_s3_bucket,
            Key=key,
            Body=data,
            ContentType=content_type,
        )
    return key


async def get_presigned_url(key: str, expires_in: int = 3600) -> str:
    """Presigned URL for private objects."""
    async with _session.client("s3", **_client_kwargs()) as s3:
        url = await s3.generate_presigned_url(
            "get_object",
            Params={"Bucket": settings.aws_s3_bucket, "Key": key},
            ExpiresIn=expires_in,
        )
    return url


def public_url(key: str) -> Optional[str]:
    """Direct public URL (bucket must be public)."""
    if not key:
        return None
    if settings.aws_s3_endpoint_url:
        return f"{settings.aws_s3_endpoint_url}/{settings.aws_s3_bucket}/{key}"
    return f"https://{settings.aws_s3_bucket}.s3.{settings.aws_s3_region}.amazonaws.com/{key}"
