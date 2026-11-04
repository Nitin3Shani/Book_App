from pwdlib import PasswordHash

passowrd_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    return passowrd_hash.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return passowrd_hash.verify(plain_password, hashed_password)


