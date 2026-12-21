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
                Condition = {
                    ## Setting up the Trust policy  
                    StringEquals = {
                        "token.actions.githubusercontent.com:aud" = "sts.amazonaws.com" ## The aud part of the openid_connect_provider should be equal to the the sts.amazon.com
                    }
                    StringLike = {
                        "token.actions.githubusercontent.com:sub" = "repo:suzaladhikari/research_rag:ref:refs/heads/main"
                    }
                }
            }
        ]
    })
  
}
resource "aws_iam_role_policy" "github-ecr-push" {
    ## What github can do !
    name = "github-ecr-push"
    role = aws_iam_role.github_deploy.name
    policy = jsonencode({
        Version = "2012-10-17"
        Statement = [
            {
                ## Statement 1: Allow the workflow to get an ECR login token for Docker.
                Effect = "Allow"
                Action = "ecr:GetAuthorizationToken"
                Resource = "*"
            },
            {
                ## Statement 2: Allowsing the 
                Effect = "Allow"
                Action = [
                    "ecr:BatchCheckLayerAvailablity", ## While creating the new image it uses the same layer from v1 and then updates the new layer by adding them 
                    "ecr:BatchGetImage", ## Checks if the layers are there or not already if they are there it skips it 
                    "ecr:InitiateLayerUpload", ## Start uploading for a missing layer 
                    "ecr:UploadLayerPart", ## Sends teh layer's bytes in chunks
                    "ecr:CompleteLayerUpload", ## Finalize the layer upload
                    "ecr:PutImage" ##Published the image

                ]
                Resource = [
                    aws_ecr_repository.services["api"].arn, 
                    aws_ecr_repository.services["ui"].arn, 
                    aws_ecr_repository.services["worker"].arn 
                ]
            }
        ]
        
    })
  
}

resource "aws_iam_role_policy" "github-ecs-deploy" {
  name = "github-ecs_deploy"
  role = aws_iam_role.github_deploy.name
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
        {
            Effect = "Allow"
            Action = [
                ## Here task defintion never changes only what :latest points to changes
                "ecs:RegisterTaskDefinition", ## Register a new task definition revision that references the new ECR image tag. 
                "ecs:DescribeTaskDefinition" ## 
            ]

            Resource = ["*"]
        },
        {
            Effect = "Allow"
            Action = [
                "iam:PassRole" ## Giving permission to ecs to use the task roles that is used in each task definition 
            ]
            Resource = [
                    aws_iam_role.ecs_execution.arn, 
                    aws_iam_role.app_task.arn
                ]
        },
        {
            Effect = "Allow"
            Action = [
                "ecs:UpdateService", ## Creates the new task by replacing the old ones 
                "ecs:DescribeServices" ## Chceks how is the task creation going on ? 
            ]
            Resource = ["*"]
        }
    ]
  })
}

output "github_deploy_role_arn" {
  value = aws_iam_role.github_deploy.arn
}