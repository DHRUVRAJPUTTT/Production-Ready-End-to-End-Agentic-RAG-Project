# # After creating lambda function test this :

# {
#   "resource": "/api/health",
#   "path": "/api/health",
#   "httpMethod": "GET",
#   "headers": {
#     "Content-Type": "application/json"
#   },
#   "queryStringParameters": null,
#   "pathParameters": null,
#   "requestContext": {
#     "http": {
#       "method": "GET",
#       "path": "/api/health"
#     }
#   },
#   "body": null,
#   "isBase64Encoded": false
# }

# Expected Response:

# START RequestId: bc14231e-cc68-425f-b97c-c5e7673bbd57 Version: $LATEST
# INFO:     127.0.0.1:32772 - "GET /api/health HTTP/1.1" 200 OK
# END RequestId: bc14231e-cc68-425f-b97c-c5e7673bbd57
# REPORT RequestId: bc14231e-cc68-425f-b97c-c5e7673bbd57	Duration: 3.91 ms	Billed Duration: 4 ms	Memory Size: 3008 MB	Max Memory Used: 232 MB	


#=================================================================================#

#NOW DOING rag-chat-test !

# {
#   "resource": "/api/chat",
#   "path": "/api/chat",
#   "httpMethod": "POST",
#   "headers": {
#     "Content-Type": "application/json"
#   },
#   "queryStringParameters": null,
#   "pathParameters": null,
#   "requestContext": {
#     "http": {
#       "method": "POST",
#       "path": "/api/chat"
#     }
#   },
#   "body": "{\"question\":\"How can I reset my company email password?\"}",
#   "isBase64Encoded": false
# }
#expected output:
# {
#   "statusCode": 200,
#   "headers": {
#     "date": "Thu, 24 Dec 2026 12:19:58 GMT",
#     "server": "uvicorn",
#     "content-length": "1557",
#     "content-type": "application/json"
#   },
#   "multiValueHeaders": {},
#   "body": "{\"answer\":\"**Resetting your company email password**\\n\\n1. **Use the self‑service identity portal**  \\n   - Open the portal (URL provided in the employee handbook).  \\n   - Select “Forgot password” or “Reset password.”  \\n\\n2. **Follow the on‑screen prompts**  \\n   - Enter your current email address.  \\n   - Complete the MFA challenge (company authenticator app or hardware key).  \\n   - Create a new password that is **at least 14 characters** long.  \\n\\n3. **Confirm the reset**  \\n   - Log in to your email client or webmail with the new password.  \\n   - Verify that you can send/receive messages.  \\n\\n4. **If the portal fails**  \\n   - Contact the IT Service Desk (phone or ticket).  \\n   - Provide your employee ID and the error message.  \\n\\n**Important notes**  \\n- Do **not** share your password or MFA codes with anyone, including support staff.  \\n- After five failed login attempts your account may be temporarily locked; the IT Service Desk can unlock it.  \\n\\n*Answer based on the company’s private knowledge base.*\",\"source_used\":\"private_kb\",\"trace\":[\"Router → KB\",\"Private KB retrieval → 4 chunks\",\"KB evidence grade → GOOD\",\"Answer generation → PRIVATE KB\"],\"citations\":[{\"title\":\"C:\\\\Users\\\\admin\\\\OneDrive\\\\Desktop\\\\Agentic_RAG_Project\\\\data\\\\sample_kb\\\\company_it_handbook.md\",\"url\":\"\",\"type\":\"private_kb\"},{\"title\":\"C:\\\\Users\\\\admin\\\\OneDrive\\\\Desktop\\\\Agentic_RAG_Project\\\\data\\\\sample_kb\\\\service_desk_runbook.md\",\"url\":\"\",\"type\":\"private_kb\"}],\"rewritten_query\":\"How can I reset my company email password?\"}",
#   "isBase64Encoded": false,
#   "cookies": []
# }

#=================================================================================#

# rag-embedding-test
# {
#   "resource": "/api/debug/embedding",
#   "path": "/api/debug/embedding",
#   "httpMethod": "GET",
#   "headers": {
#     "Content-Type": "application/json"
#   },
#   "body": null,
#   "isBase64Encoded": false
# }
# expected output:
# {
#   "status": "success",
#   "model_path": "/var/task/models/all-MiniLM-L6-v2",
#   "embedding_dimension": 384,
#   "model_loaded": true
# }
#=================================================================================#