#
# Copyright (C) Grimoirelab Contributors
#
# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation; either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program. If not, see <http://www.gnu.org/licenses/>.
#


import json
import logging
import os
import shutil
import subprocess
import tempfile
from typing import Annotated, Any

from .credential_manager import CredentialManager, Secret
from .exceptions import (
    BitwardenCLIError,
    CredentialNotFoundError,
    InvalidCredentialsError,
)

logger = logging.getLogger(__name__)


class BitwardenManager(CredentialManager):
    """Retrieve credentials from Bitwarden.

    This class defines functions to log in, retrieve secrets
    and log out of Bitwarden using the Bitwarden CLI. The
    workflow is:

    manager = BitwardenManager(client_id, client_secret, master_password)
    manager.login()
    manager.get_secret("github")
    manager.get_secret("elasticsearch")
    manager.logout()

    The manager logs in using the client_id, client_secret, and
    master_password given as arguments when creating the instance,
    so the object is reusable along the program.

    Each instance creates an isolated temporary directory used as
    ``BITWARDENCLI_APPDATA_DIR``, so multiple instances can run in
    parallel without sharing session state. The system environment
    variables are inherited so that the Bitwarden CLI can locate
    its dependencies (e.g. ``node``). The temporary directory is
    cleaned up automatically when manager.logout is called.

    The path of Bitwarden CLI (bw) is retrieved using shutil.
    """

    NAME = "bitwarden"
    TITLE = "Bitwarden"
    PREFIX = "bw"

    def __init__(
        self,
        client_id: Annotated[str, "Bitwarden API client ID"],
        client_secret: Annotated[str, Secret("Bitwarden API client secret")],
        master_password: Annotated[str, Secret("Bitwarden master password")],
    ):
        """
        Creates BitwardenManager object using API key authentication

        :param str client_id: Bitwarden API client ID
        :param str client_secret: Bitwarden API client secret
        :param str master_password: Master password for unlocking the vault
        """
        # Session key of the bw session
        self.session_key = None

        # API credentials
        self.client_id = client_id
        self.client_secret = client_secret
        self.master_password = master_password

        # Get the absolute path to the bw executable
        self.bw_path = shutil.which("bw")
        if not self.bw_path:
            raise BitwardenCLIError("Bitwarden CLI (bw) not found in PATH")

        # Each instance gets its own appdata dir so parallel sessions
        # don't share state and bw can find its config directory.
        self._appdata_dir = tempfile.mkdtemp(prefix="bw_session_")
        self.env = os.environ.copy()
        self.env.update(
            {
                "LANG": "C",
                "BW_CLIENTID": client_id,
                "BW_CLIENTSECRET": client_secret,
                "BITWARDENCLI_APPDATA_DIR": self._appdata_dir,
            }
        )

    def login(self) -> str:
        """Log into Bitwarden.

        Use the API authentication key to log in and unlock the vault. After it,
        it will obtain a session key that will be used by to access the vault.

        If it fails, the session is closed and the temporary appdata directory
        is removed, so there is no need to call `logout`.

        :returns: The session key for the current Bitwarden session.

        :raises InvalidCredentialsError: If invalid credentials are provided
        :raises BitwardenCLIError: If Bitwarden CLI operations fail
        """
        # Log in using API key
        login_result = subprocess.run(
            [self.bw_path, "login", "--apikey"],
            check=False,
            input=f"{self.client_id}\n{self.client_secret}\n",
            capture_output=True,
            text=True,
            env=self.env,
        )

        if login_result.returncode != 0:
            error_msg = login_result.stderr.strip() if login_result.stderr else "Unknown error"
            logger.error("Error logging in with API key: %s", error_msg)
            shutil.rmtree(self._appdata_dir, ignore_errors=True)
            raise InvalidCredentialsError("Invalid API credentials provided for Bitwarden")

        # After login, we need to unlock the vault to get a session key
        try:
            self.session_key = self._unlock_vault()
        except BitwardenCLIError:
            self.logout()
            raise

        return self.session_key

    def _unlock_vault(self) -> str:
        """Unlock the vault after authentication.

        Executes the Bitwarden unlock command to obtain a session key
        for an already authenticated user but locked vault.

        :returns: Session key for the unlocked vault
        :raises BitwardenCLIError: If unlock operation fails or returns empty session key
        """
        # this uses the master password to unlock the vault
        unlock_result = subprocess.run(
            [self.bw_path, "unlock", "--raw"],
            check=False,
            input=f"{self.master_password}\n",
            capture_output=True,
            text=True,
            env=self.env,
        )

        if unlock_result.returncode != 0:
            error_msg = unlock_result.stderr.strip() if unlock_result.stderr else "Unknown error"
            logger.error("Error unlocking vault: %s", error_msg)
            raise BitwardenCLIError(f"Failed to unlock vault: {error_msg}")

        # the session key is used when retrieving the secrets with get_secret
        session_key = unlock_result.stdout.strip()
        if not session_key:
            raise BitwardenCLIError("Empty session key received from unlock command")

        return session_key

    def get_secret(self, item_name: str) -> dict[str, Any]:
        """Retrieve an item from the Bitwarden vault.

        Retrieves all the fields stored for an item with the name
        provided as an argument and returns them as a dictionary.

        The returned dictionary includes fields such as:
        - login: username, password, URIs, TOTP
        - fields: custom fields
        - notes: secure notes
        - name, id, and other metadata

        :param str item_name: The name of the item to retrieve

        :returns: Dictionary containing the item data
        :rtype: dict

        :raises CredentialNotFoundError: If the specific credential is not found
        :raises BitwardenCLIError: If Bitwarden CLI operations fail
        """
        # Pass session key via command line parameter
        result = subprocess.run(
            [self.bw_path, "get", "item", item_name, "--session", self.session_key],
            check=False,
            capture_output=True,
            text=True,
            env=self.env,
        )

        if result.returncode != 0:
            raise CredentialNotFoundError(f"Credential not found: '{item_name}'")

        # Parse the JSON response returned in stdout
        try:
            item = json.loads(result.stdout)
        except json.JSONDecodeError as e:
            logger.error("Failed to parse Bitwarden response: %s", str(e))
            raise BitwardenCLIError(f"Invalid JSON response from Bitwarden: {e}")

        return item

    def logout(self) -> None:
        """Log out from Bitwarden and invalidate the session.

        This method ends the current session, clears the session key,
        and removes the temporary appdata directory created during
        initialization to avoid leaving stale session data on disk.
        """
        logger.info("Logging out from Bitwarden")

        # Execute logout command
        result = subprocess.run(
            [self.bw_path, "logout"],
            check=False,
            capture_output=True,
            text=True,
            env=self.env,
        )

        if result.returncode != 0:
            error_msg = result.stderr.strip() if result.stderr else "Unknown error"
            logger.error("Error during logout: %s", error_msg)

        # Clear session key for security
        self.session_key = None

        # Remove the temporary appdata directory
        shutil.rmtree(self._appdata_dir, ignore_errors=True)

        logger.info("Successfully logged out from Bitwarden")

    def extract_field(self, secret: dict[str, Any], field_name: str) -> Any:
        """Extract a field value from a Bitwarden item.

        Searches in the 'login' dict first, then in the 'fields' array.

        :param dict secret: The Bitwarden item dictionary
        :param str field_name: The name of the field to extract

        :returns: The field value or None if not found
        """
        login_data = secret.get("login", {})
        if login_data and field_name in login_data:
            return login_data[field_name]

        for field in secret.get("fields", []):
            if field.get("name") == field_name:
                return field.get("value")

        return None
