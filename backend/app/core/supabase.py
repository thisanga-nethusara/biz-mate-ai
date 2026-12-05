"""Reusable server-side Supabase PostgREST and Auth Admin client built on httpx."""

from typing import Any
from fastapi import Depends
import httpx

from app.core.config import Settings, get_settings
from app.core.exceptions import AppError, UpstreamServiceError

QueryParams = dict[str, str] | list[tuple[str, str]]


class SupabaseClient:
    """Lightweight async Supabase REST & Auth Admin client using server-side credentials."""

    def __init__(self, url: str, service_role_key: str) -> None:
        self.base_url = url.rstrip("/")
        self.service_role_key = service_role_key

    def _headers(self, prefer: str | None = None) -> dict[str, str]:
        if not self.base_url or not self.service_role_key:
            raise UpstreamServiceError(
                "Supabase backend credentials (SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY) are not configured."
            )
        headers = {
            "apikey": self.service_role_key,
            "Authorization": f"Bearer {self.service_role_key}",
            "Content-Type": "application/json",
        }
        if prefer:
            headers["Prefer"] = prefer
        return headers

    async def _request(
        self,
        method: str,
        table: str,
        *,
        params: QueryParams | None = None,
        json_body: dict[str, Any] | list[dict[str, Any]] | None = None,
        prefer: str | None = None,
    ) -> Any:
        endpoint = f"{self.base_url}/rest/v1/{table}"
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.request(
                    method=method,
                    url=endpoint,
                    headers=self._headers(prefer=prefer),
                    params=params,
                    json=json_body,
                )
        except httpx.HTTPError as exc:
            raise UpstreamServiceError(f"Unable to reach Supabase: {exc}") from exc

        if response.status_code >= 400:
            message = response.text
            try:
                err_json = response.json()
                message = err_json.get("message") or err_json.get("error") or message
            except ValueError:
                pass
            raise UpstreamServiceError(f"Supabase error ({response.status_code}): {message}")

        if not response.content:
            return None
        return response.json()

    async def create_confirmed_user(
        self, *, email: str, password: str, full_name: str
    ) -> dict[str, Any]:
        """Create a Supabase Auth user marked confirmed for dev/MVP without SMTP."""
        endpoint = f"{self.base_url}/auth/v1/admin/users"
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.post(
                    endpoint,
                    headers=self._headers(),
                    json={
                        "email": email,
                        "password": password,
                        "email_confirm": True,
                        "user_metadata": {"full_name": full_name},
                    },
                )
        except httpx.HTTPError as exc:
            raise UpstreamServiceError(f"Unable to reach Supabase Auth: {exc}") from exc

        if response.status_code in (400, 422):
            message = response.text
            try:
                err_json = response.json()
                message = err_json.get("msg") or err_json.get("message") or message
            except ValueError:
                pass
            if "already" in message.lower() or "registered" in message.lower():
                raise AppError(
                    "An account with this email already exists.",
                    status_code=409,
                    code="conflict",
                )
            raise AppError(message, status_code=400, code="bad_request")

        if response.status_code >= 400:
            raise UpstreamServiceError(
                f"Supabase Auth error ({response.status_code}): {response.text}"
            )

        return response.json()

    async def generate_auth_link(
        self,
        *,
        link_type: str,
        email: str,
        password: str | None = None,
        full_name: str | None = None,
        redirect_to: str | None = None,
    ) -> dict[str, Any]:
        """Generate a Supabase Auth confirmation/magiclink token via Admin API."""
        endpoint = f"{self.base_url}/auth/v1/admin/generate_link"
        body: dict[str, Any] = {
            "type": link_type,
            "email": email,
        }
        if password is not None:
            body["password"] = password
        if full_name is not None:
            body["data"] = {"full_name": full_name}
        if redirect_to:
            body["redirect_to"] = redirect_to

        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.post(
                    endpoint,
                    headers=self._headers(),
                    json=body,
                )
        except httpx.HTTPError as exc:
            raise UpstreamServiceError(f"Unable to reach Supabase Auth: {exc}") from exc

        if response.status_code in (400, 422):
            message = response.text
            try:
                err_json = response.json()
                message = err_json.get("msg") or err_json.get("message") or message
            except ValueError:
                pass
            if "already" in message.lower() or "registered" in message.lower():
                raise AppError(
                    "An account with this email already exists.",
                    status_code=409,
                    code="conflict",
                )
            raise AppError(message, status_code=400, code="bad_request")

        if response.status_code >= 400:
            raise UpstreamServiceError(
                f"Supabase Auth error ({response.status_code}): {response.text}"
            )

        return response.json()

    async def find_user_by_email(self, *, email: str) -> dict[str, Any] | None:
        """Find a Supabase Auth user by exact email address via Admin API."""
        endpoint = f"{self.base_url}/auth/v1/admin/users"
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.get(
                    endpoint,
                    headers=self._headers(),
                    params={"filter": email, "page": "1", "per_page": "50"},
                )
        except httpx.HTTPError as exc:
            raise UpstreamServiceError(f"Unable to reach Supabase Auth: {exc}") from exc

        if response.status_code >= 400:
            raise UpstreamServiceError(
                f"Supabase Auth lookup error ({response.status_code}): {response.text}"
            )

        data = response.json()
        users = data.get("users") if isinstance(data, dict) else None
        if not isinstance(users, list):
            return None

        target = email.strip().lower()
        for user in users:
            if isinstance(user, dict) and str(user.get("email", "")).strip().lower() == target:
                return user
        return None

    async def update_user_metadata(
        self,
        *,
        user_id: str,
        user_metadata: dict[str, Any],
    ) -> dict[str, Any]:
        """Update user_metadata on an existing Supabase Auth user."""
        endpoint = f"{self.base_url}/auth/v1/admin/users/{user_id}"
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.put(
                    endpoint,
                    headers=self._headers(),
                    json={"user_metadata": user_metadata},
                )
        except httpx.HTTPError as exc:
            raise UpstreamServiceError(f"Unable to reach Supabase Auth: {exc}") from exc

        if response.status_code >= 400:
            raise UpstreamServiceError(
                f"Supabase Auth update error ({response.status_code}): {response.text}"
            )

        return response.json()

    async def delete_auth_user(self, *, user_id: str) -> None:
        """Delete a Supabase Auth user via Admin API (used for cleanup on failed signup email)."""
        endpoint = f"{self.base_url}/auth/v1/admin/users/{user_id}"
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.delete(
                    endpoint,
                    headers=self._headers(),
                )
        except httpx.HTTPError as exc:
            raise UpstreamServiceError(f"Unable to reach Supabase Auth: {exc}") from exc

        if response.status_code >= 400 and response.status_code != 404:
            raise UpstreamServiceError(
                f"Supabase Auth delete error ({response.status_code}): {response.text}"
            )

    async def select(
        self,
        table: str,
        *,
        params: QueryParams | None = None,
    ) -> list[dict[str, Any]]:
        """Query rows from a Supabase table."""
        data = await self._request("GET", table, params=params)
        return data if isinstance(data, list) else []

    async def insert(
        self,
        table: str,
        payload: dict[str, Any],
        *,
        upsert: bool = False,
        on_conflict: str | None = None,
    ) -> dict[str, Any]:
        """Insert (or optionally upsert) a single row and return the persisted record."""
        prefer = "return=representation"
        params: dict[str, str] | None = None
        if upsert:
            prefer = "resolution=merge-duplicates,return=representation"
            if on_conflict:
                params = {"on_conflict": on_conflict}

        data = await self._request(
            "POST",
            table,
            params=params,
            json_body=payload,
            prefer=prefer,
        )
        if isinstance(data, list) and data:
            return data[0]
        if isinstance(data, dict):
            return data
        raise UpstreamServiceError(f"Unexpected response inserting into {table}.")

    async def update(
        self,
        table: str,
        *,
        params: QueryParams,
        payload: dict[str, Any],
    ) -> list[dict[str, Any]]:
        """Update matching rows and return updated records."""
        data = await self._request(
            "PATCH",
            table,
            params=params,
            json_body=payload,
            prefer="return=representation",
        )
        return data if isinstance(data, list) else []

    async def delete(
        self,
        table: str,
        *,
        params: QueryParams,
    ) -> list[dict[str, Any]]:
        """Delete matching rows and return deleted records."""
        data = await self._request(
            "DELETE",
            table,
            params=params,
            prefer="return=representation",
        )
        return data if isinstance(data, list) else []

    async def upload_storage_object(
        self,
        *,
        bucket: str,
        object_path: str,
        content: bytes,
        content_type: str,
    ) -> str:
        """Upload a file into a private Supabase Storage bucket."""
        headers = self._headers()
        headers["Content-Type"] = content_type
        headers["x-upsert"] = "false"
        endpoint = f"{self.base_url}/storage/v1/object/{bucket}/{object_path}"
        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                response = await client.post(
                    endpoint,
                    headers=headers,
                    content=content,
                )
        except httpx.HTTPError as exc:
            raise UpstreamServiceError(f"Unable to upload receipt to storage: {exc}") from exc

        if response.status_code >= 400:
            raise UpstreamServiceError(
                f"Supabase Storage upload error ({response.status_code}): {response.text}"
            )
        return object_path

    async def create_signed_url(
        self,
        *,
        bucket: str,
        object_path: str,
        expires_in: int = 300,
    ) -> str:
        """Generate a short-lived signed URL for a private Storage object."""
        endpoint = f"{self.base_url}/storage/v1/object/sign/{bucket}/{object_path}"
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.post(
                    endpoint,
                    headers=self._headers(),
                    json={"expiresIn": expires_in},
                )
        except httpx.HTTPError as exc:
            raise UpstreamServiceError(f"Unable to sign storage URL: {exc}") from exc

        if response.status_code >= 400:
            raise UpstreamServiceError(
                f"Supabase Storage sign error ({response.status_code}): {response.text}"
            )

        data = response.json()
        signed_path = str(data.get("signedURL") or data.get("signedUrl") or "")
        if not signed_path:
            raise UpstreamServiceError("Supabase Storage did not return a signed URL.")
        if signed_path.startswith("http"):
            return signed_path
        if signed_path.startswith("/storage/v1"):
            return f"{self.base_url}{signed_path}"
        return f"{self.base_url}/storage/v1{signed_path if signed_path.startswith('/') else '/' + signed_path}"

    async def delete_storage_object(
        self,
        *,
        bucket: str,
        object_path: str,
    ) -> None:
        """Delete an object from Supabase Storage."""
        endpoint = f"{self.base_url}/storage/v1/object/{bucket}/{object_path}"
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.delete(endpoint, headers=self._headers())
        except httpx.HTTPError as exc:
            raise UpstreamServiceError(f"Unable to delete storage object: {exc}") from exc

        if response.status_code >= 400 and response.status_code != 404:
            raise UpstreamServiceError(
                f"Supabase Storage delete error ({response.status_code}): {response.text}"
            )


def get_supabase_client(
    settings: Settings = Depends(get_settings),
) -> SupabaseClient:
    """FastAPI dependency returning a configured SupabaseClient."""
    return SupabaseClient(
        url=settings.supabase_url,
        service_role_key=settings.supabase_service_role_key,
    )
