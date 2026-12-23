#audit.py is not part of the RAG retrieval process itself. 
#It serves a different purpose:
#monitoring and maintaining a record of what happens inside your Enterprise IT Support Copilot.

# I am Going to use AWS Dynamo DB for storing the Audits !


import uuid
import logging

from datetime import datetime, timezone

import boto3
from botocore.exceptions import ClientError

from app.core.config import get_settings


# Load application configuration
settings = get_settings()

logger = logging.getLogger(__name__)


# Create a DynamoDB resource using the configured AWS region.
# Boto3 automatically looks for credentials using the AWS credential chain.
dynamodb = boto3.resource(
    "dynamodb",
    region_name=settings.aws_region,
)

# Connect to the existing DynamoDB table.
audit_table = dynamodb.Table(settings.dynamodb_audit_table)


def init_db() -> None:
    """
    Verify that the DynamoDB audit table exists and is accessible.

    Keeping the function name init_db allows existing application
    startup code that calls init_db() to continue working.
    """

    try:
        audit_table.load()

        logger.info(
            "DynamoDB audit table connected successfully: %s",
            settings.dynamodb_audit_table,
        )

    except ClientError:
        logger.exception("Unable to connect to DynamoDB audit table")
        raise


def write_audit(
    question: str,
    source_used: str,
    trace: list[str],
) -> str:
    """
    Store one Agentic RAG execution record in DynamoDB.

    Returns:
        The unique audit ID of the stored record.
    """

    audit_id = str(uuid.uuid4())

    # Generate a UTC timestamp for the audit record.
    created_at = datetime.now(timezone.utc).isoformat()

    # Build the audit record.
    item = {
        "audit_id": audit_id,
        "created_at": created_at,
        "question": question,
        "source_used": source_used,
        "trace": trace,
        "status": "success",
    }

    try:
        # Insert the audit record into DynamoDB.
        audit_table.put_item(Item=item)

        logger.info("Audit record stored successfully: %s", audit_id)

        return audit_id

    except ClientError:
        logger.exception("Failed to store audit record in DynamoDB")
        raise
