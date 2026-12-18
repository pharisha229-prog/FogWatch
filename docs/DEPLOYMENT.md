# Deploy the backend (not yet performed)
Needs an AWS account, AWS CLI, SAM CLI, Python 3.13 and an openrouteservice key.
Set an AWS Budgets alert first.

    aws ssm put-parameter --name /fogwatch/ors-api-key --type SecureString --value "YOUR_KEY"
    sam build -t infrastructure/template.yaml
    sam deploy --guided --stack-name fogwatch

Test with the ApiUrl output:

    curl -X POST "$API_URL/routes/analyze" -H "content-type: application/json" \
      -d '{"origin":"Coimbatore","destination":"Ooty","mode":"car"}'

The endpoints are public. Throttling is shared by all callers, not per user.
