# Create a MongoDB TLS certificate and key

`create_keys` runs in `create_ssl_combined` mode. It combines the self-signed
certificate and private key in one PEM file and records an `ssl_pem_combined`
resource named `<basename>.pem`.

## Variables

### Required

| Name | Description | Default |
|------|-------------|---------|
| basename | MongoDB cluster name used to look up the PEM file | &nbsp; |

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
