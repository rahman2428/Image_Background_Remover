import os
from functools import lru_cache

import boto3
from botocore.config import Config


BUCKET_NAME = os.getenv("S3_BUCKET", "bg-remover")


@lru_cache(maxsize=1)
def get_s3_client():
    endpoint_url = os.getenv("S3_ENDPOINT_URL") or None
    region_name = os.getenv("AWS_REGION", "us-east-1")
    return boto3.client(
        "s3",
        endpoint_url=endpoint_url,
        region_name=region_name,
        config=Config(s3={"addressing_style": "path"}),
    )


def upload_fileobj(fileobj, key, content_type=None):
    fileobj.seek(0)
    get_s3_client().upload_fileobj(
        fileobj,
        BUCKET_NAME,
        key,
        ExtraArgs={"ContentType": content_type or "application/octet-stream"},
    )


def upload_bytes(data, key, content_type):
    get_s3_client().put_object(
        Bucket=BUCKET_NAME,
        Key=key,
        Body=data,
        ContentType=content_type,
    )


def download_bytes(key):
    response = get_s3_client().get_object(Bucket=BUCKET_NAME, Key=key)
    return response["Body"].read()


def get_object(key):
    return get_s3_client().get_object(Bucket=BUCKET_NAME, Key=key)


def delete_object(key):
    get_s3_client().delete_object(Bucket=BUCKET_NAME, Key=key)