from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security.oauth2 import OAuth2PasswordRequestForm
from sqlalchemy import select

from .. import models, oauth2, schemas, utils
from ..database import SessionDep

router = APIRouter(tags=["Authentication"])

DUMMY_PASSWORD_HASH = "$2b$12$8eo65iug2CfSGoL7dZRM0uBQX7AGR8JP04d2D1pzGy8w7mkU7.GzG"


@router.post("/login", response_model=schemas.Token)
async def login(db: SessionDep, credentials: OAuth2PasswordRequestForm = Depends()):
    user_data = await db.execute(
        select(models.Users).where(models.Users.email == credentials.username)
    )
    user = user_data.scalar_one_or_none()

    if not user:
        # Equalize response time to prevent username enumeration timing attacks.
        await utils.verify_async(credentials.password, DUMMY_PASSWORD_HASH)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unauthorized Access! Wrong Credentials",
        )

    if not await utils.verify_async(credentials.password, user.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unauthorized Access! Wrong Credentials",
        )

    access_token = oauth2.create_access_token({"user_id": f"{user.id}"})
    return {"access_token": access_token, "token_type": "bearer"}
