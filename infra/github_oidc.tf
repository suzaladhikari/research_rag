## This is used to authoirze github main branch to communicate with the AWS 
resource "aws_iam_openid_connect_provider" "github" {
  url = "https://token.actions.githubusercontent.com" ## Github actions issues the token 
  client_id_list = ["sts.amazonaws.com"] ## The token is issued for AWS STS 
}
## So the whole process is divided into four parts iss: url of the github actions, aud: is the same which is the token issued for the AWS STS. and sub and exp are the two different parameters which differ on each run meaning sub is the job ran in the repo which can change 

### Creating an IAM role 
resource "aws_iam_role" "github_deploy" { 
    name = "github_deploy"
    assume_role_policy = jsonencode({
        Version = "2012-10-17"
        Statement = [
            {
                ## Effect, Actions, and Principal says AWS who can take which action
                Effect = "Allow" ## Allow the action list belong 
                Action = "sts:AssumeRoleWithWebIdentity" ## The action that is being permitted which is exchanging an external identity token for temporary AWS credentials 
                Principal = {Federated = aws_iam_openid_connect_provider.github.arn} ## Tells AWS to trust tokens from the GitHub provider that is set up above.
                
            }
        ]
    })
  
}