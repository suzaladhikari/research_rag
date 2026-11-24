### Defining ALB 
resource "aws_lb" "research_rag" {
  name = "research-rag-alb" ## Name for the alb 
  internal = false 
  load_balancer_type = "application" ## Load balancer => Application Load Balancer

  subnets = [aws_subnet.public[*].id] ## Which subnet does it belong to 
  security_groups = [aws_security_group.alb.id] ## Security group it belongs to 
}