import os

import firebase_admin
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from firebase_admin import auth, credentials

from app.config import settings

# Initialize Firebase Admin SDK
# Note: You must place your service account key JSON file at the path specified in settings.FIREBASE_CREDENTIALS_PATH
# or set the GOOGLE_APPLICATION_CREDENTIALS environment variable.
if not firebase_admin._apps:
    if os.path.exists(settings.FIREBASE_CREDENTIALS_PATH):
        cred = credentials.Certificate(settings.FIREBASE_CREDENTIALS_PATH)
        firebase_admin.initialize_app(cred)
    else:
        # Fallback if using environment variables or if file is missing (will error on usage if not configured)
        print(
            f"Warning: Firebase credentials file not found at {settings.FIREBASE_CREDENTIALS_PATH}. Assuming implicit environment setup.")
        try:
            firebase_admin.initialize_app()
        except Exception as e:
            print(f"Failed to initialize firebase app: {e}")

security = HTTPBearer()


async def get_current_user(
        token: HTTPAuthorizationCredentials = Depends(security)) -> str:
    """
    Verifies the Firebase ID token and returns the user UID.
    """
    try:
        decoded_token = auth.verify_id_token(token.credentials)
        uid = decoded_token['uid']
        return uid
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid authentication credentials: {str(e)}",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except auth.ExpiredIdTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token expired",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
