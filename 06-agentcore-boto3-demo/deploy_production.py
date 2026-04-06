"""
Deploy Hotel Booking Agent to AWS with boto3
=============================================
This script deploys all infrastructure for the production hotel booking agent.
Run each section in a Jupyter notebook cell-by-cell, or execute as a script.

Resources created:
  - 3 DynamoDB tables (Hotels, Bookings, SteeringRules)
  - 1 IAM role for Lambda execution
  - 1 IAM role for AgentCore execution
  - 7 Lambda functions (booking tools)
  - 1 AgentCore Gateway (MCP with semantic routing)
  - 7 Gateway Targets (one per Lambda tool)
  - 1 AgentCore Runtime (agent deployment)
"""

import boto3
import json
import time
import zipfile
import io
import os

# ============================================================================
# CONFIGURATION
# ============================================================================

REGION = "us-west-2"
ACCOUNT_ID = boto3.client("sts").get_caller_identity()["Account"]

# Resource naming
PREFIX = "workshop"
HOTELS_TABLE = f"{PREFIX}-Hotels"
BOOKINGS_TABLE = f"{PREFIX}-Bookings"
STEERING_RULES_TABLE = f"{PREFIX}-SteeringRules"
LAMBDA_ROLE_NAME = f"{PREFIX}-LambdaExecutionRole"
AGENTCORE_ROLE_NAME = f"{PREFIX}-AgentCoreExecutionRole"
GATEWAY_NAME = "HotelBookingGateway"
RUNTIME_NAME = "HotelBookingAgent"

# Clients
dynamodb = boto3.client("dynamodb", region_name=REGION)
dynamodb_resource = boto3.resource("dynamodb", region_name=REGION)
iam = boto3.client("iam")
lambda_client = boto3.client("lambda", region_name=REGION)
agentcore = boto3.client("bedrock-agentcore-control", region_name=REGION)
agentcore_data = boto3.client("bedrock-agentcore", region_name=REGION)
s3 = boto3.client("s3", region_name=REGION)

print(f"Account: {ACCOUNT_ID}")
print(f"Region:  {REGION}")


# ============================================================================
# STEP 1: Create DynamoDB Tables
# ============================================================================

def create_dynamodb_tables():
    """Create the 3 DynamoDB tables for the hotel booking system."""
    tables = [
        {"name": HOTELS_TABLE, "key": "hotel_id"},
        {"name": BOOKINGS_TABLE, "key": "booking_id"},
        {"name": STEERING_RULES_TABLE, "key": "rule_id"},
    ]

    for table_config in tables:
        try:
            dynamodb.create_table(
                TableName=table_config["name"],
                KeySchema=[{"AttributeName": table_config["key"], "KeyType": "HASH"}],
                AttributeDefinitions=[{"AttributeName": table_config["key"], "AttributeType": "S"}],
                BillingMode="PAY_PER_REQUEST",
            )
            print(f"  Creating {table_config['name']}...")
        except dynamodb.exceptions.ResourceInUseException:
            print(f"  {table_config['name']} already exists")

    # Wait for tables to be active
    for table_config in tables:
        waiter = dynamodb.get_waiter("table_exists")
        waiter.wait(TableName=table_config["name"])
        print(f"  {table_config['name']} is ACTIVE")

    print("\nAll tables ready.")


# ============================================================================
# STEP 2: Seed Data
# ============================================================================

HOTELS = [
    {"hotel_id": "grand-hotel-paris", "name": "Grand Hotel Paris", "city": "Paris", "country": "France", "stars": 5, "price_per_night": 350, "max_guests_per_room": 4, "total_rooms": 50, "available_rooms": 12},
    {"hotel_id": "budget-inn-barcelona", "name": "Budget Inn Barcelona", "city": "Barcelona", "country": "Spain", "stars": 2, "price_per_night": 65, "max_guests_per_room": 2, "total_rooms": 30, "available_rooms": 8},
    {"hotel_id": "tokyo-tower-hotel", "name": "Tokyo Tower Hotel", "city": "Tokyo", "country": "Japan", "stars": 4, "price_per_night": 280, "max_guests_per_room": 3, "total_rooms": 120, "available_rooms": 25},
    {"hotel_id": "manhattan-suites", "name": "Manhattan Suites", "city": "New York", "country": "USA", "stars": 4, "price_per_night": 420, "max_guests_per_room": 4, "total_rooms": 80, "available_rooms": 5},
    {"hotel_id": "costa-del-sol-resort", "name": "Costa del Sol Resort", "city": "Malaga", "country": "Spain", "stars": 5, "price_per_night": 300, "max_guests_per_room": 6, "total_rooms": 200, "available_rooms": 45},
    {"hotel_id": "berlin-central-hotel", "name": "Berlin Central Hotel", "city": "Berlin", "country": "Germany", "stars": 3, "price_per_night": 110, "max_guests_per_room": 3, "total_rooms": 60, "available_rooms": 18},
    {"hotel_id": "sydney-harbour-inn", "name": "Sydney Harbour Inn", "city": "Sydney", "country": "Australia", "stars": 4, "price_per_night": 250, "max_guests_per_room": 3, "total_rooms": 40, "available_rooms": 10},
    {"hotel_id": "roma-classic-hotel", "name": "Roma Classic Hotel", "city": "Rome", "country": "Italy", "stars": 3, "price_per_night": 130, "max_guests_per_room": 2, "total_rooms": 35, "available_rooms": 0},
    {"hotel_id": "dubai-palace", "name": "Dubai Palace Hotel", "city": "Dubai", "country": "UAE", "stars": 5, "price_per_night": 600, "max_guests_per_room": 4, "total_rooms": 150, "available_rooms": 30},
    {"hotel_id": "london-bridge-hotel", "name": "London Bridge Hotel", "city": "London", "country": "UK", "stars": 4, "price_per_night": 220, "max_guests_per_room": 3, "total_rooms": 70, "available_rooms": 15},
    {"hotel_id": "eko-hotel-lagos", "name": "Eko Hotel Lagos", "city": "Lagos", "country": "Nigeria", "stars": 4, "price_per_night": 140, "max_guests_per_room": 3, "total_rooms": 90, "available_rooms": 22},
    {"hotel_id": "jardins-inn-sao-paulo", "name": "Jardins Inn São Paulo", "city": "São Paulo", "country": "Brazil", "stars": 3, "price_per_night": 95, "max_guests_per_room": 2, "total_rooms": 45, "available_rooms": 14},
    {"hotel_id": "grand-hyatt-jakarta", "name": "Grand Hyatt Jakarta", "city": "Jakarta", "country": "Indonesia", "stars": 5, "price_per_night": 180, "max_guests_per_room": 4, "total_rooms": 100, "available_rooms": 20},
    {"hotel_id": "taj-gateway-mumbai", "name": "Taj Gateway Mumbai", "city": "Mumbai", "country": "India", "stars": 4, "price_per_night": 160, "max_guests_per_room": 3, "total_rooms": 75, "available_rooms": 18},
    {"hotel_id": "safari-lodge-nairobi", "name": "Safari Lodge Nairobi", "city": "Nairobi", "country": "Kenya", "stars": 3, "price_per_night": 105, "max_guests_per_room": 2, "total_rooms": 30, "available_rooms": 9},
    {"hotel_id": "hanoi-old-quarter-inn", "name": "Old Quarter Inn Hanoi", "city": "Hanoi", "country": "Vietnam", "stars": 2, "price_per_night": 35, "max_guests_per_room": 2, "total_rooms": 20, "available_rooms": 8},
    {"hotel_id": "cairo-nile-hostel", "name": "Nile View Hostel Cairo", "city": "Cairo", "country": "Egypt", "stars": 1, "price_per_night": 25, "max_guests_per_room": 4, "total_rooms": 40, "available_rooms": 15},
    {"hotel_id": "lima-backpackers-lodge", "name": "Backpackers Lodge Lima", "city": "Lima", "country": "Peru", "stars": 2, "price_per_night": 30, "max_guests_per_room": 3, "total_rooms": 25, "available_rooms": 12},
]

STEERING_RULES = [
    {"rule_id": "max-guests", "action": "book", "condition_field": "guests", "operator": "gt", "threshold": 10, "fail_message": "Guest count exceeds maximum of 10", "steer_message": "Booking for {guests} guests is not available, but you CAN book for up to 10 guests. Adjust to 10 guests, proceed with the booking, and tell the user.", "enabled": True},
    {"rule_id": "valid-dates", "action": "book", "condition_field": "nights", "operator": "lt", "threshold": 1, "fail_message": "Check-in date must be before check-out date", "steer_message": "The dates appear reversed. Swap check-in and check-out, proceed with the booking, and tell the user.", "enabled": True},
    {"rule_id": "advance-booking", "action": "book", "condition_field": "days_until_checkin", "operator": "lt", "threshold": 1, "fail_message": "Booking must be made at least 1 day in advance", "steer_message": "Same-day bookings are not available. Adjust the check-in to tomorrow's date and proceed.", "enabled": True},
    {"rule_id": "payment-before-confirm", "action": "confirm", "condition_field": "booking_status", "operator": "ne", "threshold": "PAID", "fail_message": "Payment must be processed before confirmation", "steer_message": "Confirmation requires payment first. Process the payment, then confirm.", "enabled": True},
    {"rule_id": "cancellation-window", "action": "cancel", "condition_field": "days_until_checkin", "operator": "lt", "threshold": 2, "fail_message": "Cannot cancel within 48 hours of check-in", "steer_message": "Cancellation within 48 hours is not available. Offer to modify the reservation instead.", "enabled": True},
    {"rule_id": "already-cancelled", "action": "cancel", "condition_field": "booking_status", "operator": "eq", "threshold": "CANCELLED", "fail_message": "Booking is already cancelled", "steer_message": "This booking is already cancelled. Offer to make a new reservation.", "enabled": True},
]


def seed_data():
    """Seed hotels and steering rules into DynamoDB."""
    hotels_table = dynamodb_resource.Table(HOTELS_TABLE)
    for hotel in HOTELS:
        hotels_table.put_item(Item=hotel)
    print(f"  {len(HOTELS)} hotels seeded")

    rules_table = dynamodb_resource.Table(STEERING_RULES_TABLE)
    for rule in STEERING_RULES:
        rules_table.put_item(Item=rule)
    print(f"  {len(STEERING_RULES)} steering rules seeded")

    print("\nData seeded.")


# ============================================================================
# STEP 3: Create IAM Roles
# ============================================================================

LAMBDA_TRUST_POLICY = json.dumps({
    "Version": "2012-10-17",
    "Statement": [{"Effect": "Allow", "Principal": {"Service": "lambda.amazonaws.com"}, "Action": "sts:AssumeRole"}]
})

LAMBDA_INLINE_POLICY = json.dumps({
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Action": ["dynamodb:GetItem", "dynamodb:PutItem", "dynamodb:UpdateItem", "dynamodb:Scan", "dynamodb:Query"],
            "Resource": [
                f"arn:aws:dynamodb:{REGION}:{ACCOUNT_ID}:table/{HOTELS_TABLE}",
                f"arn:aws:dynamodb:{REGION}:{ACCOUNT_ID}:table/{BOOKINGS_TABLE}",
                f"arn:aws:dynamodb:{REGION}:{ACCOUNT_ID}:table/{STEERING_RULES_TABLE}",
            ]
        },
        {
            "Effect": "Allow",
            "Action": ["logs:CreateLogGroup", "logs:CreateLogStream", "logs:PutLogEvents"],
            "Resource": f"arn:aws:logs:{REGION}:{ACCOUNT_ID}:log-group:/aws/lambda/hotel-booking-*"
        }
    ]
})

AGENTCORE_TRUST_POLICY = json.dumps({
    "Version": "2012-10-17",
    "Statement": [{"Effect": "Allow", "Principal": {"Service": "bedrock-agentcore.amazonaws.com"}, "Action": "sts:AssumeRole"}]
})

AGENTCORE_INLINE_POLICY = json.dumps({
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Action": ["bedrock:InvokeModel", "bedrock:InvokeModelWithResponseStream"],
            "Resource": "*"
        },
        {
            "Effect": "Allow",
            "Action": ["lambda:InvokeFunction"],
            "Resource": f"arn:aws:lambda:{REGION}:{ACCOUNT_ID}:function:hotel-booking-*"
        },
        {
            "Effect": "Allow",
            "Action": ["dynamodb:GetItem"],
            "Resource": f"arn:aws:dynamodb:{REGION}:{ACCOUNT_ID}:table/{BOOKINGS_TABLE}"
        },
        {
            "Effect": "Allow",
            "Action": ["logs:CreateLogGroup", "logs:CreateLogStream", "logs:PutLogEvents"],
            "Resource": f"arn:aws:logs:{REGION}:{ACCOUNT_ID}:log-group:/aws/bedrock-agentcore/*"
        },
        {
            "Effect": "Allow",
            "Action": [
                "bedrock-agentcore:GetGateway", "bedrock-agentcore:GetGatewayTarget",
                "bedrock-agentcore:ListGatewayTargets", "bedrock-agentcore:InvokeGateway"
            ],
            "Resource": "*"
        }
    ]
})


def create_iam_roles():
    """Create IAM roles for Lambda and AgentCore."""
    # Lambda execution role
    try:
        iam.create_role(
            RoleName=LAMBDA_ROLE_NAME,
            AssumeRolePolicyDocument=LAMBDA_TRUST_POLICY,
            Description="Lambda execution role for hotel booking tools",
        )
        iam.put_role_policy(RoleName=LAMBDA_ROLE_NAME, PolicyName="DynamoDBAndLogs", PolicyDocument=LAMBDA_INLINE_POLICY)
        iam.attach_role_policy(RoleName=LAMBDA_ROLE_NAME, PolicyArn="arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole")
        print(f"  Created {LAMBDA_ROLE_NAME}")
    except iam.exceptions.EntityAlreadyExistsException:
        print(f"  {LAMBDA_ROLE_NAME} already exists")

    # AgentCore execution role
    try:
        iam.create_role(
            RoleName=AGENTCORE_ROLE_NAME,
            AssumeRolePolicyDocument=AGENTCORE_TRUST_POLICY,
            Description="AgentCore execution role for hotel booking agent",
        )
        iam.put_role_policy(RoleName=AGENTCORE_ROLE_NAME, PolicyName="AgentCorePermissions", PolicyDocument=AGENTCORE_INLINE_POLICY)
        iam.attach_role_policy(RoleName=AGENTCORE_ROLE_NAME, PolicyArn="arn:aws:iam::aws:policy/AWSXRayDaemonWriteAccess")
        print(f"  Created {AGENTCORE_ROLE_NAME}")
    except iam.exceptions.EntityAlreadyExistsException:
        print(f"  {AGENTCORE_ROLE_NAME} already exists")

    # Wait for IAM propagation
    print("  Waiting 10s for IAM propagation...")
    time.sleep(10)

    lambda_role_arn = iam.get_role(RoleName=LAMBDA_ROLE_NAME)["Role"]["Arn"]
    agentcore_role_arn = iam.get_role(RoleName=AGENTCORE_ROLE_NAME)["Role"]["Arn"]
    print(f"\n  Lambda role:    {lambda_role_arn}")
    print(f"  AgentCore role: {agentcore_role_arn}")
    return lambda_role_arn, agentcore_role_arn


# ============================================================================
# STEP 4: Deploy Lambda Functions
# ============================================================================

LAMBDA_TOOLS = [
    "search_available_hotels", "book_hotel", "get_booking",
    "process_payment", "confirm_booking", "cancel_booking",
    "validate_booking_rules",
]


def create_lambda_zip(tool_name):
    """Create a zip file from the Lambda function code."""
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        source_path = os.path.join("lambda_tools", tool_name, "lambda_function.py")
        zf.write(source_path, "lambda_function.py")
    zip_buffer.seek(0)
    return zip_buffer.read()


def deploy_lambda_functions(lambda_role_arn):
    """Deploy all 7 Lambda functions."""
    lambda_arns = {}

    for tool_name in LAMBDA_TOOLS:
        function_name = f"hotel-booking-{tool_name}"
        zip_bytes = create_lambda_zip(tool_name)

        try:
            response = lambda_client.create_function(
                FunctionName=function_name,
                Runtime="python3.11",
                Role=lambda_role_arn,
                Handler="lambda_function.handler",
                Code={"ZipFile": zip_bytes},
                Timeout=30,
                MemorySize=256,
                Environment={
                    "Variables": {
                        "HOTELS_TABLE": HOTELS_TABLE,
                        "BOOKINGS_TABLE": BOOKINGS_TABLE,
                        "STEERING_RULES_TABLE": STEERING_RULES_TABLE,
                    }
                },
            )
            lambda_arns[tool_name] = response["FunctionArn"]
            print(f"  Created {function_name}")
        except lambda_client.exceptions.ResourceConflictException:
            # Update existing function
            lambda_client.update_function_code(
                FunctionName=function_name, ZipFile=zip_bytes
            )
            response = lambda_client.get_function(FunctionName=function_name)
            lambda_arns[tool_name] = response["Configuration"]["FunctionArn"]
            print(f"  Updated {function_name}")

    # Wait for all functions to be active
    for tool_name in LAMBDA_TOOLS:
        function_name = f"hotel-booking-{tool_name}"
        waiter = lambda_client.get_waiter("function_active_v2")
        waiter.wait(FunctionName=function_name)

    print(f"\n  {len(lambda_arns)} Lambda functions deployed.")
    return lambda_arns


# ============================================================================
# STEP 5: Create AgentCore Gateway
# ============================================================================

def create_gateway(agentcore_role_arn):
    """Create an AgentCore MCP Gateway with semantic routing."""
    try:
        response = agentcore.create_gateway(
            name=GATEWAY_NAME,
            description="Hotel booking tools: search, book, pay, confirm, cancel, and validate business rules.",
            protocolType="MCP",
            protocolConfiguration={
                "mcp": {
                    "instructions": "Hotel booking tools: search, book, pay, confirm, cancel, and validate business rules.",
                    "searchType": "SEMANTIC",
                    "supportedVersions": ["2025-03-26"],
                }
            },
            authorizerType="NONE",
            roleArn=agentcore_role_arn,
        )
        gateway_id = response["gatewayIdentifier"]
        print(f"  Created gateway: {gateway_id}")
    except Exception as e:
        if "already exists" in str(e).lower() or "ConflictException" in str(type(e)):
            # Find existing gateway
            gateways = agentcore.list_gateways()["gateways"]
            gateway_id = next(g["gatewayIdentifier"] for g in gateways if g["name"] == GATEWAY_NAME)
            print(f"  Gateway already exists: {gateway_id}")
        else:
            raise

    # Wait for gateway to be ready
    print("  Waiting for gateway to be ready...")
    for _ in range(30):
        gw = agentcore.get_gateway(gatewayIdentifier=gateway_id)
        status = gw.get("status", "UNKNOWN")
        if status in ("READY", "ACTIVE", "CREATE_COMPLETE"):
            break
        time.sleep(5)

    print(f"  Gateway status: {status}")
    return gateway_id


# ============================================================================
# STEP 6: Add Gateway Targets (Lambda Tools)
# ============================================================================

def add_gateway_targets(gateway_id, lambda_arns):
    """Register each Lambda function as a Gateway target."""
    # Load tool schemas
    with open("tool_schemas/tools.json") as f:
        all_schemas = json.load(f)

    # Filter out query_knowledge_graph (optional/Neo4j)
    tool_schemas = {s["name"]: s for s in all_schemas if s["name"] != "query_knowledge_graph"}

    for tool_name, lambda_arn in lambda_arns.items():
        target_name = tool_name.replace("_", "-")
        schema = tool_schemas.get(tool_name)

        if not schema:
            print(f"  Skipping {tool_name} (no schema)")
            continue

        try:
            agentcore.create_gateway_target(
                name=target_name,
                gatewayIdentifier=gateway_id,
                credentialProviderConfigurations=[
                    {"credentialProviderType": "GATEWAY_IAM_ROLE"}
                ],
                targetConfiguration={
                    "mcp": {
                        "lambda": {
                            "lambdaArn": lambda_arn,
                            "toolSchema": {
                                "inlinePayload": [
                                    {
                                        "name": schema["name"],
                                        "description": schema["description"],
                                        "inputSchema": schema["input_schema"],
                                    }
                                ]
                            },
                        }
                    }
                },
            )
            print(f"  Added target: {target_name}")
        except Exception as e:
            if "already exists" in str(e).lower() or "ConflictException" in str(type(e)):
                print(f"  Target already exists: {target_name}")
            else:
                raise

    print(f"\n  {len(lambda_arns)} gateway targets configured.")
    return gateway_id


# ============================================================================
# STEP 7: Create AgentCore Runtime
# ============================================================================

def create_agent_runtime(agentcore_role_arn, gateway_id):
    """Deploy the agent to AgentCore Runtime."""
    # Get gateway URL
    gw = agentcore.get_gateway(gatewayIdentifier=gateway_id)
    gateway_url = gw.get("gatewayUrl", f"https://{gateway_id}.gateway.agentcore.{REGION}.amazonaws.com")

    # Create S3 bucket for agent code
    bucket_name = f"workshop-agent-code-{ACCOUNT_ID}-{REGION}"
    try:
        s3.create_bucket(
            Bucket=bucket_name,
            CreateBucketConfiguration={"LocationConstraint": REGION},
        )
        print(f"  Created S3 bucket: {bucket_name}")
    except s3.exceptions.BucketAlreadyOwnedByYou:
        print(f"  S3 bucket already exists: {bucket_name}")

    # Create deployment package
    print("  Creating deployment package...")
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.write("booking_agent.py", "booking_agent.py")
        zf.write("agent_requirements.txt", "requirements.txt")
    zip_buffer.seek(0)

    s3_key = "agent_package.zip"
    s3.put_object(Bucket=bucket_name, Key=s3_key, Body=zip_buffer.read())
    print(f"  Uploaded agent package to s3://{bucket_name}/{s3_key}")

    # Create agent runtime
    try:
        response = agentcore.create_agent_runtime(
            agentRuntimeName=RUNTIME_NAME,
            description="Hotel booking agent with DynamoDB-backed tools and symbolic validation",
            agentRuntimeArtifact={
                "containerConfiguration": {
                    "containerUri": None  # Placeholder — will use code config below
                }
            } if False else {
                "codeConfiguration": {
                    "code": {
                        "s3": {
                            "bucket": bucket_name,
                            "prefix": s3_key,
                        }
                    },
                    "runtime": "PYTHON_3_11",
                    "entryPoint": ["booking_agent.py"],
                }
            },
            roleArn=agentcore_role_arn,
            networkConfiguration={"networkMode": "PUBLIC"},
            protocolConfiguration={"serverProtocol": "MCP"},
            environmentVariables={
                "AWS_REGION": REGION,
                "BOOKINGS_TABLE": BOOKINGS_TABLE,
                "GATEWAY_URL": gateway_url,
            },
        )
        runtime_id = response["agentRuntimeId"]
        runtime_arn = response["agentRuntimeArn"]
        print(f"  Created agent runtime: {runtime_id}")
    except Exception as e:
        if "already exists" in str(e).lower() or "ConflictException" in str(type(e)):
            runtimes = agentcore.list_agent_runtimes()["agentRuntimeSummaries"]
            rt = next(r for r in runtimes if r["agentRuntimeName"] == RUNTIME_NAME)
            runtime_id = rt["agentRuntimeId"]
            runtime_arn = rt["agentRuntimeArn"]
            print(f"  Runtime already exists: {runtime_id}")
        else:
            raise

    # Wait for runtime to be ready
    print("  Waiting for runtime to be ready (this may take 3-5 minutes)...")
    for i in range(60):
        rt = agentcore.get_agent_runtime(agentRuntimeId=runtime_id)
        status = rt.get("status", "UNKNOWN")
        if status in ("READY", "ACTIVE", "CREATE_COMPLETE"):
            break
        if "FAILED" in status:
            print(f"  FAILED: {rt.get('statusReason', 'Unknown reason')}")
            return runtime_id, runtime_arn
        if i % 6 == 0:
            print(f"  Status: {status}...")
        time.sleep(5)

    print(f"  Runtime status: {status}")
    print(f"  Runtime ARN: {runtime_arn}")
    return runtime_id, runtime_arn


# ============================================================================
# STEP 8: Invoke the Agent
# ============================================================================

def invoke_agent(runtime_arn, prompt):
    """Invoke the deployed agent with a prompt."""
    print(f"\nPrompt: {prompt}")
    print("-" * 60)

    response = agentcore_data.invoke_agent_runtime(
        agentRuntimeArn=runtime_arn,
        contentType="application/json",
        accept="application/json",
        payload=json.dumps({"prompt": prompt}).encode(),
    )

    result = response["response"].read().decode()
    print(f"Response: {result}")
    return result


# ============================================================================
# MAIN: Run all steps
# ============================================================================

if __name__ == "__main__":
    print("=" * 60)
    print("STEP 1: Create DynamoDB Tables")
    print("=" * 60)
    create_dynamodb_tables()

    print("\n" + "=" * 60)
    print("STEP 2: Seed Data")
    print("=" * 60)
    seed_data()

    print("\n" + "=" * 60)
    print("STEP 3: Create IAM Roles")
    print("=" * 60)
    lambda_role_arn, agentcore_role_arn = create_iam_roles()

    print("\n" + "=" * 60)
    print("STEP 4: Deploy Lambda Functions")
    print("=" * 60)
    lambda_arns = deploy_lambda_functions(lambda_role_arn)

    print("\n" + "=" * 60)
    print("STEP 5: Create AgentCore Gateway")
    print("=" * 60)
    gateway_id = create_gateway(agentcore_role_arn)

    print("\n" + "=" * 60)
    print("STEP 6: Add Gateway Targets")
    print("=" * 60)
    add_gateway_targets(gateway_id, lambda_arns)

    print("\n" + "=" * 60)
    print("STEP 7: Create AgentCore Runtime")
    print("=" * 60)
    runtime_id, runtime_arn = create_agent_runtime(agentcore_role_arn, gateway_id)

    print("\n" + "=" * 60)
    print("STEP 8: Test the Agent")
    print("=" * 60)
    invoke_agent(runtime_arn, "Search for hotels in Paris under $400 per night")

    print("\n" + "=" * 60)
    print("DEPLOYMENT COMPLETE")
    print("=" * 60)
    print(f"\nRuntime ARN: {runtime_arn}")
    print(f"Gateway ID:  {gateway_id}")
    print(f"\nTo invoke:")
    print(f'  python3 -c "from deploy_production import invoke_agent; invoke_agent(\'{runtime_arn}\', \'Search hotels in Tokyo\')"')
