# MongoDB authoring assets

The MongoDB execgroups install MongoDB 9.0 from its native Ubuntu Noble repository.
Ansible runs on each replica member in localhost mode through the SSM execution engine.
The Ansible wrapper installs `ansible-core` if needed and runs the playbooks in
`ANS_VAR_exec_ymls` in order. The `ANS_VAR_*` variables supply member addresses,
replica roles and the base64-encoded keyfile and PEM contents.

`create_mongodb_keyfile` and `create_mongodb_pem` call
`scripts/_config0_configs/_bin/create_keys`. The first workflow creates a shared
replica key. The second creates a combined TLS certificate and private key.
