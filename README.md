# GrimoireLab Toolkit [![Build Status](https://github.com/chaoss/grimoirelab-toolkit/workflows/tests/badge.svg)](https://github.com/chaoss/grimoirelab-toolkit/actions?query=workflow:tests+branch:main+event:push) [![Coverage Status](https://img.shields.io/coveralls/chaoss/grimoirelab-toolkit.svg)](https://coveralls.io/r/chaoss/grimoirelab-toolkit?branch=main)

Toolkit of common functions used across GrimoireLab projects.

This package provides a library composed by functions widely used in other
GrimoireLab projects. These function deal with date handling, introspection,
URIs/URLs, among other topics.

## Requirements

 * Python >= 3.11

You will also need some other libraries for running the tool, you can find the
whole list of dependencies in [pyproject.toml](pyproject.toml) file.

## Installation

There are several ways to install GrimoireLab Toolkit on your system: packages or source 
code using Poetry or pip.

### PyPI

GrimoireLab Toolkit can be installed using pip, a tool for installing Python packages. 
To do it, run the next command:
```
$ pip install grimoirelab-toolkit
```

### Source code

To install from the source code you will need to clone the repository first:
```
$ git clone https://github.com/chaoss/grimoirelab-toolkit
$ cd grimoirelab-toolkit
```

Then use pip or Poetry to install the package along with its dependencies.

#### Pip
To install the package from local directory run the following command:
```
$ pip install .
```
In case you are a developer, you should install GrimoireLab Toolkit in editable mode:
```
$ pip install -e .
```

#### Poetry
We use [poetry](https://python-poetry.org/) for dependency management and 
packaging. You can install it following its [documentation](https://python-poetry.org/docs/#installation).
Once you have installed it, you can install GrimoireLab Toolkit and the dependencies in 
a project isolated environment using:
```
$ poetry install
```
To spawn a new shell within the virtual environment use:
```
$ poetry shell
```
In Poetry 2, use:
```
$ eval $(poetry env activate)
```

## Credential Manager Library

This is a module made to retrieve credentials from different secrets management systems like Bitwarden.
It accesses the secrets management service, looks for the desired credential and returns it in String form.

To use the module in your python code

### Bitwarden

```
from grimoirelab_toolkit.credential_manager import BitwardenManager


# Instantiate the Bitwarden manager using the api credentials for login
bw_manager = BitwardenManager("your_client_id", "your_client_secret", "your_master_password")

# Login
bw_manager.login()

# Retrieve a secret from Bitwarden
username = bw_manager.get_secret("github")
password = bw_manager.get_secret("elasticsearch")

# Logout
bw_manager.logout()
```


#### Response format

When calling `get_secret(item_name)`, the method returns a JSON object with the following structure:

_NOTE: the parameter "item_name" corresponds with the field "name" of the json. That's the name of the item._
(in this case, GitHub)


##### Example Response

  ```json
  {
    "passwordHistory": [
      {
        "lastUsedDate": "2024-11-05T10:27:18.411Z",
        "password": "previous_password_value_1"
      },
      {
        "lastUsedDate": "2024-11-05T09:20:06.512Z",
        "password": "previous_password_value_2"
      }
    ],
    "revisionDate": "2025-05-11T14:40:19.456Z",
    "creationDate": "2024-10-30T18:56:41.023Z",
    "object": "item",
    "id": "91300380-620f-4707-8de1-b21901383315",
    "organizationId": null,
    "folderId": null,
    "type": 1,
    "reprompt": 0,
    "name": "GitHub",
    "notes": null,
    "favorite": false,
    "fields": [
      {
        "name": "api-token",
        "value": "TOKEN"
        "type": 0,
        "linkedId": null
      },
      {
        "name": "api_key",
        "value": "APIKEY",
        "type": 0,
        "linkedId": null
      }
    ],
    "login": {
      "uris": [],
      "username": "your_username",
      "password": "your_password",
      "totp": null,
      "passwordRevisionDate": "2024-11-05T10:27:18.411Z"
    },
    "collectionIds": [],
    "attachments": []
  }
```

  Field Descriptions

  - passwordHistory: Array of previously used passwords with timestamps
  - revisionDate: Last modification timestamp (ISO 8601 format)
  - creationDate: Item creation timestamp (ISO 8601 format)
  - object: Always "item" for credential items
  - id: Unique identifier for this item
  - organizationId: Organization ID if shared, null for personal items
  - folderId: Folder ID if organized, null otherwise
  - type: Item type (1 = login, 2 = secure note, 3 = card, 4 = identity)
  - name: Display name of the credential item (name used as argument in get_secret())
  - notes: Optional notes field
  - favorite: Boolean indicating if item is favorited
  - fields: Array of custom fields with name-value pairs
    - name: Field name
    - value: Field value (can contain secrets)
    - type: Field type (0 = text, 1 = hidden, 2 = boolean)
  - login: Login credentials object
    - username: Login username
    - password: Login password
    - totp: TOTP secret for 2FA (if configured)
    - uris: Array of associated URIs/URLs
    - passwordRevisionDate: Last password change timestamp
  - collectionIds: Array of collection IDs this item belongs to
  - attachments: Array of file attachments

#### Session isolation

Each `BitwardenManager` instance creates its own temporary directory and
sets the `BITWARDENCLI_APPDATA_DIR` environment variable to point to it.
This means multiple instances can run in parallel without sharing login
state or session keys. The `HOME` variable is also forwarded so the CLI
can resolve paths correctly. The temporary directory is cleaned up
automatically when `logout()` is called.

The module uses the [Bitwarden CLI](https://bitwarden.com/help/cli/) to interact with Bitwarden.

### HashiCorp Vault


#### Installing the dependency

This module uses hvac library, which is set as optional module in pyproject.toml.

 1. From PyPI (pip): pip install "grimoirelab-toolkit[hashicorp-manager]"
 2. From the repository, for development (Poetry): poetry install -E hashicorp-manager


#### Example use

```python
from grimoirelab_toolkit.credential_manager.hc_manager import HashicorpManager


# Instantiate the HashiCorp Vault manager using the vault URL and token
# The certificate can be a boolean (True/False) or a path to a CA bundle file
hc_manager = HashicorpManager("https://vault.example.com", "your_token", certificate=True)

# Retrieve a secret from HashiCorp Vault
github_secret = hc_manager.get_secret("github")
elasticsearch_secret = hc_manager.get_secret("elasticsearch")
```

Secrets are read from a KV version 2 secrets engine. By default, the
engine mounted at `secret` is used, so `get_secret("github")` reads the
secret `secret/github`. Use the `mount_point` parameter to read secrets
from an engine mounted at a different path (e.g. a dedicated engine
for GrimoireLab in Vault or OpenBao):

```python
hc_manager = HashicorpManager("https://vault.example.com", "your_token", mount_point="grimoirelab")

# Reads the secret 'grimoirelab/github'
github_secret = hc_manager.get_secret("github")
```

### OpenBao

[OpenBao](https://openbao.org/) is a free software fork of HashiCorp Vault
that keeps its API. `OpenBaoManager` works like `HashicorpManager` and takes
the same parameters, including `mount_point`. It also uses the hvac library:

 1. From PyPI (pip): pip install "grimoirelab-toolkit[openbao-manager]"
 2. From the repository, for development (Poetry): poetry install -E openbao-manager

```python
from grimoirelab_toolkit.credential_manager import OpenBaoManager


bao_manager = OpenBaoManager("https://openbao.example.com", "your_token")

# Reads the secret 'secret/github'
github_secret = bao_manager.get_secret("github")
```

Secrets and responses have the same format as in HashiCorp Vault.

#### Response format

When calling `get_secret(item_name)`, the method returns a JSON object with the following structure:

_NOTE: the parameter "item_name" corresponds to the secret path in HashiCorp Vault._

##### Example Response

```json
{
  "request_id": "d09e2bb5-00ee-576b-6078-5d291d35ccc3",
  "lease_id": "",
  "renewable": false,
  "lease_duration": 0,
  "data": {
    "data": {
      "username": "test_user",
      "password": "test_pass",
      "api_key": "test_key"
    },
    "metadata": {
      "created_time": "2024-11-23T12:20:59.985132927Z",
      "custom_metadata": null,
      "deletion_time": "",
      "destroyed": false,
      "version": 1
    }
  },
  "wrap_info": null,
  "warnings": null,
  "auth": null,
  "mount_type": "kv"
}
```

Field Descriptions

- request_id: Unique identifier for this Vault request
- lease_id: Lease identifier for renewable secrets (empty for KV secrets)
- renewable: Boolean indicating if the secret is renewable
- lease_duration: Lease duration in seconds (0 for KV secrets)
- data: Main data object containing the secret
  - data: The actual secret key-value pairs
    - username: Username credential
    - password: Password credential
    - api_key: API key or other custom fields
  - metadata: Vault metadata for this secret
    - created_time: Secret creation timestamp (ISO 8601 format)
    - custom_metadata: Custom metadata if configured
    - deletion_time: Soft deletion timestamp (empty if not deleted)
    - destroyed: Boolean indicating if secret version is destroyed
    - version: Secret version number
- wrap_info: Response wrapping information (null if not wrapped)
- warnings: Array of warning messages (null if none)
- auth: Authentication information (null for read operations)
- mount_type: Type of secrets engine (typically "kv" for key-value)

The module uses the [hvac](https://hvac.readthedocs.io/) Python library to interact with HashiCorp Vault.

### `resolve_credentials()` — Unified credential resolution

The `CredentialManager` base class provides a `resolve_credentials()` method that
orchestrates login, secret fetching, field extraction, and logout in a single
call. It is available on any credential manager instance (`BitwardenManager`,
`HashicorpManager`).

This method is designed to work independently of any CLI framework, making
it usable from Perceval's `BackendCommand`, KingArthur, or any custom script.

#### Example

```python
from grimoirelab_toolkit.credential_manager import BitwardenManager
from grimoirelab_toolkit.credential_manager.hc_manager import HashicorpManager

# Bitwarden example
bw_manager = BitwardenManager("your-client-id", "your-client-secret", "your-master-password")
credentials = bw_manager.resolve_credentials("GitHub", ["api_token", "user"])
# credentials = {'api_token': 'ghp_...', 'user': 'myuser'}

# HashiCorp example
hc_manager = HashicorpManager("https://vault.example.com", "hvs.your-token")
credentials = hc_manager.resolve_credentials("my-service", ["api_token"])
```

#### Parameters

- `item_name` (`str`) — Name/path of the secret item in the vault
- `field_names` (`list[str]`) — List of field names to look up in the vault. Field names must match the names used when storing the secret.

#### Return value

A `dict[str, str]` mapping field names to resolved string values.
Only fields that were found are included in the result. Missing fields
produce a warning log and are omitted (partial results are valid).

#### Field extraction behavior

Each manager returns secrets in a different format. `resolve_credentials()`
normalizes the extraction via each manager's `extract_field()` implementation:

- **Bitwarden**: Checks `item['login']` dict first (for username, password),
  then searches the `item['fields']` array (for custom fields like API tokens).
- **HashiCorp**: Reads from `secret['data']['data'][field_name]`.

#### Error handling

- Empty `item_name` raises `ValueError`
- Secret item not found raises `CredentialNotFoundError`
- Individual missing fields are skipped with a warning (no error)
- `logout()` is always called in a `finally` block

### Creating a credential manager by its name

Applications can support every credential manager without knowing
the details of each one. `available_managers()` returns a dict with a
description (`ManagerSpec`) of each manager, indexed by its name and
including its configuration parameters (`ManagerParameter`).
`create_credential_manager()` creates a manager
by its name, using the names of these parameters as keyword arguments.

```python
from grimoirelab_toolkit.credential_manager import (
    available_managers,
    create_credential_manager,
)

for name, spec in available_managers().items():
    print(name, [param.name for param in spec.parameters])
# bitwarden ['client_id', 'client_secret', 'master_password']
# hashicorp ['url', 'token', 'certificate', 'mount_point']
# openbao ['url', 'token', 'certificate', 'mount_point']

manager = create_credential_manager(
    "hashicorp",
    url="https://vault.example.com",
    token="hvs.your-token",
    mount_point="grimoirelab",
)
credentials = manager.resolve_credentials("github", ["api_token"])
```

Each `ManagerSpec` has:

- `name` — Identifier of the manager, used by `create_credential_manager()`
- `title` — Human readable name of the manager
- `prefix` — Short prefix that applications can use to name the parameters
  of the manager, e.g. `--vault-url` or `MYAPP_VAULT_URL`
- `parameters` — Configuration parameters. Each one has a `name`, a `help`
  text, the flags `required` and `secret`, and a `default` value. Values of
  secret parameters, like tokens or passwords, must not be logged or displayed.
- `manager_class` — Class that implements the manager
- `extra` — Package extra that installs the dependencies of the manager

#### Adding a credential manager

The descriptions are obtained by introspection. Any subclass of
`CredentialManager` that sets its own `NAME` is available, even when it is
defined outside the toolkit. The name is not inherited, so a subclass of an
available manager must set its own, and it must be unique among all managers;
otherwise, `available_managers()` raises `CredentialManagerError`. The
configuration parameters of a manager are the parameters of its
constructor, annotated with their descriptions. Parameters without a default
value are required, and `Secret` marks those with sensitive values:

```python
from typing import Annotated

from grimoirelab_toolkit.credential_manager import CredentialManager, Secret


class KeePassManager(CredentialManager):
    NAME = "keepass"
    TITLE = "KeePass"
    PREFIX = "keepass"

    def __init__(
        self,
        database: Annotated[str, "Path to the KeePass database"],
        password: Annotated[str, Secret("Password of the database")],
        timeout: Annotated[int, "Timeout in seconds"] = 30,
    ): ...
```

Parameters with `None` or empty values are considered as not given, so
the values of optional parameters can be passed directly from any source
(e.g. command line arguments or environment variables).

`create_credential_manager()` raises `ValueError` when the manager is
unknown, a required parameter is missing, or a parameter is not supported
by the manager. It raises `CredentialManagerError` when the dependencies of
the manager are not installed. Managers are described even when their
dependencies are missing.

### Optional dependencies

- **Bitwarden**: requires `bw` CLI on `PATH` (no Python package needed)
- **HashiCorp**: requires `hvac` (`poetry install -E hashicorp-manager`)
- **OpenBao**: requires `hvac` (`poetry install -E openbao-manager`)

## License

Licensed under GNU General Public License (GPL), version 3 or later.
