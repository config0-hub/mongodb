# MongoDB replica set on EC2

The `pem` and `keyfile` jobs create the TLS certificate and shared replica key
in that order. The `create` job launches the EC2 instances in parallel, then
waits for all of them before calling `mongodb_replica_ubuntu` to attach data
volumes and configure MongoDB 9.0 through SSM.

The caller supplies the `instance_profile_name`, `managed_tag_key`, and `managed_tag_value` promoted by the `ssm_ec2_exec_eventbridge_install` resource record. The EC2 workflow records those values on every server so host orders can target the instance through SSM.

By default the workflow generates an admin username and password. To supply your
own, reference an input-variable set under `inputvars:` in `config0.yaml`.
Set `mongodb_username_key` and `mongodb_password_key` to the key names in that
set. The host orders use secret references instead of the login values.
A missing or empty value stops the install.

## Variables

### Required Variables

| Name | Description | Default |
|------|-------------|---------|
| mongodb_cluster | MongoDB cluster name | &nbsp; |
| ssh_key_name | EC2 key pair required by mongodb_replica_on_ec2. SSM handles configuration. | &nbsp; |
| instance_profile_name | Instance profile promoted by the SSM engine install record | &nbsp; |
| managed_tag_key | Managed tag key promoted by the SSM engine install record | &nbsp; |
| managed_tag_value | Managed tag value promoted by the SSM engine install record | &nbsp; |
| install_name | Name of the `ssm_ec2_exec_eventbridge_install` record the host orders run through | &nbsp; |
| sg_id | Security group ID | `null` |
| subnet_ids | Subnet ID list | `null` |

### Optional Variables

| Name | Description | Default |
|------|-------------|---------|
| num_of_replicas | Total number of members, including the primary | `1` |
| ami | AMI ID. Takes precedence over the filter and owner. | `null` |
| ami_filter | Ubuntu Noble AMI filter | `ubuntu/images/hvm-ssd-gp3/ubuntu-noble-24.04-amd64-server-20261211` |
| ami_owner | Canonical Ubuntu AMI owner | `099720109477` |
| aws_default_region | Default AWS region | `us-east-1` |
| mongodb_username | MongoDB admin username | `_random` |
| mongodb_password | MongoDB admin password | `_random` |
| mongodb_username_key | Key of the run_definition's input-variable set that holds the admin username; replaces `mongodb_username` | `null` |
| mongodb_password_key | Key of the run_definition's input-variable set that holds the admin password; replaces `mongodb_password` | `null` |
| associate_public_ip_address | Associate public IP address with instance | `false` |
| instance_type | EC2 instance type | `t3.micro` |
| disksize | Root disk size in GiB | `20` |
| cloud_tags_hash | Resource tags for the cloud provider | `null` |
| publish_to_saas | Publish settings and private IPs to the Config0 run page | `true` |
| volume_size | Data volume size in GiB | `100` |
| volume_mountpoint | Data volume mount path | `/var/lib/mongodb` |
| volume_fstype | Data volume filesystem | `xfs` |

## Dependencies

### Subworkflows

- `config0-hub:::aws::aws_ec2_server`
- `config0-hub:::mongodb::create_mongodb_pem`
- `config0-hub:::mongodb::create_mongodb_keyfile`
- `config0-hub:::mongodb::mongodb_replica_ubuntu`

## License

Copyright (C) 2025 Gary Leong <gary@config0.com>

This program is free software: you can redistribute it and/or modify it under the terms of the GNU General Public License as published by the Free Software Foundation, version 3 of the License.
