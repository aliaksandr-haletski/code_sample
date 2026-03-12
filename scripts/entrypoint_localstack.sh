#!/bin/bash

aws configure set aws_access_key_id $AWS_ACCESS_KEY_ID
aws configure set aws_secret_access_key $AWS_SECRET_ACCESS_KEY
aws configure set region_name $AWS_REGION_NAME

# Create S3 bucket
aws --endpoint-url ${LOCALSTACK_ENDPOINT_URL} s3 mb s3://${AWS_S3_BUCKET_NAME}

# Verify email identity only if EMAIL_HOST_USER is set
if [ -n "${EMAIL_HOST_USER}" ]; then
    aws ses verify-email-identity --email-address ${EMAIL_HOST_USER} --endpoint-url=${LOCALSTACK_ENDPOINT_URL} --region ${AWS_REGION_NAME}
else
    echo "EMAIL_HOST_USER not set, skipping SES email verification"
fi
