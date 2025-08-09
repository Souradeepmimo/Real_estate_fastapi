from fastapi import Depends,HTTPException,status
from fastapi.security import OAuth2PasswordBearer
from real_estate.router.token import verifyToken
from typing import Annotated
from real_estate import database,models,schemas
from sqlalchemy.orm import Session

get_db = database.get_db

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

def get_current_user(jwttoken: Annotated[str, Depends(oauth2_scheme)],db: Session = Depends(database.get_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    token_data = verifyToken(jwttoken,credentials_exception)

    user = db.query(models.User).filter(models.User.email==token_data.email).first()

    if not user:
        return credentials_exception
    else:
        return user

    

