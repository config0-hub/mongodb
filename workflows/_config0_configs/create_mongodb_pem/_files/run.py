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

def run(workflowargs):
    """Create MongoDB SSL keys."""
    import json

    # Instantiate authoring workflow
    workflow = newWorkflow(workflowargs)
    workflow.archive.run_timeout = 600

    # Add default variables
    workflow.parse.add_required(key="basename")

    # Add script dependencies
    workflow.add_script('config0-hub:::mongodb::create_keys', 'create_keys')

    # Initialize
    workflow.init_variables()
    workflow.init_scripts()

    env_vars = {
        "NAME": workflow.basename,
        "SSL_OP": "create_ssl_combined"
    }

    inputargs = {
        "display": True,
        "human_description": 'Create mongodb.pem for MongoDB SSL',
        "env_vars": json.dumps(env_vars)
    }

    workflow.create_keys.resource_exec(**inputargs)

    return workflow.get_results()
