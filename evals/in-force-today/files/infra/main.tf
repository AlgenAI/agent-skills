provider "aws" {
  region = "us-east-1"
}

resource "aws_cloudwatch_log_group" "api" {
  name              = "/clinic/api"
  retention_in_days = 14
}

resource "aws_db_instance" "patients" {
  identifier        = "clinic-patients"
  engine            = "postgres"
  instance_class    = "db.t3.micro"
  storage_encrypted = true
}
