### Defining the cloud logs 
### Here creating an individual cloud logs for each service 

resource "aws_cloudwatch_log_group" "api" {
  name = "/ecs/research-rag-api"
  retention_in_days = 7
}
data "aws_secretsmanager_secret" "gemini" {
    name = "research-rag/gemini"
}
### Task definition is all about the settings for ecs to run the ecr images
resource "aws_ecs_task_definition" "api" { ## Setting up the task definition for the api 
    family = "research-rag-api" ## Name of the task 
    network_mode = "awsvpc" ## Gives tasks its own ip address and network interface 
    requires_compatibilities = ["FARGATE"] ## This task must be compatible with Fargate

    cpu = "256"  ## 0.25 vCPU 
    memory = "512" ## 512 MiB 

    execution_role_arn =  aws_iam_role.ecs_execution.arn  
    task_role_arn = aws_iam_role.app_task.arn 
    container_definitions = jsonencode([{
        name = "api-container" ## Name of the contianer after the container is created from ECS 
        image = "${aws_ecr_repository.services["api"].repository_url}:latest" ## This is the image that will run 
        portMappings = [ ## This tells the ECS which port the container will receive the network traffic on
            {containerPort = 8000, protocol = "tcp", name = "api-port", appProtocol = "http"}
        ]
                environment = [
            { name = "DB_HOST", value = aws_db_instance.pg.address },
            { name = "DB_NAME", value = "rag_db" },
            { name = "DB_USER", value = "rag_admin" },
            { name  = "SQS_URL",value = aws_sqs_queue.retrieve.url},
            {name = "BUCKET_NAME", value = aws_s3_bucket.uploads.bucket}
        ]
        secrets = [
        {
            name      = "DB_PASSWORD"
            valueFrom = "${aws_db_instance.pg.master_user_secret[0].secret_arn}:password::"
        },
        {
            name      = "GEMINI_API_KEY"
            valueFrom = "${data.aws_secretsmanager_secret.gemini.arn}:GEMINI_API_KEY::"
        }
        ]
        ### Setting up the log Configuration details
        logConfiguration = {
        logDriver = "awslogs"
        options = {
            "awslogs-group" = aws_cloudwatch_log_group.api.name ## The name of the log group to put the task on
            "awslogs-region" = var.aws_region
            "awslogs-stream-prefix" = "api"

        }}

    }])

}
### way to access gemini secrets 

### Creating the cloudwatch logs for the ui 
resource "aws_cloudwatch_log_group" "ui" {
  name = "research-rag-ui"
  retention_in_days = 7
}

resource "aws_ecs_task_definition" "ui" {
    family = "research-rag-ui"
    network_mode = "awsvpc" ## Gives tasks its own ip address and network interface 
    requires_compatibilities = ["FARGATE"] ## This task must be compatible with Fargate
    cpu = "256"  ## 0.25 vCPU 
    memory = "512" ## 512 MiB 
    execution_role_arn = aws_iam_role.ecs_execution.arn


    container_definitions = jsonencode([{
        name = "ui-conatiner" ## Name of the container after the conatiner is created for the ecs 
        image = "${aws_ecr_repository.services["ui"].repository_url}:latest" ## This is the image that will run 
        portMappings = [{containerPort = 8501, protocol = "tcp"}]
            ## adding the logo configuraiton 
        environment = [{name = "API_URL", value = "http://10.0.11.134:8000"}]
        logConfiguration = {
        logDriver = "awslogs"
        options = {
            "awslogs-group" = aws_cloudwatch_log_group.ui.name ## The name of the log group to put the task on
            "awslogs-region" = var.aws_region
            "awslogs-stream-prefix" = "ui"

        }}
    }])

}

## Creating cloudlogs for worker 
resource "aws_cloudwatch_log_group" "worker" {
  name = "research-rag-worker"
  retention_in_days = 7
}
resource "aws_ecs_task_definition" "worker" {
    family = "research-rag-worker"
    network_mode = "awsvpc" ## Gives tasks its own ip address and network interface 
    requires_compatibilities = ["FARGATE"] ## This task must be compatible with Fargate
    cpu = "256"  ## 0.25 vCPU 
    memory = "512" ## 512 MiB 
    execution_role_arn = aws_iam_role.ecs_execution.arn
    task_role_arn = aws_iam_role.app_task.arn 
    container_definitions = jsonencode([{
        name = "worker-conatiner" ## Name of the container after the conatiner is created for the ecs 
        image = "${aws_ecr_repository.services["worker"].repository_url}:latest" ## This is the image that will run 
            ## adding the logo configuraiton 
        environment = [
            { name = "DB_HOST", value = aws_db_instance.pg.address },
            { name = "DB_NAME", value = "rag_db" },
            { name = "DB_USER", value = "rag_admin" },
            { name  = "SQS_URL",value = aws_sqs_queue.retrieve.url},
            {name = "BUCKET_NAME", value = aws_s3_bucket.uploads.bucket}
        ]
        secrets = [{ name = "DB_PASSWORD", valueFrom = "${aws_db_instance.pg.master_user_secret[0].secret_arn}:password::" }]
        logConfiguration = {
        logDriver = "awslogs"
        options = {
            "awslogs-group" = aws_cloudwatch_log_group.worker.name ## The name of the log group to put the task on
            "awslogs-region" = var.aws_region
            "awslogs-stream-prefix" = "worker"

        }}
    }])

}
### Creating cluster to store the task and services
resource "aws_ecs_cluster" "family_cluster" {
    name = "research-rag" ## Name of the cluster thats going to be created 
}

resource "aws_ecs_service" "api" {
    name = "research-rag-api" ## Name of the service that controlls the api conatiner once created 
    cluster = aws_ecs_cluster.family_cluster.arn ## Which cluster does the service belong to 
    task_definition = aws_ecs_task_definition.api.arn ## Which task definition
    launch_type = "FARGATE" ## Uses fargate to launch the 
    desired_count = 1

    ## Setting up the network configuration 
    network_configuration {
      subnets = [aws_subnet.private[0].id]## Subnet it belongs to 
      security_groups = [aws_security_group.api.id]
    }

    ### Creating the serivce connection where on clicking the url will give an access to api 
    service_connect_configuration {
      enabled = true 
      namespace = aws_service_discovery_http_namespace.rag.arn ### This will be the part of the service discovery https 

      ## Type of service 
      service {
        port_name = "api-port" ## It forwards the incoing requests to the container port identified by api-port , it should match the name with the port assigned in the task definition 
        discovery_name = "api" ## name under which ECS registers the service 
        client_alias { ## Defining actual address where the streamlit will use to communicate 
          dns_name = "api" 
          port = 8000
        }
      }
    }
}

resource "aws_ecs_service" "ui" {
    name = "research-rag-ui" ## This will be the research rag ui 
    cluster = aws_ecs_cluster.family_cluster.arn 
    task_definition = aws_ecs_task_definition.ui.arn 
    launch_type = "FARGATE"
    desired_count = 1
    network_configuration {
      subnets = [aws_subnet.private[0].id]
      security_groups = [aws_security_group.ui.id]
    }
    load_balancer { ### Registers each running UI task's private IP and port in the aws_lb_target_group.ui
      target_group_arn = aws_lb_target_group.ui.arn 
      container_name = "ui-conatiner"
      container_port = 8501 
    }
    service_connect_configuration {
      enabled = true 
      namespace = aws_service_discovery_http_namespace.rag.arn 
    }

}
resource "aws_ecs_service" "worker" {
    name = "research-rag-worker" ## This will be the research rag ui 
    cluster = aws_ecs_cluster.family_cluster.arn 
    task_definition = aws_ecs_task_definition.worker.arn 
    launch_type = "FARGATE"
    desired_count = 1
    network_configuration {
      subnets = [aws_subnet.private[0].id]
      security_groups = [aws_security_group.worker.id]
    }

}