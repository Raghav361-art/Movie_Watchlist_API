import os

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import delete, func, insert, select, update

from .. import models, oauth2, schemas
from ..database import SessionDep

if os.getenv("OMDB_DEMO") == "1":
    try:
        from ..services.omdb_demo import search_omdb_movies
    except ImportError:
        from ..services.omdb import search_omdb_movies
else:
    from ..services.omdb import search_omdb_movies

router = APIRouter(prefix="/movies", tags=["Movies"])


def _attach_owner(rows, owner: models.Users) -> list[dict]:
    result = []
    for movie, like_count, liked in rows:
        movie.user = owner
        result.append({"Movie": movie, "likeCount": like_count, "liked": bool(liked)})
    return result


@router.post("/")
async def create(
    movies: list[schemas.Movie],
    db: SessionDep,
    get_current_user: models.Users = Depends(oauth2.get_current_user),
):
    if not movies:
        return []

    rows = [
        {**movie.model_dump(), "user_id": get_current_user.id} for movie in movies
    ]
    result = await db.execute(insert(models.Movie).returning(models.Movie), rows)
    created = result.scalars().all()
    await db.commit()
    return created


@router.get("/", response_model=list[schemas.MovieWithLikes])
async def listAll(
    db: SessionDep,
    genre: str | None = None,
    search: str = "",
    watched: bool | None = None,
    limit: int = 10,
    offset: int = 0,
    sort: str | None = None,
    get_current_user: models.Users = Depends(oauth2.get_current_user),
):
    if limit < 0 or limit > 100:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="limit must be between 0 and 100",
        )
    if offset < 0:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="offset should be greater than or equal to 0",
        )

    statement = (
        select(
            models.Movie,
            func.count(models.Vote.movie_id).label("likeCount"),
            func.coalesce(
                func.bool_or(models.Vote.user_id == get_current_user.id), False
            ).label("liked"),
        )
        .where(models.Movie.user_id == get_current_user.id)
        .outerjoin(models.Vote, models.Movie.id == models.Vote.movie_id)
        .group_by(models.Movie.id)
    )

    if search:
        statement = statement.where(models.Movie.title.contains(search))

    if genre:
        statement = statement.where(models.Movie.genre == genre)

    if watched is not None:
        statement = statement.where(models.Movie.watched == watched)

    if sort == "rating":
        statement = statement.order_by(models.Movie.rating.desc().nullslast(), models.Movie.id)
    elif sort == "year":
        statement = statement.order_by(models.Movie.release_year.desc(), models.Movie.id)
    elif sort == "title":
        statement = statement.order_by(models.Movie.title, models.Movie.id)
    else:
        statement = statement.order_by(models.Movie.created_at.desc(), models.Movie.id.desc())

    statement = statement.limit(limit).offset(offset)

    movies_data = await db.execute(statement)
    return _attach_owner(movies_data.all(), get_current_user)


@router.get("/search")
async def search_movies(query: str):
    return await search_omdb_movies(query)


@router.get("/{id}", response_model=schemas.MovieWithLikes)
async def search(
    id: int,
    db: SessionDep,
    get_current_user: models.Users = Depends(oauth2.get_current_user),
):
    statement = (
        select(
            models.Movie,
            func.count(models.Vote.movie_id).label("likeCount"),
            func.coalesce(
                func.bool_or(models.Vote.user_id == get_current_user.id), False
            ).label("liked"),
        )
        .where(
            models.Movie.id == id,
            models.Movie.user_id == get_current_user.id,
        )
        .outerjoin(models.Vote, models.Movie.id == models.Vote.movie_id)
        .group_by(models.Movie.id)
    )
    movie_data = await db.execute(statement)
    row = movie_data.first()

    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"movie with id: {id} not found",
        )
    movie, like_count, liked = row
    movie.user = get_current_user
    return {"Movie": movie, "likeCount": like_count, "liked": bool(liked)}


@router.put("/{id}")
async def updateVal(
    id: int,
    movies: schemas.Movie,
    db: SessionDep,
    get_current_user: models.Users = Depends(oauth2.get_current_user),
):
    owner_id = (
        await db.execute(select(models.Movie.user_id).where(models.Movie.id == id))
    ).scalar_one_or_none()

    if owner_id is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"movie with id: {id} not found",
        )

    if owner_id != get_current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)

    await db.execute(
        update(models.Movie).where(models.Movie.id == id).values(**movies.model_dump())
    )
    await db.commit()
    return {"success!": "values updated"}


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
async def deleteVal(
    id: int,
    db: SessionDep,
    get_current_user: models.Users = Depends(oauth2.get_current_user),
):
    owner_id = (
        await db.execute(select(models.Movie.user_id).where(models.Movie.id == id))
    ).scalar_one_or_none()

    if owner_id is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"movie with id: {id} not found",
        )

    if owner_id != get_current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)

    await db.execute(delete(models.Movie).where(models.Movie.id == id))
    await db.commit()
    return
