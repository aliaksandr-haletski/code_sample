import logging
import os
import uuid
from typing import Optional, Tuple
from datetime import datetime, timedelta

from server.core.aws.s3.s3_manager import S3Manager
from server.config import settings

logger = logging.getLogger()


class HomeworkFileManager(S3Manager):
    """Specialized S3 manager for homework files"""
    
    def __init__(self, bucket_name: str = None):
        super().__init__()
        self.bucket_name = bucket_name or settings.S3_BUCKET_NAME
    
    async def upload_homework_file(
        self, 
        file_data: bytes, 
        original_filename: str, 
        homework_id: int,
        user_id: int
    ) -> Tuple[str, str, int]:
        """
        Upload homework file to S3
        
        Args:
            file_data: File content as bytes
            original_filename: Original filename from user
            homework_id: ID of the homework
            user_id: ID of the user uploading the file
            
        Returns:
            Tuple of (s3_key, filename, file_size)
        """
        # Generate unique filename
        file_extension = os.path.splitext(original_filename)[1]
        unique_filename = f"{uuid.uuid4()}{file_extension}"
        
        # Create S3 key with organized structure
        s3_key = f"homework/{homework_id}/user_{user_id}/{unique_filename}"
        
        try:
            # Ensure bucket exists (especially important for localstack)
            await self.ensure_bucket_exists()
            
            # Upload file to S3
            await self.put_object(
                bucket_name=self.bucket_name,
                key=s3_key,
                data=file_data
            )
            
            file_size = len(file_data)
            logger.info(f"File uploaded successfully: {s3_key}, size: {file_size} bytes")
            
            return s3_key, unique_filename, file_size
            
        except Exception as e:
            logger.error(f"Failed to upload file to S3: {e}")
            raise
    
    async def get_file_url(
        self, 
        s3_key: str, 
        expires_in: int = 3600
    ) -> str:
        """
        Generate pre-signed URL for file download
        
        Args:
            s3_key: S3 object key
            expires_in: URL expiration time in seconds (default: 1 hour)
            
        Returns:
            Pre-signed URL
        """
        async with await self._get_client("s3") as client:
            try:
                url = await client.generate_presigned_url(
                    'get_object',
                    Params={
                        'Bucket': self.bucket_name,
                        'Key': s3_key
                    },
                    ExpiresIn=expires_in
                )
                
                # Replace endpoint URL for local development
                if settings.ENVIRONMENT in ["local", "test"] and settings.S3_ENDPOINT_URL:
                    logger.info(f"{settings.ENVIRONMENT=} {settings.S3_ENDPOINT_URL=} {url=}")
                    # Replace localstack:4566 with localhost:4566 for browser access
                    url = url.replace("http://localstack:4566", settings.S3_ENDPOINT_URL)
                elif settings.ENVIRONMENT in ["staging"] and settings.S3_ENDPOINT_URL:
                    url = url.replace("http://localhost:4566", settings.S3_ENDPOINT_URL)
                
                logger.info(f"Generated pre-signed URL for {s3_key}")
                return url
                
            except Exception as e:
                logger.error(f"Failed to generate pre-signed URL for {s3_key}: {e}")
                raise
    
    async def delete_homework_file(self, s3_key: str) -> bool:
        """
        Delete homework file from S3
        
        Args:
            s3_key: S3 object key
            
        Returns:
            True if successful, False otherwise
        """
        async with await self._get_client("s3") as client:
            try:
                await client.delete_object(
                    Bucket=self.bucket_name,
                    Key=s3_key
                )
                logger.info(f"File deleted successfully: {s3_key}")
                return True
                
            except Exception as e:
                logger.error(f"Failed to delete file {s3_key}: {e}")
                return False
    
    async def get_file_info(self, s3_key: str) -> Optional[dict]:
        """
        Get file information from S3
        
        Args:
            s3_key: S3 object key
            
        Returns:
            Dictionary with file info or None if not found
        """
        async with await self._get_client("s3") as client:
            try:
                response = await client.head_object(
                    Bucket=self.bucket_name,
                    Key=s3_key
                )
                
                return {
                    'size': response.get('ContentLength'),
                    'mime_type': response.get('ContentType'),
                    'last_modified': response.get('LastModified'),
                    'etag': response.get('ETag')
                }
                
            except Exception as e:
                logger.error(f"Failed to get file info for {s3_key}: {e}")
                return None
    
    async def ensure_bucket_exists(self) -> bool:
        """
        Ensure the homework files bucket exists
        
        Returns:
            True if bucket exists or was created successfully
        """
        try:
            # Check if bucket exists first
            if await self.bucket_exists(self.bucket_name):
                logger.info(f"Bucket {self.bucket_name} already exists.")
                return True
                
            # Try to create bucket
            await self.create_bucket(self.bucket_name)
            return True
        except Exception as e:
            logger.error(f"Failed to ensure bucket exists: {e}")
            return False
