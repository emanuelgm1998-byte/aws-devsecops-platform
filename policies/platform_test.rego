package main

import rego.v1

test_mutable_image_is_denied if {
    deny["ECS requires an immutable image digest"] with input as {"enable_ecs": true, "image_digest": "latest"}
}

test_digest_is_permitted if {
    candidate := "sha256:0000000000000000000000000000000000000000000000000000000000000000"
    count(deny) == 0 with input as {"enable_ecs": true, "image_digest": candidate}
}

test_nat_requires_vpc if {
    count(deny) == 1 with input as {"enable_nat_gateway": true, "enable_vpc_endpoints": false}
}

test_alb_requires_tls if {
    count(deny) == 1 with input as {"enable_load_balancer": true, "certificate_arn": ""}
}
