# Create a MongoDB replica set keyfile

`create_keys` runs in `create` mode and records a `symmetric_key` named
`<basename>_keyfile`. Replica set members use the shared key to authenticate
to one another.

## Variables

### Required
| Name | Description | Default |
|------|-------------|---------|
| basename | MongoDB cluster name used to look up the keyfile | &nbsp; |

## Dependencies

### Scripts
- [config0-hub:::mongodb::create_keys](http://config0.http.redirects.s3-website-us-east-1.amazonaws.com/assets/scripts/config0-hub/mongodb/create_keys/default)

## License
<pre>
Copyright (C) 2025 Gary Leong <gary@config0.com>

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation, version 3 of the License.
</pre>
