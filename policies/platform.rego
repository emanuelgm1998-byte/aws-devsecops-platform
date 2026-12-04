package main

import rego.v1

deny contains "ECS requires an immutable image digest" if {
    input.enable_ecs == true
    not regex.match("^sha256:[0-9a-f]{64}$", input.image_digest)
}

deny contains "Managed NAT or private endpoints require a managed VPC" if {
    object.get(input, "create_vpc", false) != true
    options := [object.get(input, "enable_nat_gateway", false), object.get(input, "enable_vpc_endpoints", false)]
    true in options
}

deny contains "An application load balancer requires an ACM TLS certificate" if {
    input.enable_load_balancer == true
    input.certificate_arn == ""
}

deny contains "A container image must run under a numeric non-root user" if {
    some stage in input
    is_array(stage)
    some instruction in stage
    instruction.Cmd == "user"
    not regex.match("^[1-9][0-9]*(:[1-9][0-9]*)?$", instruction.Value[0])
}
