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


class Main(newSchedWorkflow):

    def __init__(self, workflowargs):
        newSchedWorkflow.__init__(self, workflowargs)
        self._common_inputs_declared = False
        wf = self.wf
        wf.add_subworkflow("config0-hub:::aws::aws_ec2_server")
        wf.add_subworkflow("config0-hub:::mongodb::create_mongodb_pem")
        wf.add_subworkflow("config0-hub:::mongodb::create_mongodb_keyfile")
        wf.add_subworkflow("config0-hub:::mongodb::mongodb_replica_ubuntu")

    def _declare_common_inputs(self):
        # Jobs on the same instance share the generated username and password.
        if self._common_inputs_declared:
            return
        wf = self.wf
        wf.required("mongodb_cluster", types="str", tags="mongo_replica")
        wf.required("num_of_replicas", types="int", default="1")
        wf.required("ssh_key_name", types="str", tags="create_vm")
        wf.required("instance_profile_name", types="str", tags="create_vm")
        wf.required("managed_tag_key", types="str", tags="create_vm")
        wf.required("managed_tag_value", types="str", tags="create_vm")

        # selects the ssm_ec2_exec_eventbridge install the host orders run
        # through; tagged so it rides into mongodb_replica_ubuntu
        wf.required("install_name", types="str", tags="mongo_replica")
        wf.optional("ami", types="str", default="null")

        # pinned 2026-09-12 because mongod 8.0.x refused kernels 6.19+
        # (SERVER-121912). mongodb-org 9.0.4 exempts Ubuntu kernels
        # (SERVER-131779), so the pin moved to 20261211 on 2026-12-14;
        # unpin once a live run proves 9.0 on the newest noble image
        wf.optional(
            "ami_filter",
            types="str",
            default="ubuntu/images/hvm-ssd-gp3/ubuntu-noble-24.04-amd64-server-20261211",
        )
        wf.optional("ami_owner", default="099720109477")
        wf.optional(
            "aws_default_region",
            types="str",
            tags="create_vm,mongo_replica",
            default="us-east-1",
        )
        wf.optional("mongodb_username", types="str", tags="mongo_replica", default="_random")
        wf.optional("mongodb_password", types="str", tags="mongo_replica", default="_random")

        # each names a key of the run_definition's input variables that holds the
        # login; mongodb_replica_ubuntu reads the value, so no order carries it
        wf.optional("mongodb_username_key", types="str", tags="mongo_replica", default=None)
        wf.optional("mongodb_password_key", types="str", tags="mongo_replica", default=None)
        wf.optional("associate_public_ip_address", types="bool", tags="create_vm", default="false")
        wf.required("sg_id", tags="create_vm", default="null")
        wf.required("subnet_ids", tags="create_vm", default="null")
        wf.optional("instance_type", types="str", tags="create_vm", default="t3.micro")
        wf.optional("disksize", types="int", tags="create_vm", default="20")
        wf.optional("cloud_tags_hash", types="str", tags="create_vm", default="null")
        wf.optional("publish_to_saas", types="bool", default=True)
        wf.optional("volume_size", types="int", tags="create_vm", default=100)
        wf.optional("volume_mountpoint", types="str", tags="mongo_replica", default="/var/lib/mongodb")
        wf.optional("volume_fstype", types="str", tags="mongo_replica", default="xfs")
        self._common_inputs_declared = True

    def _set_hostname_base(self):
        wf = self.wf
        wf.vars.hostname_base = f"{wf.vars.mongodb_cluster}-replica"

    def run_pem(self):
        wf = self.wf
        self._declare_common_inputs()

        return wf.workflows.create_mongodb_pem.insert(
            display=True,
            arguments={"basename": wf.vars.mongodb_cluster}
        )

    def run_keyfile(self):
        wf = self.wf
        self._declare_common_inputs()

        return wf.workflows.create_mongodb_keyfile.insert(
            display=True,
            arguments={"basename": wf.vars.mongodb_cluster}
        )

    def _get_create_arguments(self):
        wf = self.wf
        arguments = wf.get_tagged_vars(tag="create_vm", output="dict")

        if wf.get_attr("ami"):
            arguments["ami"] = wf.vars.ami
        elif wf.get_attr("ami_filter") and wf.get_attr("ami_owner"):
            arguments["ami_filter"] = wf.vars.ami_filter
            arguments["ami_owner"] = wf.vars.ami_owner

        return arguments

    def run_create(self):
        wf = self.wf
        self._declare_common_inputs()
        self._set_hostname_base()

        wf.set_parallel()
        mongodb_hosts = []

        for num in range(int(wf.vars.num_of_replicas)):
            hostname = f"{wf.vars.hostname_base}-num-{num}".replace("_", "-")
            volume_name = (
                f"{hostname}-{wf.vars.volume_mountpoint}"
                .replace("/", "-")
                .replace(".", "-")
            )
            mongodb_hosts.append(hostname)

            arguments = self._get_create_arguments()
            arguments["hostname"] = hostname
            arguments["volume_name"] = volume_name  # ref 45304958324

            wf.workflows.aws_ec2_server.insert(
                display=True,
                arguments=arguments,
                automation_phase="infrastructure",
                human_description=f"Creating hostname {hostname} on EC2"
            )

        wf.unset_parallel(wait_all=True)

        arguments = wf.get_tagged_vars(
            tag="mongo_replica",
            output="dict"
        )
        arguments["mongodb_hosts"] = mongodb_hosts
        arguments["mongodb_data_dir"] = wf.vars.volume_mountpoint

        if wf.get_attr("publish_to_saas"):
            arguments["publish_to_saas"] = True

        return wf.workflows.mongodb_replica_ubuntu.insert(
            display=True,
            arguments=arguments,
            automation_phase="infrastructure",
            human_description="Configure the MongoDB replica members"
        )

    def run(self):
        self.add_job("pem")
        self.add_job("keyfile")
        self.add_job("create")

        return self.finalize_jobs()

    def schedule(self):
        sched = self.new_schedule()
        sched.job = "pem"
        sched.archive.run_timeout = 600
        sched.archive.timewait = 120
        sched.human_description = "Create and upload MongoDB PEM"
        sched.on_success = ["keyfile"]
        self.add_schedule()

        sched = self.new_schedule()
        sched.job = "keyfile"
        sched.archive.run_timeout = 600
        sched.archive.timewait = 120
        sched.human_description = "Create and upload MongoDB keyfile"
        sched.on_success = ["create"]
        self.add_schedule()

        sched = self.new_schedule()
        sched.job = "create"
        sched.archive.run_timeout = 2700
        sched.archive.timewait = 120
        sched.human_description = "Create MongoDB replica set"
        sched.conditions.dependency = ["pem", "keyfile"]
        self.add_schedule()

        return self.get_schedules()
