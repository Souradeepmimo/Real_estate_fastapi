from fastapi import APIRouter,Depends,status,Response,HTTPException
from real_estate import database,schemas,models,hashing
from sqlalchemy.orm import Session
from typing import List
from real_estate.router import oauth2
from real_estate.redis_client import redis_client
from real_estate.task.email_utils import  send_email
from real_estate.task.sms_utils import send_sms
import json
from fastapi.encoders import jsonable_encoder

router = APIRouter(tags=['admin'])
get_db = database.get_db

@router.get("/getusers",status_code=200,response_model=List[schemas.DisplayUser])
def getusers(db:Session=Depends(get_db),current_user:schemas.User=Depends(oauth2.get_current_user)):
    if current_user.role !='admin':
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,detail='unauthorised access')

    cache_users = redis_client.get("all_users")

    if cache_users:
        print("serving from cache for users")
        return json.loads(cache_users)


    all_users = db.query(models.User).all()

    if not all_users:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail='no user found')

    user_list = [schemas.DisplayUser.from_orm(user).model_dump() for user in all_users]
    redis_client.setex('all_users',60,json.dumps(jsonable_encoder(user_list)))

    return all_users

@router.get("/getuser/{id}",status_code=200,response_model=schemas.DisplayUser)
def getuser(id:int,db:Session=Depends(get_db),current_user:schemas.User=Depends(oauth2.get_current_user)):
    if current_user.role not in ['admin','agent'] :

        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,detail='unauthorised access')

    cache_key = f"user_{id}"
    cache_user = redis_client.get(cache_key)
    if cache_user:
        print("Serving user from redis cache")
        return json.loads(cache_user)

    user = db.query(models.User).filter(models.User.id==id).first()

    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail=f'user with id {id} not found')

    user_redis = schemas.DisplayUser.from_orm(user).model_dump()
    redis_client.setex(cache_key,60,json.dumps(jsonable_encoder(user_redis)))

    return user_redis

@router.delete("/deleteuser/{id}",status_code=200)
def deleteuserid(id:int,db:Session=Depends(get_db),current_user:schemas.User=Depends(oauth2.get_current_user)):
    if current_user.role !='admin':
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,detail='unauthorised access')

    if current_user.id == id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,
        detail="you cannot delete your own account")
    
    user = db.query(models.User).filter(models.User.id==id,
    models.User.role!='admin').first()

    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail=f"user with id {id} not found")

    db.delete(user)
    db.commit()

    return {"Message":"user has been deleted"}

@router.put("/updateuser/{id}",status_code=status.HTTP_202_ACCEPTED,response_model=schemas.DisplayUser)
def updateuser(id:int,request:schemas.Role,db:Session=Depends(get_db),current_user:schemas.User=Depends(oauth2.get_current_user)):
    if current_user.role !='admin':
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,detail='unauthorised access')

    user = db.query(models.User).filter(models.User.id==id).first()

    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail=f"user with id {id} not found")

    if request.role:
        user.role = request.role

    db.commit()

    return user
        

