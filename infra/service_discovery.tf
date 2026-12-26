resource "aws_service_discovery_http_namespace" "rag" {
    name = "research-rag"
    description = "Internal communication between ECS services"
}
