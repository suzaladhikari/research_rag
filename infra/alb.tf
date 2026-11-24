### Defining ALB 
resource "aws_lb" "research_rag" {
  name = "research-rag-alb" ## Name for the alb 
  internal = false 
  load_balancer_type = "application" ## Load balancer => Application Load Balancer

  subnets = [aws_subnet.public[*].id] ## Which subnet does it belong to 
  security_groups = [aws_security_group.alb.id] ## Security group it belongs to 
}

## Connceting the alb to the ui 
### Since alb talks directly with the ui we are creating a connection directly to theui 
resource "aws_lb_target_group" "ui" {
  name = "research-rag-ui" ## Name of the target group in AWS
  port = 8501 
  protocol = "HTTP"
  
}