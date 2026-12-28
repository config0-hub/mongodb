"""
# Copyright (C) 2025 Gary Leong <gary@config0.com>
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.
"""


def _get_mongodb_pem(workflow):
    lookup = {
        "must_exists": True,
        "resource_type": "ssl_pem_combined",
        "provider": "openssl",
        "name": f"{workflow.mongodb_cluster}.pem",
        "serialize_fields": ["contents"]
    }
    return workflow.get_resource(**lookup)["contents"]


# Lookup the keyfile needed for secure MongoDB replication.
def _get_mongodb_keyfile(workflow):
    lookup = {
        "must_exists": True,
        "provider": "openssl",
        "resource_type": "symmetric_key",
        "name": f"{workflow.mongodb_cluster}_keyfile",
        "serialize_fields": ["contents"]
    }
    return workflow.get_resource(**lookup)["contents"]


def _get_mongodb_hosts(workflow):
    private_ips = []
    mongodb_hosts_info = []

    lookup = {
        "must_exists": True,
        "must_be_one": True,
        "resource_type": "server"
    }

    for mongodb_host in workflow.to_list(workflow.mongodb_hosts):
        lookup["hostname"] = mongodb_host
        host_info = list(workflow.get_resource(**lookup))[0]

        # ref 45304958324
        volume_name = (
            f"{mongodb_host}-{workflow.volume_mountpoint}"
            .replace("/", "-")
            .replace(".", "-")
        )
        host_info["volume_name"] = volume_name
        host_info["hostname"] = mongodb_host
        mongodb_hosts_info.append(host_info)

        workflow.logger.debug(
            f'MongoDB hostname {mongodb_host}, private IP "{host_info["private_ip"]}"'
        )

        if host_info["private_ip"] not in private_ips:
            private_ips.append(host_info["private_ip"])

    return mongodb_hosts_info, private_ips


# The root login argument each key argument fills from the run_definition's
# resolved input variables.
LOGIN_KEYS = {
    "mongodb_username": "mongodb_username_key",
    "mongodb_password": "mongodb_password_key",
}


def _set_login_from_inputvars(workflow):
    """Fill mongodb_username / mongodb_password from the run_definition's input
    variables when their key argument names a key of them; otherwise the
    argument's own value stays (_random by default). The error never echoes
    the key argument: a literal credential passed by mistake stays out of
    the log."""
    for login, key in LOGIN_KEYS.items():
        if not workflow.get_attr(key):
            continue
        value = workflow.inputvars.get(workflow.get_attr(key))
        if not value:
            raise ValueError(f"{key} names no key of the Run Workflow's input variables")
        workflow.set_variable(login, value)


def _mongodb_env_vars(workflow, private_ips):
    return {
        "METHOD": "create",
        "ANS_VAR_mongodb_pem": "secret:::mongodb_pem",
        "ANS_VAR_mongodb_keyfile": "secret:::mongodb_keyfile",
        "ANS_VAR_mongodb_port": workflow.mongodb_port,
        "ANS_VAR_mongodb_dbpath": workflow.mongodb_data_dir,
        "ANS_VAR_mongodb_storage_engine": workflow.mongodb_storage_engine,
        "ANS_VAR_mongodb_bind_ip": workflow.mongodb_bind_ip,
        "ANS_VAR_mongodb_logpath": workflow.mongodb_logpath,
        "ANS_VAR_mongodb_username": "secret:::mongodb_username",
        "ANS_VAR_mongodb_password": "secret:::mongodb_password",
        "ANS_VAR_mongodb_primary_ip": private_ips[0],
        "ANS_VAR_mongodb_secondary_ips": workflow.serialize(
            private_ips[1:],
            b64=False
        )
    }


def run(workflowargs):
    import json

    workflow = newWorkflow(workflowargs)

    workflow.parse.add_required(key="mongodb_hosts")
    workflow.parse.add_required(key="mongodb_cluster")
    workflow.parse.add_required(key="aws_default_region")
    # selects the ssm_ec2_exec_eventbridge install the host orders run through
    workflow.parse.add_required(key="install_name")

    workflow.parse.add_optional(key="mongodb_username", default="_random")
    workflow.parse.add_optional(key="mongodb_password", default="_random")
    # each names a key of the run_definition's input variables that holds the login
    workflow.parse.add_optional(key="mongodb_username_key", types="str", default=None)
    workflow.parse.add_optional(key="mongodb_password_key", types="str", default=None)
    workflow.parse.add_optional(key="mongodb_data_dir", default="/var/lib/mongodb")
    workflow.parse.add_optional(key="mongodb_storage_engine", default="wiredTiger")
    workflow.parse.add_optional(key="mongodb_port", default="27017")
    workflow.parse.add_optional(key="mongodb_bind_ip", default="0.0.0.0")
    workflow.parse.add_optional(key="mongodb_logpath", default="/var/log/mongodb/mongod.log")
    workflow.parse.add_optional(key="publish_creds", types="bool", default=False)
    workflow.parse.add_optional(key="publish_to_saas", default="null")
    workflow.parse.add_optional(key="volume_mountpoint", default="/var/lib/mongodb")
    workflow.parse.add_optional(key="volume_fstype", default="xfs")
    workflow.parse.add_optional(key="device_name", default="/dev/xvdc")
    workflow.parse.add_optional(key="cloud_tags_hash", default="null")

    workflow.add_subworkflow("config0-hub:::aws_storage::ebs_volume_attach")

    workflow.add_hostgroups("config0-hub:::aws_storage::config_vol", "config_vol")
    workflow.add_hostgroups(
        "config0-hub:::mongodb::ubuntu_vendor_setup",
        "ubuntu_vendor_setup"
    )
    workflow.add_hostgroups(
        "config0-hub:::mongodb::ubuntu_vendor_init_replica",
        "ubuntu_vendor_init_replica"
    )

    workflow.init_variables()
    workflow.init_hostgroups()
    workflow.init_subworkflows()

    _set_login_from_inputvars(workflow)

    mongodb_pem = _get_mongodb_pem(workflow)
    mongodb_keyfile = _get_mongodb_keyfile(workflow)
    mongodb_hosts_info, private_ips = _get_mongodb_hosts(workflow)

    workflow.add_secret(name="mongodb_pem", value=mongodb_pem)
    workflow.add_secret(name="mongodb_keyfile", value=mongodb_keyfile)
    workflow.add_secret(name="mongodb_username", value=workflow.mongodb_username)
    workflow.add_secret(name="mongodb_password", value=workflow.mongodb_password)

    workflow.set_parallel()

    for host_info in mongodb_hosts_info:
        overide_values = {
            "device_name": workflow.device_name,
            "aws_default_region": workflow.aws_default_region,
            "volume_name": host_info["volume_name"],
            "hostname": host_info["hostname"]
        }

        if workflow.get_attr("cloud_tags_hash"):
            overide_values["cloud_tags_hash"] = workflow.cloud_tags_hash

        workflow.ebs_volume_attach.insert(
            display=None,
            overide_values=overide_values,
            automation_phase="infrastructure",
            human_description="Attach the MongoDB EBS volume"
        )

    workflow.unset_parallel(wait_all=True)
    workflow.set_parallel()

    for host_info in mongodb_hosts_info:
        workspace_id = workflow.random_id(size=10)
        env_vars = {
            "METHOD": "create",
            "ANS_VAR_fstype": workflow.volume_fstype,
            "ANS_VAR_mountpoint": workflow.volume_mountpoint,
            "ANS_VAR_exec_ymls": (
                "entry_point/20-format.yml,entry_point/30-mount.yml"
            )
        }

        workflow.add_groups_to_host(
            display=True,
            human_description=(
                f"Format and mount the MongoDB volume on {host_info['hostname']}"
            ),
            env_vars=json.dumps(env_vars),
            workspace_id=workspace_id,
            automation_phase="infrastructure",
            hostname=host_info["hostname"],
            install_name=workflow.install_name,
            groups=workflow.config_vol
        )

    workflow.unset_parallel(wait_all=True)

    base_env_vars = _mongodb_env_vars(
        workflow,
        private_ips
    )
    mongodb_groups = [
        workflow.ubuntu_vendor_setup,
        workflow.ubuntu_vendor_init_replica
    ]
    host_workspace_ids = {
        host_info["hostname"]: workflow.random_id(size=10)
        for host_info in mongodb_hosts_info
    }

    workflow.set_parallel()

    for host_info in mongodb_hosts_info:
        workspace_id = host_workspace_ids[host_info["hostname"]]
        env_vars = base_env_vars.copy()
        env_vars["ANS_VAR_exec_ymls"] = "entry_point/20-mongo-setup.yml"

        workflow.add_groups_to_host(
            display=True,
            human_description=f"Install MongoDB on {host_info['hostname']}",
            env_vars=json.dumps(env_vars),
            workspace_id=workspace_id,
            automation_phase="infrastructure",
            hostname=host_info["hostname"],
            install_name=workflow.install_name,
            groups=mongodb_groups
        )

    workflow.unset_parallel(wait_all=True)

    primary_exec_ymls = ["entry_point/30-mongo-init-replica.yml"]
    if private_ips[1:]:
        primary_exec_ymls.append("entry_point/40-mongo-add-slave-replica.yml")

    primary_hostname = mongodb_hosts_info[0]["hostname"]
    workspace_id = host_workspace_ids[primary_hostname]
    env_vars = base_env_vars.copy()
    env_vars["ANS_VAR_exec_ymls"] = ",".join(primary_exec_ymls)

    workflow.add_groups_to_host(
        display=True,
        human_description="Initialize the MongoDB replica set",
        env_vars=json.dumps(env_vars),
        workspace_id=workspace_id,
        automation_phase="infrastructure",
        hostname=primary_hostname,
        install_name=workflow.install_name,
        groups=mongodb_groups
    )

    if workflow.get_attr("publish_to_saas"):
        publish_vars = {
            "mongodb_cluster": workflow.mongodb_cluster,
            "mongodb_port": workflow.mongodb_port,
            "mongodb_data_dir": workflow.mongodb_data_dir,
            "mongodb_storage_engine": workflow.mongodb_storage_engine,
            "mongodb_bind_ip": workflow.mongodb_bind_ip,
            "mongodb_logpath": workflow.mongodb_logpath,
            "mongodb_private_ips": ",".join(private_ips)
        }

        if workflow.get_attr("publish_creds"):
            publish_vars["mongodb_username"] = workflow.mongodb_username
            publish_vars["mongodb_password"] = workflow.mongodb_password

        workflow.output_to_ui(publish_vars)

    return workflow.get_results()
