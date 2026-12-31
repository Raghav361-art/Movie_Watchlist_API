from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import JSONResponse
from sqlalchemy import delete, insert, select
from sqlalchemy.exc import IntegrityError

from .. import models, oauth2, schemas
from ..database import SessionDep

router = APIRouter(prefix="/vote", tags=["Vote"])


@router.post("/")
async def vote(
    vote: schemas.Vote,
    db: SessionDep,
    get_user: models.Users = Depends(oauth2.get_current_user),
):
    movie_id = (
        await db.execute(
            select(models.Movie.id).where(
                models.Movie.id == vote.movie_id,
                models.Movie.user_id == get_user.id,
            )
        )
    ).scalar_one_or_none()

    if movie_id is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)

    if vote.dir:
        try:
            await db.execute(
                insert(models.Vote).values(user_id=get_user.id, movie_id=vote.movie_id)
            )
            await db.commit()
            return JSONResponse(status_code=201, content={"vote": "added"})
        except IntegrityError:
            await db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT, detail="already liked"
            )
    else:
        result = await db.execute(
            delete(models.Vote).where(
                models.Vote.movie_id == vote.movie_id,
                models.Vote.user_id == get_user.id,
            )
        )
        if result.rowcount == 0:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT, detail="like does not exist"
            )
        await db.commit()
        return JSONResponse(status_code=200, content={"vote": "removed"})
