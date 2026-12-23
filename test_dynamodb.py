
from app.services.audit import init_db, write_audit

# Step 1: Verify DynamoDB table connection
init_db()

print("DynamoDB connection successful!")

# Step 2: Insert a sample audit record
audit_id = write_audit(
    question="How do I connect to the company VPN?",
    source_used="private_kb",
    trace=[
        "Question received",
        "Router selected private knowledge base",
        "Retrieved 4 documents",
        "Evidence graded as good",
        "Answer generated",
    ],
)

print("Audit record inserted successfully!")
print("Generated Audit ID:", audit_id)
