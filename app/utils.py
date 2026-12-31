import anyio
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def createHash(password: str) -> str:
    return pwd_context.hash(password)


def verify(password: str, hashed_password: str) -> bool:
    return pwd_context.verify(password, hashed_password)


async def create_hash_async(password: str) -> str:
    return await anyio.to_thread.run_sync(pwd_context.hash, password)


async def verify_async(password: str, hashed_password: str) -> bool:
    return await anyio.to_thread.run_sync(pwd_context.verify, password, hashed_password)
