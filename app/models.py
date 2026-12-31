from sqlalchemy import BOOLEAN, INTEGER, Column, ForeignKey, Index, String, text
from sqlalchemy.orm import relationship
from sqlalchemy.sql.sqltypes import TIMESTAMP

from .database import Base


class Movie(Base):
    __tablename__ = "movies"
    __table_args__ = (
        Index("ix_movies_user_id_created_at_id", "user_id", "created_at", "id"),
        Index("ix_movies_user_id_genre", "user_id", "genre"),
        Index("ix_movies_user_id_watched", "user_id", "watched"),
    )

    id = Column(INTEGER, primary_key=True, autoincrement=True)
    title = Column(String, nullable=False)
    director = Column(String, nullable=False)
    genre = Column(String, nullable=False)
    release_year = Column(INTEGER, nullable=False)
    watched = Column(BOOLEAN, nullable=False, server_default="false")
    rating = Column(INTEGER)
    created_at = Column(
        TIMESTAMP(timezone=True), nullable=False, server_default=text("CURRENT_TIMESTAMP")
    )
    user_id = Column(INTEGER, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    img_url = Column(String, server_default=text(""))

    user = relationship("Users")


class Users(Base):
    __tablename__ = "users"

    id = Column(INTEGER, primary_key=True, autoincrement=True)
    email = Column(String, nullable=False, unique=True)
    password = Column(String, nullable=False)
    created_at = Column(
        TIMESTAMP(timezone=True), nullable=False, server_default=text("CURRENT_TIMESTAMP")
    )


class Vote(Base):
    __tablename__ = "votes"
    __table_args__ = (Index("ix_votes_movie_id", "movie_id"),)

    user_id = Column(INTEGER, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    movie_id = Column(INTEGER, ForeignKey("movies.id", ondelete="CASCADE"), primary_key=True)
