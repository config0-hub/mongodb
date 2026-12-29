# Configure a MongoDB replica set on Ubuntu

The workflow looks up `<mongodb_cluster>.pem` and `<mongodb_cluster>_keyfile`.
It attaches the EBS volumes, formats and mounts them, then installs MongoDB 9.0.
Each stage runs across all hosts in parallel and waits for all hosts to finish.
The SSM executor runs Ansible locally on each host.

The first host in `mongodb_hosts` initializes the replica set and adds the
remaining hosts as secondaries.

## Variables

### Required Variables

| Name | Description | Default |
|------|-------------|---------|
| mongodb_hosts | MongoDB EC2 hostnames | &nbsp; |
| mongodb_cluster | MongoDB cluster name | &nbsp; |
| aws_default_region | AWS region containing the hosts and volumes | &nbsp; |
| install_name | Name of the `ssm_ec2_exec_eventbridge_install` record the host orders run through | &nbsp; |

### Optional Variables

| Name | Description | Default |
|------|-------------|---------|
| mongodb_username | MongoDB admin username | `_random` |
| mongodb_password | MongoDB admin password | `_random` |
| mongodb_username_key | Key of the run_definition's input-variable set that holds the admin username; replaces `mongodb_username` | `null` |
| mongodb_password_key | Key of the run_definition's input-variable set that holds the admin password; replaces `mongodb_password` | `null` |
| mongodb_data_dir | MongoDB data directory | `/var/lib/mongodb` |
| mongodb_storage_engine | MongoDB storage engine | `wiredTiger` |
| mongodb_port | MongoDB port | `27017` |
| mongodb_bind_ip | MongoDB bind address | `0.0.0.0` |
| mongodb_logpath | MongoDB log path | `/var/log/mongodb/mongod.log` |
| publish_creds | Include the admin username and password in run output when `publish_to_saas` is enabled, even for credentials supplied through input variables | `false` |
| publish_to_saas | Show the MongoDB settings and private IPs on the run page | `null` |
| volume_mountpoint | Data volume mount path | `/var/lib/mongodb` |
| volume_fstype | Data volume filesystem | `xfs` |
| device_name | Requested EBS attachment device | `/dev/xvdc` |
| cloud_tags_hash | Resource tags for the cloud provider | `null` |

## Dependencies

### Subworkflows

- `config0-hub:::aws_storage::ebs_volume_attach`

### Hostgroups

- `config0-hub:::aws_storage::config_vol`
- `config0-hub:::mongodb::ubuntu_vendor_setup`
- `config0-hub:::mongodb::ubuntu_vendor_init_replica`

## License

Copyright (C) 2025 Gary Leong <gary@config0.com>

This program is free software: you can redistribute it and/or modify it under the terms of the GNU General Public License as published by the Free Software Foundation, version 3 of the License.
