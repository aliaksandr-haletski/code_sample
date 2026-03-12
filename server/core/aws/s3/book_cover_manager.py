import logging
import os
import uuid
from typing import Tuple

from server.core.aws.s3.s3_manager import S3Manager
from server.config import settings

logger = logging.getLogger()


class BookCoverManager(S3Manager):
    """Specialized S3 manager for book cover images"""
    
    def __init__(self, bucket_name: str = None):
        super().__init__()
        self.bucket_name = bucket_name or settings.S3_BUCKET_NAME
    
    async def upload_book_cover(
        self, 
        file_data: bytes, 
        original_filename: str, 
        book_id: int
    ) -> Tuple[str, str, int]:
        """
        Upload book cover image to S3
        
        Args:
            file_data: File content as bytes
            original_filename: Original filename from user
            book_id: ID of the book
            
        Returns:
            Tuple of (s3_key, filename, file_size)
        """
        # Validate file type
        allowed_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.webp']
        file_extension = os.path.splitext(original_filename)[1].lower()
        
        if file_extension not in allowed_extensions:
            raise ValueError(f"Invalid file type. Allowed: {', '.join(allowed_extensions)}")
        
        # Generate unique filename
        unique_filename = f"{uuid.uuid4()}{file_extension}"
        
        # Create S3 key with organized structure
        s3_key = f"book_covers/{book_id}/{unique_filename}"
        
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
            logger.info(f"Book cover uploaded successfully: {s3_key}, size: {file_size} bytes")
            
            return s3_key, unique_filename, file_size
            
        except Exception as e:
            logger.error(f"Failed to upload book cover to S3: {e}")
            raise
    
    async def get_cover_url(
        self, 
        s3_key: str, 
        expires_in: int = 3600
    ) -> str:
        """
        Generate pre-signed URL for book cover download
        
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
                
                logger.info(f"Generated pre-signed URL for book cover: {s3_key}")
                return url
                
            except Exception as e:
                logger.error(f"Failed to generate pre-signed URL for {s3_key}: {e}")
                raise
    
    async def delete_book_cover(self, s3_key: str) -> bool:
        """
        Delete book cover from S3
        
        Args:
            s3_key: S3 object key
            
        Returns:
            True if deleted successfully, False otherwise
        """
        async with await self._get_client("s3") as client:
            try:
                await client.delete_object(
                    Bucket=self.bucket_name,
                    Key=s3_key
                )
                
                logger.info(f"Book cover deleted successfully: {s3_key}")
                return True
                
            except Exception as e:
                logger.error(f"Failed to delete book cover {s3_key}: {e}")
                return False
    
    async def ensure_bucket_exists(self):
        """Ensure the S3 bucket exists"""
        try:
            await self.create_bucket(self.bucket_name)
            logger.info(f"Ensured bucket exists: {self.bucket_name}")
        except Exception as e:
            logger.error(f"Failed to ensure bucket exists: {e}")
            raise
