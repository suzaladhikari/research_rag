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
    })
  
}