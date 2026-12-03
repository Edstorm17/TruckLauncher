import msal
import platform
from msal import PublicClientApplication
from msal_extensions import (
    FilePersistenceWithDataProtection,
    KeychainPersistence,
    LibsecretPersistence,
    build_encrypted_persistence,
    PersistedTokenCache,
    FilePersistence
)

import config
import util

SCOPES = ['XboxLive.signin', 'XboxLive.offline_access']
cache_path = 'token_cache.bin'

app: PublicClientApplication

def init():
    global app
    ids = util.read_json_file(util.get_resource_path("ids.json"))

    app = msal.PublicClientApplication(
        ids["CLIENT_ID"],
        authority=f'https://login.microsoftonline.com/consumers',
        token_cache=get_encrypted_cache(),
    )

def get_encrypted_cache():
    try:
        persistence = build_encrypted_persistence(cache_path)
    except Exception:
        print("Could not find encryption service. Resolving to plain-text.")
        persistence = FilePersistence(cache_path)

    return PersistedTokenCache(persistence)

def ms_signin() -> str:
    accounts = app.get_accounts()

    if accounts:
        print('Found existing account, authenticating')
        result = app.acquire_token_silent(SCOPES, accounts[0])
    else:
        print('No cached account found, opening browser')
        result = app.acquire_token_interactive(
            scopes=SCOPES,
            prompt='select_account',
            port=0
        )

    if 'access_token' in result:
        token = result['access_token']
        print('Access token acquired successfully!')
        print('Token:', token)
        return token
    else:
        raise Exception('Error obtaining microsoft access token', result.get('error_description'))

