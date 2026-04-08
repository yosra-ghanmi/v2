import os
import time
from typing import Dict, List, Optional, Any
from urllib.parse import quote, urlencode
import requests
from requests.auth import HTTPBasicAuth
from dotenv import load_dotenv

load_dotenv()

try:
    from requests_negotiate_sspi import HttpNegotiateAuth
except ImportError:
    HttpNegotiateAuth = None

try:
    from requests_ntlm import HttpNtlmAuth
except ImportError:
    HttpNtlmAuth = None

def _normalize_odata_root(base_url: str) -> str:
    normalized = base_url.rstrip("/")
    if "/odatav4" in normalized.lower():
        parts = normalized.split("/")
        for i, p in enumerate(parts):
            if p.lower() == "odatav4":
                return "/".join(parts[:i+1])
    return f"{normalized}/ODataV4"

class BCClient:
    _instance = None

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            cls._instance = super(BCClient, cls).__new__(cls)
        return cls._instance

    def __init__(self, base_url: Optional[str] = None, company_name: Optional[str] = None):
<<<<<<< HEAD
        # Prevent re-initialization if already done
        if hasattr(self, 'initialized'):
            return
        
        self.base_url = base_url or os.getenv("BC_BASE_URL", "http://localhost:7048/BC250")
=======
        self.base_url = base_url or os.getenv("BC_BASE_URL", "http://saif-pc:7049/BC250")
>>>>>>> e174f9fb38b67c6127b32fa476cf9c9a777a50fe
        self.company_name = company_name or os.getenv("BC_COMPANY_NAME", "smart travel agency")
        self.auth_mode = os.getenv("BC_AUTH", "oauth2").lower()
        self.username = os.getenv("BC_USERNAME", "")
        self.password = os.getenv("BC_PASSWORD", "")
        
        # OAuth2 Configuration
        self.tenant_id = os.getenv("AZURE_TENANT_ID")
        self.client_id = os.getenv("AZURE_CLIENT_ID")
        self.client_secret = os.getenv("AZURE_CLIENT_SECRET")
        self.scope = os.getenv("BC_OAUTH_SCOPE", "https://api.businesscentral.dynamics.com/.default")
        
        self._token = None
        self._token_expiry = 0
        self.session = requests.Session()
        self.session.headers.update({
            "Content-Type": "application/json",
            "Accept": "application/json",
            "OData-MaxVersion": "4.0",
            "OData-Version": "4.0"
        })
        self.initialized = True

    def _get_token(self) -> str:
        """Fetch and cache Azure AD OAuth2 token."""
        if not all([self.tenant_id, self.client_id, self.client_secret]):
            raise ValueError("Azure AD OAuth2 credentials (Tenant ID, Client ID, Client Secret) are missing for OAuth2 mode.")

        if self._token and time.time() < self._token_expiry - 60:
            return self._token
        
        token_url = f"https://login.microsoftonline.com/{self.tenant_id}/oauth2/v2.0/token"
        data = {
            "grant_type": "client_credentials",
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "scope": self.scope,
        }
        
        response = requests.post(token_url, data=data, timeout=10)
        response.raise_for_status()
        res_json = response.json()
        
        self._token = res_json.get("access_token")
        self._token_expiry = time.time() + int(res_json.get("expires_in", 3600))
        return self._token

    def _auth(self):
        """Handle different authentication modes."""
        if self.auth_mode == "oauth2":
            return None # Auth handled via headers in _request
        if self.auth_mode == "sspi":
            if HttpNegotiateAuth is None:
                raise ImportError("requests-negotiate-sspi is required for SSPI authentication.")
            return HttpNegotiateAuth()
        if self.auth_mode in ("ntlm", "windows"):
            if HttpNtlmAuth is None:
                raise ImportError("requests-ntlm is required for NTLM authentication.")
            return HttpNtlmAuth(self.username, self.password)
        return HTTPBasicAuth(self.username, self.password)

    def _company_root(self) -> str:
        company_encoded = quote(self.company_name, safe="")
        return f"{_normalize_odata_root(self.base_url)}/Company('{company_encoded}')"

<<<<<<< HEAD
    def _request(self, method: str, endpoint: str, 
                 params: Optional[Dict[str, Any]] = None, 
                 json: Optional[Dict[str, Any]] = None, 
                 top: Optional[int] = None, 
                 skip: Optional[int] = None, 
                 filter_str: Optional[str] = None) -> Any:
        """
        Centralized request handler with support for multiple auth modes.
        """
        url = f"{self._company_root()}/{endpoint}"
        
        # Build OData query parameters
        odata_params = {}
        if top is not None: odata_params["$top"] = top
        if skip is not None: odata_params["$skip"] = skip
        if filter_str: odata_params["$filter"] = filter_str
        
        if params:
            odata_params.update(params)
=======
    def travel_services(self) -> List[Dict]:
        r = self.session.get(f"{self._company_root()}/TravelServiceAPI", auth=self._auth(), timeout=20)
        r.raise_for_status()
        return [{k.lower(): v for k, v in item.items()} for item in r.json().get("value", [])]
>>>>>>> e174f9fb38b67c6127b32fa476cf9c9a777a50fe

        # Handle Auth
        request_kwargs = {"params": odata_params, "json": json, "timeout": 20}
        
        if self.auth_mode == "oauth2":
            headers = self.session.headers.copy()
            headers["Authorization"] = f"Bearer {self._get_token()}"
            request_kwargs["headers"] = headers
        else:
            request_kwargs["auth"] = self._auth()
        
        try:
            resp = self.session.request(method=method, url=url, **request_kwargs)
            
            if not resp.ok:
                # Parse Business Central specific error message
                try:
                    error_data = resp.json()
                    bc_error = error_data.get("error", {}).get("message", "Unknown Business Central error")
                    raise Exception(f"BC Error ({resp.status_code}): {bc_error}")
                except (ValueError, KeyError):
                    resp.raise_for_status()
            
            if resp.status_code == 204: # No content
                return {}
                
            return resp.json()
        except requests.exceptions.RequestException as e:
            raise Exception(f"Connection to Business Central failed: {str(e)}")

    # --- Standardized CRUD Operations ---

    def get_list(self, endpoint: str, top: int = 20, skip: int = 0, filter_str: str = "") -> List[Dict]:
        data = self._request("GET", endpoint, top=top, skip=skip, filter_str=filter_str)
        return [{k.lower(): v for k, v in item.items()} for item in data.get("value", [])]

    def get_one(self, endpoint: str, entity_id: str, id_field: str = "id") -> Optional[Dict]:
        filter_str = f"{id_field} eq '{entity_id}'"
        data = self._request("GET", endpoint, filter_str=filter_str)
        items = data.get("value", [])
        return {k.lower(): v for k, v in items[0].items()} if items else None

    def create(self, endpoint: str, payload: Dict) -> Dict:
        """POST without ID (letting BC No. Series handle it)."""
        data = self._request("POST", endpoint, json=payload)
        return {k.lower(): v for k, v in data.items()}

    def update(self, endpoint: str, entity_id: str, payload: Dict, id_field: str = "id") -> Dict:
        url_with_key = f"{endpoint}('{entity_id}')"
        data = self._request("PATCH", url_with_key, json=payload)
        return {k.lower(): v for k, v in data.items()}

    def delete(self, endpoint: str, entity_id: str) -> bool:
        url_with_key = f"{endpoint}('{entity_id}')"
        self._request("DELETE", url_with_key)
        return True

    # --- Financial Dashboard Helpers ---
    def get_financial_summary(self) -> Dict:
        # Fetching basic summary for Dashboard
        payments = self.get_list("TravelPaymentAPI", top=100)
        expenses = self.get_list("TravelExpenseAPI", top=100)
        total_revenue = sum(p.get("amount", 0) for p in payments)
        total_expenses = sum(e.get("amount", 0) for e in expenses)
        return {
            "total_revenue": total_revenue,
            "total_expenses": total_expenses,
            "net_profit": total_revenue - total_expenses
        }

