# slack.py

import json
import secrets
from fastapi import Request, HTTPException
from fastapi.responses import HTMLResponse
import httpx
import asyncio
import base64
import requests
from integrations.integration_item import IntegrationItem
from datetime import datetime

from redis_client import add_key_value_redis, get_value_redis, delete_key_redis

CLIENT_ID = "a28f3d97-ce20-485e-aea5-e1de8319cbd5"
CLIENT_SECRET = "4d3e506a-2ffa-4dc8-bb1a-a33b25def0cd"
REDIRECT_URI = "http://localhost:8000/integrations/hubspot/oauth2callback"
SCOPES = [
    "crm.lists.read",
    "crm.lists.write",
    "crm.objects.products.read",
    "crm.objects.products.write"
]

encoded_client_id_secret = base64.b64encode(
    f"{CLIENT_ID}:{CLIENT_SECRET}".encode()
).decode()

authorization_url = (
    f"https://app.hubspot.com/oauth/authorize?"
    f"client_id={CLIENT_ID}&redirect_uri={REDIRECT_URI}"
    f"&scope={' '.join(SCOPES)}"
)

async def authorize_hubspot(user_id, org_id):
    state_data = {
        "state": secrets.token_urlsafe(32),
        "user_id": user_id,
        "org_id": org_id,
    }
    encoded_state = json.dumps(state_data)
    print("adding state to redis:", f"hubspot_state:{org_id}:{user_id}", encoded_state)
    await add_key_value_redis(
        f"hubspot_state:{org_id}:{user_id}", encoded_state, expire=600
    )

    return f"{authorization_url}&state={encoded_state}"

async def oauth2callback_hubspot(request: Request):
    if request.query_params.get("error"):
        raise HTTPException(status_code=400, detail=request.query_params.get("error"))

    code = request.query_params.get("code")
    encoded_state = request.query_params.get("state")
    state_data = json.loads(encoded_state)

    original_state = state_data.get("state")
    user_id = state_data.get("user_id")
    org_id = state_data.get("org_id")

    saved_state = await get_value_redis(f"hubspot_state:{org_id}:{user_id}")

    if not saved_state or original_state != json.loads(saved_state).get("state"):
        raise HTTPException(status_code=400, detail="State does not match.")

    async with httpx.AsyncClient() as client:
        print("Requesting token from HubSpot API...")
        response, _ = await asyncio.gather(
            client.post(
                "https://api.hubapi.com/oauth/v1/token",
                data={
                    "grant_type": "authorization_code",
                    "code": code,
                    "redirect_uri": REDIRECT_URI,
                    "client_id": CLIENT_ID,
                    "client_secret": CLIENT_SECRET,
                },
                headers={
                    "Content-Type": "application/x-www-form-urlencoded",
                },
            ),
            delete_key_redis(f"hubspot_state:{org_id}:{user_id}"),
        )
    print("Token response:", response.json())
    await add_key_value_redis(
        f"hubspot_credentials:{org_id}:{user_id}",
        json.dumps(response.json()),
        expire=600,
    )

    close_window_script = """
    <html>
        <script>
            window.close();
        </script>
    </html>
    """
    return HTMLResponse(content=close_window_script)

async def get_hubspot_credentials(user_id, org_id):
    credentials = await get_value_redis(f"hubspot_credentials:{org_id}:{user_id}")
    if not credentials:
        raise HTTPException(status_code=400, detail="No credentials found.")
    credentials = json.loads(credentials)
    await delete_key_redis(f"hubspot_credentials:{org_id}:{user_id}")
    print("Fetched credentials:", credentials)
    return credentials

def create_integration_item_metadata_object(response_json: dict) -> IntegrationItem:
    """Creates an IntegrationItem object from HubSpot Product API response"""

    properties = response_json.get("properties", {})
    
    product_id = response_json.get("id")
    name = properties.get("name", "Unnamed Product")
    description = properties.get("description", "")
    price = properties.get("price")

    created_at = response_json.get("createdAt")
    updated_at = response_json.get("updatedAt")

    if created_at:
        created_at = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
    if updated_at:
        updated_at = datetime.fromisoformat(updated_at.replace("Z", "+00:00"))

    return IntegrationItem(
        id=product_id,
        type="product",
        directory=False,  
        parent_path_or_name=None,
        parent_id=None,
        name=name,
        creation_time=created_at,
        last_modified_time=updated_at,
        url=f"https://app.hubspot.com/products/{product_id}",  
        children=None,
        mime_type="application/json",  
        delta=None,
        drive_id=None,
        visibility=not response_json.get("archived", False),
    )
async def get_items_hubspot(credentials) -> list[IntegrationItem]:
    """Fetches CRM contacts as an example HubSpot integration"""
    print("HII")
    print(credentials)
    credentials = json.loads(credentials)
    access_token = credentials.get("access_token")
    print("access_token:", access_token)
    print("Access token retrieved:", access_token)
    response = requests.get(
        "https://api.hubapi.com/crm/v3/objects/products",
        headers={"Authorization": f"Bearer {access_token}"},
        params={"limit": 10},
    )

    if response.status_code == 200:

        print(response.json())
        results = response.json().get("results", [])
        print("Fetched products:", results)
        return [
            create_integration_item_metadata_object(result) for result in results
        ]
    else:
        raise HTTPException(
            status_code=response.status_code, detail=response.text
        )
