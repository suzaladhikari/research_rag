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
  port = 8501  ##Sends the request through port 8501
  protocol = "HTTP" ## Using http protocol
  vpc_id = aws_vpc.main.id  ##Belongs to which vpc 
  target_type = "ip"
  health_check { 
    path = "/_stcore/health"
    matcher= "200"
  }
}

###Here health check is done to make sure that the task is up and running, the port 8501 is not blocked, if such thing happens then the check fails. A 200 score means Streamlit is up and reachable from ALB. 

resource "aws_lb_listener" "http" {
  load_balancer_arn = aws_lb.research_rag.arn  ## Which load balancer does it belong to 
  port = 80 ## Which port does it take the information on 
  protocol = "HTTP" ## Through which protocol 

  default_action { ## What to do when the alb gives the load
    type = "forward" ## Forward it to 
    target_group_arn = aws_lb_target_group.ui.arn 
  }
}

output "alb_dns_name" {
  value = aws_lb.research_rag.dns_name
}