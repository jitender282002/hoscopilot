"""S3 file upload service for handling file uploads to AWS S3."""

from __future__ import annotations

import logging
import uuid
from pathlib import Path
from typing import Optional, BinaryIO

import boto3
from botocore.exceptions import ClientError, NoCredentialsError

from app.core.config import Settings

logger = logging.getLogger(__name__)


class S3Service:
    """Service for uploading files to AWS S3."""

    def __init__(self, settings: Settings):
        """Initialize S3 service with AWS credentials from settings.
        
        If credentials are not provided, boto3 will automatically use:
        - IAM role credentials (when running on EC2, ECS, Lambda, etc.)
        - Environment variables (AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY)
        - AWS credentials file (~/.aws/credentials)
        - IAM instance profile credentials
        """
        self.settings = settings
        self.bucket_name = settings.AWS_S3_BUCKET_NAME
        self.region = settings.AWS_S3_REGION

        # Initialize boto3 S3 client
        # Only provide explicit credentials if they are configured
        # Otherwise, boto3 will use IAM roles or default credential chain
        s3_config = {"region_name": self.region}
        
        if settings.AWS_ACCESS_KEY_ID and settings.AWS_SECRET_ACCESS_KEY:
            # Use explicit credentials if provided
            s3_config.update(
                {
                    "aws_access_key_id": settings.AWS_ACCESS_KEY_ID,
                    "aws_secret_access_key": settings.AWS_SECRET_ACCESS_KEY.get_secret_value()
                    if settings.AWS_SECRET_ACCESS_KEY
                    else None,
                }
            )
            logger.info(f"S3 client initialized with explicit credentials for bucket: {self.bucket_name} in region: {self.region}")
        else:
            # No explicit credentials - will use IAM role or default credential chain
            logger.info(f"S3 client initialized without explicit credentials (using IAM role/default chain) for bucket: {self.bucket_name} in region: {self.region}")

        try:
            self.s3_client = boto3.client("s3", **s3_config)
        except Exception as e:
            logger.error(f"Failed to initialize S3 client: {e}")
            raise

    def upload_file(
        self,
        file_content: bytes | BinaryIO,
        key: str,
        content_type: Optional[str] = None,
        metadata: Optional[dict] = None,
    ) -> str:
        """Upload a file to S3.

        Args:
            file_content: File content as bytes or file-like object
            key: S3 object key (path within bucket)
            content_type: MIME type of the file (e.g., 'image/jpeg')
            metadata: Optional metadata to attach to the object

        Returns:
            Public URL of the uploaded file

        Raises:
            ClientError: If upload fails
            NoCredentialsError: If AWS credentials are missing
        """
        try:
            extra_args = {}
            if content_type:
                extra_args["ContentType"] = content_type
            if metadata:
                extra_args["Metadata"] = metadata

            # Upload file
            if isinstance(file_content, bytes):
                self.s3_client.put_object(
                    Bucket=self.bucket_name,
                    Key=key,
                    Body=file_content,
                    **extra_args,
                )
            else:
                self.s3_client.upload_fileobj(
                    file_content,
                    self.bucket_name,
                    key,
                    ExtraArgs=extra_args,
                )

            # Generate presigned URL (valid for 1 year for profile photos)
            # This allows access without making the bucket public
            from datetime import timedelta
            url = self.s3_client.generate_presigned_url(
                'get_object',
                Params={'Bucket': self.bucket_name, 'Key': key},
                ExpiresIn=31536000  # 1 year in seconds
            )

            logger.info(f"File uploaded successfully to S3: {key}, Presigned URL generated")
            return url

        except NoCredentialsError as e:
            logger.error(f"AWS credentials not found: {e}", exc_info=True)
            raise Exception(f"AWS credentials not configured. Please configure AWS credentials or use IAM role.")
        except ClientError as e:
            error_code = e.response.get("Error", {}).get("Code", "Unknown")
            error_message = e.response.get("Error", {}).get("Message", str(e))
            logger.error(f"Failed to upload file to S3: {error_code} - {error_message}", exc_info=True)
            raise Exception(f"S3 upload failed: {error_code} - {error_message}")
        except Exception as e:
            logger.error(f"Unexpected error uploading to S3: {e}", exc_info=True)
            raise

    def delete_file(self, key: str) -> bool:
        """Delete a file from S3.

        Args:
            key: S3 object key to delete

        Returns:
            True if deletion was successful, False otherwise
        """
        try:
            self.s3_client.delete_object(Bucket=self.bucket_name, Key=key)
            logger.info(f"File deleted from S3: {key}")
            return True
        except ClientError as e:
            logger.error(f"Failed to delete file from S3: {e}")
            return False

    def generate_profile_photo_key(self, user_id: int, filename: Optional[str] = None) -> str:
        """Generate S3 key for profile photo.

        Args:
            user_id: Organization user ID
            filename: Original filename (optional, will generate UUID if not provided)

        Returns:
            S3 key for the profile photo
        """
        prefix = self.settings.AWS_S3_PROFILE_PHOTO_PREFIX
        if filename:
            # Extract extension from filename
            ext = Path(filename).suffix.lower()
            # Generate unique filename
            unique_filename = f"{uuid.uuid4()}{ext}"
        else:
            unique_filename = f"{uuid.uuid4()}.jpg"

        return f"{prefix}/org-user-{user_id}/{unique_filename}"

    def get_file_url(self, key: str, expires_in: int = 31536000) -> str:
        """Get presigned URL for an S3 object.

        Args:
            key: S3 object key
            expires_in: URL expiration time in seconds (default: 1 year)

        Returns:
            Presigned URL of the object
        """
        try:
            url = self.s3_client.generate_presigned_url(
                'get_object',
                Params={'Bucket': self.bucket_name, 'Key': key},
                ExpiresIn=expires_in
            )
            return url
        except Exception as e:
            logger.error(f"Failed to generate presigned URL: {e}")
            # Fallback to public URL format (may not work if bucket is private)
            return f"https://{self.bucket_name}.s3.{self.region}.amazonaws.com/{key}"

