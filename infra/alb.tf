### Defining ALB 
resource "aws_alb" "research-rag" {
  name = "research-rag-alb" ## Name for the alb 
  internal = false 
  load_balancer_type = "application" 

  subnets = [aws_subnet.public[0].id] ## Which subnet does it belong to 
  security_groups = [aws_security_group.alb.id] ## Security group it belongs to 
}