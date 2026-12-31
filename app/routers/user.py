from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError

from .. import models, oauth2, schemas, utils
from ..database import SessionDep

router = APIRouter(prefix="/user", tags=["Users"])


@router.post("/", status_code=status.HTTP_201_CREATED, response_model=schemas.UserResponce)
async def createUser(user: schemas.UserRequest, db: SessionDep):
    user_data = user.model_dump()
    user_data["password"] = await utils.create_hash_async(user_data["password"])
    new_user = models.Users(**user_data)
    db.add(new_user)
    try:
        await db.commit()
        return new_user
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT)


@router.get("/", response_model=list[schemas.UserResponce])
async def listUses(get_current_user: models.Users = Depends(oauth2.get_current_user)):
    return [get_current_user]


@router.get("/{id}", response_model=schemas.UserResponce)
async def search(id: int, get_current_user: models.Users = Depends(oauth2.get_current_user)):
    if id != get_current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)
    return get_current_user
