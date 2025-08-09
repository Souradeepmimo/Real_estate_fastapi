from fastapi import APIRouter,Depends,status,Response,HTTPException
from real_estate import schemas,database,models,hashing
from sqlalchemy.orm import Session
from real_estate.router import token
from datetime import datetime, timedelta, timezone
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm


router = APIRouter(tags=['Authentication'])

get_db = database.get_db

@router.post("/login")
def login(request:OAuth2PasswordRequestForm=Depends(),db:Session=Depends(get_db)):
    user = db.query(models.User).filter(models.User.email==request.username).first()

    if not user or not hashing.Hash.verify(request.password,user.password):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="invalid username or password")

    token_data = token.create_access_token(data={'sub':user.email})

    return schemas.Token(access_token=token_data,token_type='bearer')

